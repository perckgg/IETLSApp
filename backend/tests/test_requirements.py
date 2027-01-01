"""NFR-08: every Must FR needs a test that carries its ID.

An FR is due once every task that cites it is ticked in 01_product_spec.md, section 10.
Mark tests with `@pytest.mark.req("FR-02")`.
"""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SPEC = (REPO / "docs/new_docs/01_product_spec.md").read_text(encoding="utf-8")


def must_frs(spec: str) -> set[str]:
    rows = re.findall(r"^\| (FR-\d+) \|.*\| (Must|Should) \|$", spec, re.M)
    return {fr for fr, priority in rows if priority == "Must"}


def tasks(spec: str) -> list[tuple[bool, set[str]]]:
    lines = re.findall(r"^- \[([ x])\] \*\*T-\d+\.\*\*(.*)$", spec, re.M)
    return [(tick == "x", set(re.findall(r"\bFR-\d+", body))) for tick, body in lines]


def due_frs(spec: str) -> set[str]:
    return {fr for fr in must_frs(spec) if all(done for done, cited in tasks(spec) if fr in cited)}


def ids_in_tests() -> set[str]:
    source = "\n".join(p.read_text(encoding="utf-8") for p in Path(__file__).parent.rglob("*.py"))
    marks = re.findall(r"^\s*@pytest\.mark\.req\(([^)]*)\)", source, re.M)
    return {i for mark in marks for i in re.findall(r"N?FR-\d+", mark)}


@pytest.mark.req("NFR-08")
def test_every_finished_must_fr_has_a_test() -> None:
    assert due_frs(SPEC) - ids_in_tests() == set()


def test_every_must_fr_belongs_to_a_task() -> None:
    cited = set().union(*(frs for _, frs in tasks(SPEC)))
    assert len(must_frs(SPEC)) >= 20
    assert must_frs(SPEC) - cited == set()


def test_marks_only_use_ids_from_the_spec() -> None:
    known = set(re.findall(r"^\| (N?FR-\d+) \|", SPEC, re.M))
    assert ids_in_tests() - known == set()


def test_an_fr_is_due_only_when_all_its_tasks_are_ticked() -> None:
    spec = "| FR-01 | x | US-01 | Must |\n- [x] **T-10.** a (FR-01)\n- [{}] **T-13.** b (FR-01)\n"
    assert due_frs(spec.format(" ")) == set()
    assert due_frs(spec.format("x")) == {"FR-01"}
