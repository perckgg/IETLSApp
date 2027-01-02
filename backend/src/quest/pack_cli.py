"""The `packs` command (FR-18). Checks pack folders, and approves them for one environment.

    packs validate ../packs/urban-heat-01 ...
    packs approve ../packs/urban-heat-01 --by "Reviewer name"

`validate` only reads files. `approve` checks again, then stores the pack in the database of
DATABASE_URL. Draft packs are never stored, so they cannot be assigned.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import delete, exists, func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from quest.config import Settings
from quest.db import make_engine, make_session_factory
from quest.enums import ItemKind, PackStatus
from quest.models import DailyAssignment, Item, Pack, PackWord
from quest.mp3 import mp3_seconds
from quest.packs import PackFile, Problem, clashes, find_problems, parse_pack


class PackRejectedError(Exception):
    """The pack breaks at least one rule. Nothing was saved."""

    def __init__(self, problems: Sequence[Problem]) -> None:
        super().__init__("; ".join(map(str, problems)))
        self.problems = problems


class PackInUseError(Exception):
    """A learner already has a quest from this pack, so its content can no longer change."""


def read_pack(folder: Path) -> tuple[PackFile | None, list[Problem]]:
    """The pack and everything wrong with it on its own. No pack when its JSON does not fit."""
    try:
        data = json.loads((folder / "pack.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, [Problem("V-18", "pack.json", "file not found")]
    except ValueError as error:  # bad JSON or bad UTF-8
        return None, [Problem("V-18", "pack.json", f"not valid JSON: {error}")]
    pack = parse_pack(data)
    if not isinstance(pack, PackFile):
        return None, pack
    files = {name: folder / name for name in pack.audio_names}
    audio = {n: mp3_seconds(path.read_bytes()) for n, path in files.items() if path.is_file()}
    problems = find_problems(pack, audio)
    if folder.resolve().name != pack.pack_id:
        problems.append(Problem("V-18", "pack_id", "must be the name of the folder"))
    return pack, problems


def validate(folders: Sequence[Path]) -> dict[Path, list[Problem]]:
    """Problems of each folder. Folders checked together are also compared with each other."""
    found: dict[Path, list[Problem]] = {}
    lemmas: set[str] = set()
    item_ids: set[str] = set()
    for folder in folders:
        pack, problems = read_pack(folder)
        if pack:
            problems += clashes(pack, lemmas, item_ids)
            lemmas |= {word.lemma for word in pack.target_words}
            item_ids |= {item.item_id for item in pack.items}
        found[folder] = problems
    return found


def approve_pack(session: Session, folder: Path, reviewer: str, now: datetime) -> Pack:
    """Check the pack and store it as approved. Call inside a transaction.

    A new pack goes after the existing ones, because `learner_states.pack_index` counts approved
    packs in order. Approving again replaces the content, as long as no learner has had the pack.
    """
    reviewer = reviewer.strip()
    if not reviewer:
        raise ValueError("the reviewer's name is empty")
    pack, problems = read_pack(folder)
    if pack is None:
        raise PackRejectedError(problems)

    # One approval at a time, or two packs could take the same place or the same word.
    session.execute(text("LOCK TABLE packs IN SHARE ROW EXCLUSIVE MODE"))
    others = Pack.id != pack.pack_id
    lemmas = session.scalars(
        select(PackWord.lemma).join(Pack).where(others, Pack.status == PackStatus.APPROVED)
    )
    item_ids = session.scalars(select(Item.id).join(Pack).where(others))
    problems += clashes(pack, set(lemmas), set(item_ids))
    if problems:
        raise PackRejectedError(problems)

    # The row lock makes a quest that is being created with this pack wait for us.
    row = session.get(Pack, pack.pack_id, with_for_update=True)
    if row is None:
        last = session.scalar(select(func.max(Pack.order)))
        row = Pack(id=pack.pack_id, order=0 if last is None else last + 1)
        session.add(row)
    else:
        if session.scalar(select(exists().where(DailyAssignment.pack_id == row.id))):
            raise PackInUseError(row.id)
        session.execute(delete(PackWord).where(PackWord.pack_id == row.id))
        session.execute(delete(Item).where(Item.pack_id == row.id))
    row.topic = row.title = pack.topic
    row.source_url = pack.source.url
    row.license = pack.source.license
    row.credit = pack.source.credit
    row.status = PackStatus.APPROVED
    row.approved_by = reviewer
    row.approved_at = now
    session.flush()
    session.add_all(_rows(pack))
    session.flush()
    return row


def _rows(pack: PackFile) -> list[PackWord | Item]:
    words = [
        PackWord(
            pack_id=pack.pack_id,
            lemma=word.lemma,
            meaning_en=word.meaning_en,
            meaning_vi=word.meaning_vi,
            accepted_forms_json=word.accepted_forms,
            source_sentence=word.source_sentence,
            introduced_at=word.introduced_at,
        )
        for word in pack.target_words
    ]
    items = []
    for item in pack.items:
        fields = item.model_dump(exclude_none=True)
        items.append(
            Item(
                id=item.item_id,
                pack_id=pack.pack_id,
                cycle_pos=item.cycle_pos,
                kind=ItemKind(item.kind),
                payload_json=fields["payload"],
                answer_json=fields.get("answer"),
                explanation_en=fields.get("explanation_en"),
                explanation_vi=fields.get("explanation_vi"),
            )
        )
    return [*words, *items]


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles may not default to UTF-8
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="packs", description="Check and approve topic packs.")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("validate", help="check pack folders; saves nothing")
    check.add_argument("folders", nargs="+", type=Path)
    approve = commands.add_parser("approve", help="check one pack and make it assignable")
    approve.add_argument("folder", type=Path)
    approve.add_argument("--by", required=True, type=_name, help="who reviewed the pack")
    args = parser.parse_args(argv)
    if args.command == "validate":
        return _validate(args.folders)
    return _approve(args.folder, args.by)


def _name(value: str) -> str:
    if not value.strip():
        raise argparse.ArgumentTypeError("the name is empty")
    return value


def _validate(folders: Sequence[Path]) -> int:
    results = validate(folders)
    for folder, problems in results.items():
        _report(folder, problems)
    return 1 if any(results.values()) else 0


def _approve(folder: Path, reviewer: str) -> int:
    try:
        url = Settings().database_url.get_secret_value()
    except ValidationError:
        print("DATABASE_URL is missing or the settings are not valid.", file=sys.stderr)
        return 2
    engine = make_engine(url)
    try:
        with make_session_factory(engine).begin() as session:
            pack = approve_pack(session, folder, reviewer, datetime.now(UTC))
    except PackRejectedError as error:
        _report(folder, error.problems)
        print("Not approved. Nothing was saved.")
        return 1
    except PackInUseError as error:
        print(f"Not approved: learners already have quests from {error}. Nothing was saved.")
        return 1
    except OperationalError:
        print("Cannot use the database. Nothing was saved.", file=sys.stderr)
        return 2
    finally:
        engine.dispose()
    print(f"Approved {pack.id} by {pack.approved_by}, number {pack.order} in the order.")
    return 0


def _report(folder: Path, problems: Sequence[Problem]) -> None:
    name = folder.resolve().name
    if not problems:
        print(f"{name}: OK")
        return
    print(f"{name}: {len(problems)} problem(s)")
    for problem in problems:
        print(f"  {problem}")


if __name__ == "__main__":
    sys.exit(main())
