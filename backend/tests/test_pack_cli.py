"""The `packs` command on real folders and a real database (FR-18)."""

import json
import re
import shutil
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time
from pathlib import Path
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from quest import pack_cli
from quest.daily import QuestPlan, Step, open_quest
from quest.enums import ItemKind, PackStatus
from quest.models import DailyAssignment, Item, Pack, PackWord, User
from quest.pack_cli import PackInUseError, PackRejectedError, approve_pack, main, validate

type Sessions = sessionmaker[Session]
type MakePack = Callable[[], Path]

PACKS = Path(__file__).resolve().parents[2] / "packs"
SOURCE = PACKS / "urban-heat-01"
NOW = datetime(2027, 1, 4, 13, 0, tzinfo=UTC)


@pytest.fixture
def make_pack(tmp_path: Path, sessions: Sessions) -> Iterator[MakePack]:
    """Copies of pack 1 with their own IDs and words, removed from the database afterwards."""
    made: list[str] = []

    def make() -> Path:
        # Letters only: dictated sentences must not contain digits (V-14).
        tag = "t" + uuid4().hex[:10].translate(str.maketrans("0123456789", "ghijklmnop"))
        folder = tmp_path / tag
        shutil.copytree(SOURCE, folder, ignore=shutil.ignore_patterns("audio.json"))
        text = (folder / "pack.json").read_text(encoding="utf-8")
        forms = [f for w in json.loads(text)["target_words"] for f in w["accepted_forms"]]
        any_form = "|".join(sorted(forms, key=len, reverse=True))
        text = re.sub(rf"\b({any_form})\b", rf"\1{tag}", text)
        text = re.sub(r'"(uh-(?:intro|ls|sq|ck)-\d)"', rf'"{tag}-\1"', text)
        text = text.replace('"pack_id": "urban-heat-01"', f'"pack_id": "{tag}"')
        (folder / "pack.json").write_text(text, encoding="utf-8")
        made.append(tag)
        return folder

    yield make
    with sessions.begin() as session:
        session.execute(delete(DailyAssignment).where(DailyAssignment.pack_id.in_(made)))
        session.execute(delete(Pack).where(Pack.id.in_(made)))


def edit(folder: Path, old: str, new: str) -> None:
    path = folder / "pack.json"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def approve(sessions: Sessions, folder: Path, reviewer: str = "Reviewer") -> Pack:
    with sessions.begin() as session:
        return approve_pack(session, folder, reviewer, NOW)


def stored(sessions: Sessions, folder: Path) -> tuple[int, int, int]:
    """Rows in packs, pack_words and items."""
    with sessions() as session:
        counts = [
            session.scalar(select(func.count()).where(column == folder.name)) or 0
            for column in (Pack.id, PackWord.pack_id, Item.pack_id)
        ]
    return counts[0], counts[1], counts[2]


def steps(_: Session, __: UUID, plan: QuestPlan) -> list[Step]:
    return [{"kind": "intro", "pack": plan.pack_id}]


def first_quest(sessions: Sessions, user_id: UUID) -> DailyAssignment:
    with sessions.begin() as session:
        user = session.get_one(User, user_id)
        user.tz, user.send_time, user.registered_on = "Asia/Ho_Chi_Minh", time(20), date(2027, 1, 4)
        quest = open_quest(session, user_id, NOW, steps)
        assert quest is not None
        return quest


@pytest.mark.req("FR-18")
def test_approving_stores_the_whole_pack(sessions: Sessions, make_pack: MakePack) -> None:
    folder = make_pack()
    approve(sessions, folder, " Khang ")

    data = json.loads((folder / "pack.json").read_text(encoding="utf-8"))
    with sessions() as session:
        pack = session.get_one(Pack, folder.name)
        assert (pack.status, pack.approved_by, pack.approved_at) == (
            PackStatus.APPROVED,
            "Khang",
            NOW,
        )
        assert pack.topic == pack.title == data["topic"]
        assert (pack.source_url, pack.license, pack.credit) == (
            data["source"]["url"],
            data["source"]["license"],
            data["source"]["credit"],
        )
        for want in data["target_words"]:
            word = session.get_one(PackWord, (pack.id, want["lemma"]))
            assert want == {
                "lemma": word.lemma,
                "meaning_en": word.meaning_en,
                "meaning_vi": word.meaning_vi,
                "accepted_forms": word.accepted_forms_json,
                "source_sentence": word.source_sentence,
                "introduced_at": word.introduced_at,
            }
        for want in data["items"]:
            item = session.get_one(Item, want["item_id"])
            assert (item.pack_id, item.cycle_pos) == (pack.id, want["cycle_pos"])
            assert item.kind is ItemKind(want["kind"])
            assert item.payload_json == want["payload"]
            assert item.answer_json == want.get("answer")
            assert item.explanation_en == want.get("explanation_en")
            assert item.explanation_vi == want.get("explanation_vi")
    assert stored(sessions, folder) == (1, 12, len(data["items"]))


@pytest.mark.req("FR-18")
def test_learners_get_a_pack_only_once_it_is_approved(
    sessions: Sessions, make_pack: MakePack, new_learner: Callable[[], UUID]
) -> None:
    folder = make_pack()
    assert validate([folder]) == {folder: []}
    assert stored(sessions, folder) == (0, 0, 0)
    assert first_quest(sessions, new_learner()).pack_id is None
    approve(sessions, folder)
    assert first_quest(sessions, new_learner()).pack_id == folder.name


@pytest.mark.req("FR-18")
def test_a_pack_with_a_problem_is_not_stored(sessions: Sessions, make_pack: MakePack) -> None:
    folder = make_pack()
    edit(folder, '"license": "original"', '"license": ""')
    with pytest.raises(PackRejectedError) as caught:
        approve(sessions, folder)
    assert [str(p) for p in caught.value.problems] == ["V-01  source.license: missing"]
    assert stored(sessions, folder) == (0, 0, 0)


def test_a_new_pack_goes_last(sessions: Sessions, make_pack: MakePack) -> None:
    first, second = approve(sessions, make_pack()), approve(sessions, make_pack())
    assert second.order > first.order


def test_words_and_item_ids_of_approved_packs_are_taken(
    sessions: Sessions, make_pack: MakePack
) -> None:
    old, new = make_pack(), make_pack()
    approve(sessions, old)
    edit(new, f"absorb{new.name}", f"absorb{old.name}")
    edit(new, f"{new.name}-uh-ck-1", f"{old.name}-uh-ck-1")
    with pytest.raises(PackRejectedError) as caught:
        approve(sessions, new)
    assert {(p.rule, p.where) for p in caught.value.problems} == {
        ("V-11", f"absorb{old.name}"),
        ("V-07", f"{old.name}-uh-ck-1"),
    }


def test_approving_again_replaces_the_content(sessions: Sessions, make_pack: MakePack) -> None:
    folder = make_pack()
    before = approve(sessions, folder)
    counts = stored(sessions, folder)
    edit(folder, '"mật độ"', '"độ dày đặc"')
    after = approve(sessions, folder, "Second reviewer")
    assert (after.order, after.approved_by) == (before.order, "Second reviewer")
    assert stored(sessions, folder) == counts
    with sessions() as session:
        word = session.get_one(PackWord, (folder.name, f"density{folder.name}"))
        assert word.meaning_vi == "độ dày đặc"


def test_a_pack_given_to_a_learner_cannot_change(
    sessions: Sessions, make_pack: MakePack, new_learner: Callable[[], UUID]
) -> None:
    folder = make_pack()
    approve(sessions, folder)
    assert first_quest(sessions, new_learner()).pack_id == folder.name
    edit(folder, '"mật độ"', '"độ dày đặc"')
    with pytest.raises(PackInUseError):
        approve(sessions, folder)
    with sessions() as session:
        word = session.get_one(PackWord, (folder.name, f"density{folder.name}"))
        assert word.meaning_vi == "mật độ"


@pytest.mark.req("NFR-02")
def test_packs_approved_at_the_same_moment_get_different_places(
    sessions: Sessions, make_pack: MakePack
) -> None:
    folders = [make_pack() for _ in range(4)]
    barrier = Barrier(len(folders), timeout=20)

    def work(folder: Path) -> int:
        barrier.wait()
        return approve(sessions, folder).order

    with ThreadPoolExecutor(len(folders)) as pool:
        orders = list(pool.map(work, folders, timeout=40))
    assert len(set(orders)) == len(folders)


def test_folders_checked_together_are_compared(make_pack: MakePack, tmp_path: Path) -> None:
    folder = make_pack()
    other = tmp_path / "other"
    shutil.copytree(folder, other)
    edit(other, f'"pack_id": "{folder.name}"', '"pack_id": "other"')
    found = validate([folder, other])
    assert found[folder] == []
    assert {p.rule for p in found[other]} == {"V-07", "V-11"}


def test_packs_in_the_repo_are_valid() -> None:
    folders = [path.parent for path in sorted(PACKS.glob("*/pack.json"))]
    assert folders
    assert validate(folders) == {folder: [] for folder in folders}


# --- Lệnh


def test_validate_command(make_pack: MakePack, capsys: pytest.CaptureFixture[str]) -> None:
    good, bad = make_pack(), make_pack()
    assert main(["validate", str(good)]) == 0
    assert capsys.readouterr().out == f"{good.name}: OK\n"
    (bad / "uh-ls-1.mp3").unlink()
    assert main(["validate", str(good), str(bad)]) == 1
    assert "V-07  uh-ls-1.mp3: file not found" in capsys.readouterr().out


@pytest.mark.parametrize("content", [None, "{", "\xff"])
def test_unreadable_pack_file(
    tmp_path: Path, content: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    if content is not None:
        (tmp_path / "pack.json").write_bytes(content.encode("latin-1"))
    assert main(["validate", str(tmp_path)]) == 1
    assert "V-18  pack.json" in capsys.readouterr().out


def test_the_folder_must_be_named_after_the_pack(make_pack: MakePack) -> None:
    folder = make_pack()
    moved = folder.rename(folder.with_name("renamed"))
    assert [(p.rule, p.where) for p in validate([moved])[moved]] == [("V-18", "pack_id")]


def test_approve_command(
    sessions: Sessions,
    database_url: str,
    make_pack: MakePack,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATABASE_URL", database_url)
    folder = make_pack()
    edit(folder, '"license": "original"', '"license": ""')
    assert main(["approve", str(folder), "--by", "Khang"]) == 1
    assert "Nothing was saved" in capsys.readouterr().out
    assert stored(sessions, folder) == (0, 0, 0)

    edit(folder, '"license": ""', '"license": "original"')
    assert main(["approve", str(folder), "--by", "Khang"]) == 0
    assert f"Approved {folder.name} by Khang" in capsys.readouterr().out
    assert stored(sessions, folder)[0] == 1

    def in_use(*_: object) -> Pack:
        raise PackInUseError(folder.name)

    monkeypatch.setattr(pack_cli, "approve_pack", in_use)
    assert main(["approve", str(folder), "--by", "Khang"]) == 1
    assert "learners already have quests" in capsys.readouterr().out


@pytest.mark.parametrize("arguments", [[], ["--by", " "]])
def test_approve_needs_a_reviewer(arguments: list[str]) -> None:
    with pytest.raises(SystemExit):
        main(["approve", str(SOURCE), *arguments])


def test_approve_without_a_database(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)  # no .env here
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert main(["approve", str(SOURCE), "--by", "Khang"]) == 2
    assert "DATABASE_URL" in capsys.readouterr().err

    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://quest:hidden-pass@127.0.0.1:1/none")
    assert main(["approve", str(SOURCE), "--by", "Khang"]) == 2
    printed = capsys.readouterr()
    assert "Cannot use the database" in printed.err
    assert "hidden-pass" not in printed.out + printed.err
