import json
import re
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from backend.src.app.core.config import get_settings
from backend.src.app.core.errors import ExternalServiceError, NotConfiguredError
from backend.src.app.db.repositories.ai_jobs_repo import AIJobsRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository


class ArticleExportService:
    def __init__(self, articles_repo: ArticlesRepository, ai_jobs_repo: AIJobsRepository) -> None:
        self.articles_repo = articles_repo
        self.ai_jobs_repo = ai_jobs_repo
        self.settings = get_settings()

    def build_pdf(self, article_id: str) -> tuple[bytes, str]:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        article = self.articles_repo.get(article_id)
        if not article:
            raise ValueError("Article not found.")
        candidates = self.ai_jobs_repo.list_candidates(article_id)
        questions_job = self.ai_jobs_repo.get_latest_questions_job(article_id)
        questions = (questions_job.get("result_json") or {}).get("questions") or [] if questions_job else []

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=0.65 * inch,
            rightMargin=0.65 * inch,
            topMargin=0.65 * inch,
            bottomMargin=0.65 * inch,
        )
        styles = getSampleStyleSheet()
        body = ParagraphStyle(
            "ReadingBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=11.5,
            leading=17.5,
            spaceAfter=10,
            textColor=colors.HexColor("#18211F"),
        )
        vocab_word = ParagraphStyle(
            "VocabWord",
            parent=styles["Heading3"],
            fontName="Helvetica-BoldOblique",
            fontSize=14,
            leading=17,
            textColor=colors.HexColor("#031F1B"),
            spaceAfter=4,
        )
        vocab_body = ParagraphStyle(
            "VocabBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.4,
            leading=13,
            textColor=colors.HexColor("#26332F"),
        )
        vocab_label = ParagraphStyle(
            "VocabLabel",
            parent=vocab_body,
            fontName="Helvetica-Bold",
            textColor=colors.HexColor("#031F1B"),
        )
        in_article_style = ParagraphStyle(
            "InArticle",
            parent=vocab_body,
            fontName="Helvetica-Oblique",
            leading=14,
            leftIndent=0,
            textColor=colors.HexColor("#111827"),
        )
        styles["Title"].fontName = "Helvetica-Bold"
        legend_style = ParagraphStyle(
            "Legend",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#6b7280"),
        )
        quiz_question = ParagraphStyle(
            "QuizQuestion",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=16,
            spaceBefore=10,
            spaceAfter=6,
            textColor=colors.HexColor("#1F2937"),
        )
        quiz_choice = ParagraphStyle(
            "QuizChoice",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            leftIndent=15,
            spaceAfter=4,
            textColor=colors.HexColor("#374151"),
        )
        explanation_style = ParagraphStyle(
            "QuizExplanation",
            parent=styles["BodyText"],
            fontName="Helvetica-Oblique",
            fontSize=9.5,
            leading=13.5,
            spaceAfter=8,
            textColor=colors.HexColor("#4b5563"),
        )
        story: list[Any] = [
            Paragraph(escape(article["title"]), styles["Title"]),
            Paragraph(
                escape(
                    f"Topic: {article.get('topic') or 'Uncategorized'} | "
                    f"Words: {article.get('word_count') or 0} | "
                    f"Reading time: {article.get('reading_time_minutes') or 0} min"
                ),
                styles["BodyText"],
            ),
            Spacer(1, 12),
            Paragraph("Highlight Guide", styles["Heading4"]),
            Paragraph(
                '<font backColor="#DBEAFE" color="#1E3A8A"> Blue </font> key vocabulary &nbsp; '
                '<font backColor="#DCFCE7" color="#166534"> Green </font> useful phrase / collocation &nbsp; '
                '<font backColor="#FEF3C7" color="#92400E"> Orange </font> academic expression',
                legend_style,
            ),
            Spacer(1, 14),
            Paragraph("Article", styles["Heading2"]),
            Spacer(1, 6),
        ]

        highlighted_once: set[str] = set()
        for paragraph in split_article_paragraphs(article["content"]):
            story.append(Paragraph(highlight_terms_for_pdf(paragraph, candidates, highlighted_once), body))

        # Add IELTS practice quiz questions if generated
        if questions:
            story.append(PageBreak())
            story.append(Paragraph("Practice Quiz", styles["Heading1"]))
            story.append(Paragraph("Answer the questions based on the text. Mark your choices in the brackets [ ].", styles["BodyText"]))
            story.append(Spacer(1, 10))
            for index, q in enumerate(questions, start=1):
                q_text = f"<b>Question {index}:</b> {escape(q.get('question_text', ''))}"
                story.append(Paragraph(q_text, quiz_question))
                
                if q.get("type") == "true_false_not_given":
                    story.append(Paragraph("[ &nbsp; ] True &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; [ &nbsp; ] False &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; [ &nbsp; ] Not Given", quiz_choice))
                else:
                    for choice in q.get("choices") or []:
                        has_letter_prefix = re.match(r"^[A-D][\)\.\-\s]+\s*(.*)", choice, re.I)
                        clean_choice = has_letter_prefix.group(1) if has_letter_prefix else choice
                        letter = choice[0].upper() if choice else "A"
                        story.append(Paragraph(f"[ &nbsp; ] <b>{letter}</b>) {escape(clean_choice)}", quiz_choice))
                story.append(Spacer(1, 8))

        story.append(PageBreak())
        story.append(Paragraph("Vocabulary to Learn", styles["Heading1"]))
        story.append(Paragraph("Review terms from this reading in context.", styles["BodyText"]))
        story.append(Spacer(1, 8))
        if candidates:
            for index, candidate in enumerate(candidates, start=1):
                card = build_vocabulary_card(
                    candidate=candidate,
                    index=index,
                    width=6.6 * inch,
                    styles={
                        "word": vocab_word,
                        "body": vocab_body,
                        "label": vocab_label,
                        "in_article": in_article_style,
                    },
                    colors=colors,
                    table_cls=Table,
                    table_style_cls=TableStyle,
                    spacer_cls=Spacer,
                    paragraph_cls=Paragraph,
                )
                story.append(KeepTogether(card))
                story.append(Spacer(1, 8))
        else:
            story.append(Paragraph("No vocabulary candidates yet.", styles["BodyText"]))

        # Add Answer Key & Explanations at the end
        if questions:
            story.append(PageBreak())
            story.append(Paragraph("Answer Key & Explanations", styles["Heading1"]))
            story.append(Spacer(1, 10))
            for index, q in enumerate(questions, start=1):
                correct = q.get("correct_answer", "")
                has_letter_prefix = re.match(r"^[A-D][\)\.\-\s]", correct, re.I)
                display_correct = correct[0].upper() if has_letter_prefix else correct
                
                story.append(Paragraph(f"<b>Question {index}:</b> {escape(display_correct)}", styles["Heading3"]))
                story.append(Paragraph(f"<b>Explanation:</b> {escape(q.get('explanation', ''))}", explanation_style))
                story.append(Spacer(1, 10))

        def _add_page_number(canvas: Any, doc: Any) -> None:
            canvas.saveState()
            canvas.setFont("Helvetica", 9)
            canvas.setFillColor(colors.HexColor("#6b7280"))
            page_text = f"Page {doc.page}"
            canvas.drawRightString(A4[0] - 0.65 * inch, 0.45 * inch, page_text)
            canvas.restoreState()

        doc.build(story, onFirstPage=_add_page_number, onLaterPages=_add_page_number)
        filename = slugify(article["title"]) + ".pdf"
        return buffer.getvalue(), filename

    def upload_pdf_to_google_drive(self, article_id: str) -> dict[str, str]:
        if not self.settings.google_drive_is_configured:
            raise NotConfiguredError(
                "Google Drive export is not configured. Set GOOGLE_DRIVE_FOLDER_ID and service account credentials."
            )

        from google.oauth2 import service_account
        from googleapiclient.errors import HttpError
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaIoBaseUpload

        pdf_bytes, filename = self.build_pdf(article_id)
        scopes = ["https://www.googleapis.com/auth/drive"]
        if self.settings.google_service_account_json:
            info = json.loads(self.settings.google_service_account_json)
            credentials = service_account.Credentials.from_service_account_info(info, scopes=scopes)
        else:
            credentials = service_account.Credentials.from_service_account_file(
                self.settings.google_service_account_file,
                scopes=scopes,
            )

        service = build("drive", "v3", credentials=credentials)
        media = MediaIoBaseUpload(BytesIO(pdf_bytes), mimetype="application/pdf", resumable=False)
        metadata = {
            "name": filename,
            "mimeType": "application/pdf",
            "parents": [self.settings.google_drive_folder_id],
        }
        try:
            created = (
                service.files()
                .create(
                    body=metadata,
                    media_body=media,
                    fields="id,webViewLink,name",
                    supportsAllDrives=True,
                )
                .execute()
            )
        except HttpError as exc:
            if exc.resp.status == 404:
                raise ExternalServiceError(
                    "Google Drive folder was not found or is not shared with the service account."
                ) from exc
            if exc.resp.status == 403:
                raise ExternalServiceError(
                    "Google Drive folder does not allow this service account to upload files."
                ) from exc
            raise ExternalServiceError(f"Google Drive upload failed: {exc}") from exc
        return {
            "id": created["id"],
            "name": created["name"],
            "webViewLink": created.get("webViewLink", ""),
        }


def split_article_paragraphs(content: str) -> list[str]:
    return [paragraph.strip() for paragraph in re.split(r"\n\s*\n+", content or "") if paragraph.strip()]


def candidate_pos_bucket(candidate: dict[str, Any]) -> str:
    value = f"{candidate.get('part_of_speech') or ''} {candidate.get('item_type') or ''}".lower()
    if "phrasal" in value or "verb" in value:
        return "verb"
    if "adverb" in value:
        return "adverb"
    if any(label in value for label in ["adjective", "participle", "descriptive"]):
        return "adjective"
    if any(label in value for label in ["phrase", "collocation", "signpost"]):
        return "phrase"
    if "noun" in value:
        return "noun"
    return "word"


def candidate_pdf_colors(candidate: dict[str, Any]) -> tuple[str, str]:
    palette = {
        "noun": ("#DBEAFE", "#1E3A8A"),
        "verb": ("#DCFCE7", "#166534"),
        "adjective": ("#FEF3C7", "#92400E"),
        "adverb": ("#F3E8FF", "#6B21A8"),
        "phrase": ("#FFE4E6", "#9F1239"),
        "word": ("#E2E8F0", "#334155"),
    }
    return palette[candidate_pos_bucket(candidate)]


def highlight_terms_for_pdf(text: str, candidates: list[dict[str, Any]], highlighted_once: set[str] | None = None) -> str:
    """Highlight vocabulary terms in article text.

    Only highlights the first occurrence of each term across the entire article
    when `highlighted_once` set is provided (shared across paragraphs).
    """
    if highlighted_once is None:
        highlighted_once = set()

    term_colors: dict[str, tuple[str, str]] = {}
    for candidate in candidates:
        term = (candidate.get("word_or_phrase") or "").strip()
        if term:
            term_colors.setdefault(term.lower(), candidate_pdf_colors(candidate))
    clean_terms = sorted(term_colors, key=len, reverse=True)
    if not clean_terms:
        return escape(text)
    pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(term) for term in clean_terms) + r")(?!\w)", re.I)
    chunks: list[str] = []
    last = 0
    for match in pattern.finditer(text):
        chunks.append(escape(text[last : match.start()]))
        term_key = match.group(0).lower()
        if term_key not in highlighted_once:
            highlighted_once.add(term_key)
            background, foreground = term_colors.get(term_key, ("#E2E8F0", "#334155"))
            chunks.append(
                f'<font backColor="{background}" color="{foreground}"><b>{escape(match.group(0))}</b></font>'
            )
        else:
            chunks.append(escape(match.group(0)))
        last = match.end()
    chunks.append(escape(text[last:]))
    return "".join(chunks)


def build_vocabulary_card(
    candidate: dict[str, Any],
    index: int,
    width: float,
    styles: dict[str, Any],
    colors: Any,
    table_cls: Any,
    table_style_cls: Any,
    spacer_cls: Any,
    paragraph_cls: Any,
) -> list[Any]:
    inch = 72.0
    word = escape(candidate.get("word_or_phrase") or "")
    priority = escape(str(candidate.get("priority_score") or "-"))
    pos = escape(candidate.get("part_of_speech") or "")
    topic = escape(candidate.get("ielts_topic") or "")
    meaning = escape(candidate.get("simple_explanation") or "")
    sentence = candidate.get("original_sentence") or ""
    collocations = ", ".join(candidate.get("collocations") or [])
    examples = candidate.get("example_sentences") or []
    paraphrases = ", ".join(candidate.get("paraphrases") or [])
    pos_background, pos_foreground = candidate_pdf_colors(candidate)

    content: list[Any] = []
    header = table_cls(
        [
            [
                paragraph_cls(f"{index}. {word}", styles["word"]),
                paragraph_cls(
                    f'<font backColor="#E8F0FF" color="#203047"> Priority {priority} </font>',
                    styles["body"],
                ),
            ]
        ],
        colWidths=[width - 1.25 * inch, 1.05 * inch],
    )
    header.setStyle(
        table_style_cls(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    content.append(header)
    meta_parts: list[str] = []
    if pos:
        meta_parts.append(f'<font backColor="{pos_background}" color="{pos_foreground}"> {pos} </font>')
    if topic:
        meta_parts.append(f'<font color="#52615C"> {topic} </font>')
    if meta_parts:
        content.append(
            paragraph_cls(
                " ".join(meta_parts),
                styles["body"],
            )
        )
    if meaning:
        content.append(paragraph_cls(f"<b>Meaning in context:</b> {meaning}", styles["body"]))
    if sentence:
        highlighted_sentence = highlight_single_term_for_pdf(
            sentence,
            candidate.get("word_or_phrase") or "",
            pos_background,
            pos_foreground,
        )
        in_article = table_cls(
            [[paragraph_cls(f"<b>In the article:</b><br/>{highlighted_sentence}", styles["in_article"])]],
            colWidths=[width - 0.35 * inch],
        )
        in_article.setStyle(
            table_style_cls(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0F3FF")),
                    ("LINEBEFORE", (0, 0), (0, 0), 3, colors.HexColor(pos_foreground)),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        content.append(in_article)

    support_rows = []
    if collocations or paraphrases:
        support_rows.append(
            [
                paragraph_cls(f"<b>Collocations:</b><br/>{escape(collocations or 'Not available')}", styles["body"]),
                paragraph_cls(f"<b>Paraphrases:</b><br/>{escape(paraphrases or 'Not available')}", styles["body"]),
            ]
        )
    if support_rows:
        support = table_cls(support_rows, colWidths=[(width - 0.3 * inch) / 2, (width - 0.3 * inch) / 2])
        support.setStyle(
            table_style_cls(
                [
                    ("LINEABOVE", (0, 0), (-1, 0), 0.4, colors.HexColor("#EDF0EE")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        content.append(support)
    if examples:
        content.append(paragraph_cls(f"<b>Example:</b> {escape(examples[0])}", styles["body"]))

    inner = [item for flowable in content for item in (flowable, spacer_cls(1, 3))]
    card = table_cls([[inner]], colWidths=[width])
    card.setStyle(
        table_style_cls(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFFFFF")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor(pos_background)),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return [card]


def highlight_single_term_for_pdf(
    sentence: str,
    term: str,
    background: str = "#E2E8F0",
    foreground: str = "#334155",
) -> str:
    if not sentence:
        return ""
    escaped_sentence = escape(sentence)
    if not term:
        return escaped_sentence
    return re.sub(
        re.escape(escape(term)),
        lambda match: f'<font backColor="{background}" color="{foreground}"><b>{match.group(0)}</b></font>',
        escaped_sentence,
        flags=re.I,
    )


def slugify(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()
    return slug[:80] or "ielts-reading-article"
