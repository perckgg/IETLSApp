from collections import defaultdict
from io import BytesIO
from uuid import UUID
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Response, status

from backend.src.app.api.deps import (
    article_progress_repo,
    articles_repo,
    get_article_with_ownership,
    profile_repo,
    require_teacher,
    reviews_repo,
    to_http_error,
    vocabulary_repo,
)
from backend.src.app.core.errors import http_404
from backend.src.app.db.repositories.article_progress_repo import ArticleProgressRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.db.repositories.profile_repo import ProfileRepository
from backend.src.app.db.repositories.reviews_repo import ReviewsRepository
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.models.profile import ArticleAssignRequest, TeacherClassSummary
from backend.src.app.services.review_service import ReviewService

router = APIRouter(prefix="/teacher", tags=["teacher"])


def _build_class_summary(
    teacher_id: str,
    prof_repo: ProfileRepository,
    art_repo: ArticlesRepository,
    vocab_repo: VocabularyRepository,
    rev_repo: ReviewsRepository,
    prog_repo: ArticleProgressRepository,
) -> dict:
    students_raw = prof_repo.list_students()
    student_rows: list[dict] = []
    word_difficulty: dict[str, list[int]] = defaultdict(list)

    for student in students_raw:
        sid = str(student["id"])
        articles_count = art_repo.count(sid)
        completed_count = prog_repo.count_completed(sid)
        saved_count = vocab_repo.count_by_status(sid)
        mastered_count = vocab_repo.count_by_status(sid, status="mastered")
        streak = ReviewService(vocab_repo, rev_repo, user_id=sid).get_streak_for_user(sid)

        student_rows.append(
            {
                "student_id": sid,
                "display_name": student.get("display_name") or "Learner",
                "target_band": float(student.get("target_band") or 8.5),
                "current_band": float(student["current_band"]) if student.get("current_band") is not None else None,
                "articles_count": articles_count,
                "completed_articles_count": completed_count,
                "saved_words_count": saved_count,
                "mastered_words_count": mastered_count,
                "streak": streak,
            }
        )

        # Aggregate non-mastered high-difficulty vocabulary across class
        vocab_items = vocab_repo.list(sid, limit=200)
        for item in vocab_items:
            if item.get("status") != "mastered" and item.get("word_or_phrase"):
                word = str(item["word_or_phrase"]).strip().lower()
                if word:
                    word_difficulty[word].append(int(item.get("difficulty") or 3))

    hardest_words = sorted(
        [
            {
                "word_or_phrase": word,
                "learners_count": len(scores),
                "avg_difficulty": round(sum(scores) / len(scores), 2),
            }
            for word, scores in word_difficulty.items()
        ],
        key=lambda x: (x["learners_count"], x["avg_difficulty"]),
        reverse=True,
    )[:15]

    return {
        "total_students": len(student_rows),
        "total_assigned_articles": prof_repo.count_assignments_by_teacher(teacher_id),
        "students": student_rows,
        "hardest_words": hardest_words,
    }


@router.get("/class-progress", response_model=TeacherClassSummary)
def get_class_progress(
    teacher_id: str = Depends(require_teacher),
    prof_repo: ProfileRepository = Depends(profile_repo),
    art_repo: ArticlesRepository = Depends(articles_repo),
    vocab_repo: VocabularyRepository = Depends(vocabulary_repo),
    rev_repo: ReviewsRepository = Depends(reviews_repo),
    prog_repo: ArticleProgressRepository = Depends(article_progress_repo),
) -> dict:
    try:
        return _build_class_summary(teacher_id, prof_repo, art_repo, vocab_repo, rev_repo, prog_repo)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/assignments")
def list_teacher_assignments(
    teacher_id: str = Depends(require_teacher),
    prof_repo: ProfileRepository = Depends(profile_repo),
) -> list[dict]:
    try:
        rows = prof_repo.list_assignments_by_teacher(teacher_id)
        result = []
        for row in rows:
            article_meta = row.get("articles") or {}
            result.append(
                {
                    "id": row.get("id"),
                    "article_id": row.get("article_id"),
                    "article_title": article_meta.get("title") or "Untitled article",
                    "article_topic": article_meta.get("topic"),
                    "student_id": row.get("student_id"),
                    "note": row.get("note"),
                    "created_at": row.get("created_at"),
                }
            )
        return result
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.delete("/assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_teacher_assignment(
    assignment_id: UUID,
    teacher_id: str = Depends(require_teacher),
    prof_repo: ProfileRepository = Depends(profile_repo),
) -> Response:
    try:
        prof_repo.delete_assignment(assignment_id, teacher_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/articles/{article_id}/assign")
def assign_article(
    article_id: UUID,
    request: ArticleAssignRequest,
    teacher_id: str = Depends(require_teacher),
    prof_repo: ProfileRepository = Depends(profile_repo),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    if article.get("user_id") and str(article.get("user_id")) != str(teacher_id):
        raise http_404("Article not found.")
    try:
        return prof_repo.assign_article(
            article_id=UUID(str(article["id"])),
            teacher_id=teacher_id,
            student_id=request.student_id,
            note=request.note,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/progress-report.pdf")
def export_class_progress_report(
    teacher_id: str = Depends(require_teacher),
    prof_repo: ProfileRepository = Depends(profile_repo),
    art_repo: ArticlesRepository = Depends(articles_repo),
    vocab_repo: VocabularyRepository = Depends(vocabulary_repo),
    rev_repo: ReviewsRepository = Depends(reviews_repo),
    prog_repo: ArticleProgressRepository = Depends(article_progress_repo),
) -> Response:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        summary = _build_class_summary(teacher_id, prof_repo, art_repo, vocab_repo, rev_repo, prog_repo)
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=0.6 * inch,
            rightMargin=0.6 * inch,
            topMargin=0.6 * inch,
            bottomMargin=0.6 * inch,
        )
        styles = getSampleStyleSheet()
        elements = [
            Paragraph("IELTS Reading Coach — Class Progress Report", styles["Title"]),
            Spacer(1, 10),
            Paragraph(
                f"Total Students: {summary['total_students']} | Assigned Articles: {summary['total_assigned_articles']}",
                styles["Normal"],
            ),
            Spacer(1, 16),
            Paragraph("Student Performance Summary", styles["Heading2"]),
            Spacer(1, 8),
        ]

        table_data = [["Student", "Target", "Articles (Done)", "Saved Words", "Mastered", "Streak"]]
        for st in summary["students"]:
            table_data.append(
                [
                    escape(str(st["display_name"])),
                    str(st["target_band"]),
                    f"{st['articles_count']} ({st['completed_articles_count']})",
                    str(st["saved_words_count"]),
                    str(st["mastered_words_count"]),
                    f"{st['streak']}d",
                ]
            )
        if len(table_data) == 1:
            table_data.append(["No students yet", "-", "-", "-", "-", "-"])

        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#065f46")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(table)

        if summary["hardest_words"]:
            elements.append(Spacer(1, 18))
            elements.append(Paragraph("Hardest Vocabulary Across Class", styles["Heading2"]))
            elements.append(Spacer(1, 8))
            word_table_data = [["Word / Phrase", "Learners", "Avg Difficulty"]]
            for item in summary["hardest_words"]:
                word_table_data.append(
                    [
                        escape(str(item["word_or_phrase"])),
                        str(item["learners_count"]),
                        f"{item['avg_difficulty']}/5",
                    ]
                )
            word_table = Table(word_table_data, repeatRows=1)
            word_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            elements.append(word_table)

        doc.build(elements)
        return Response(
            content=buffer.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="class-progress-report.pdf"'},
        )
    except Exception as exc:
        raise to_http_error(exc) from exc
