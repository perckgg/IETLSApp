"""Pack rules V-01 to V-18 (03_content_pedagogy_spec.md, section 4): break one thing at a time."""

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from quest.mp3 import mp3_seconds
from quest.packs import PackFile, Problem, clashes, find_problems, parse_pack

type Data = dict[str, Any]

PACKS = Path(__file__).resolve().parents[2] / "packs"
PACK_1 = PACKS / "urban-heat-01"
GOOD: Data = json.loads((PACK_1 / "pack.json").read_text(encoding="utf-8"))
AUDIO = {path.name: mp3_seconds(path.read_bytes()) for path in PACK_1.glob("*.mp3")}


def problems(data: Data, audio: dict[str, float | None] | None = None) -> list[Problem]:
    pack = parse_pack(data)
    if isinstance(pack, PackFile):
        return find_problems(pack, AUDIO if audio is None else audio)
    return pack


def item(data: Data, item_id: str) -> Data:
    found: Data = next(i for i in data["items"] if i["item_id"] == item_id)
    return found


def word(data: Data, lemma: str) -> Data:
    found: Data = next(w for w in data["target_words"] if w["lemma"] == lemma)
    return found


def turn(data: Data, item_id: str = "uh-sq-1") -> Data:
    first: Data = item(data, item_id)["payload"]["turns"][0]
    return first


def test_the_good_pack_has_no_problem() -> None:
    assert problems(GOOD) == []


# (rule, where the problem must be reported, what to break)
BROKEN: list[tuple[str, str, Callable[[Data], object]]] = [
    ("V-01", "source.url", lambda p: p["source"].pop("url")),
    ("V-01", "source.license", lambda p: p["source"].update(license=" ")),
    ("V-01", "source.credit", lambda p: p["source"].pop("credit")),
    ("V-02", "check", lambda p: p["items"].remove(item(p, "uh-ck-8"))),
    ("V-02", "intro", lambda p: p["items"].remove(item(p, "uh-intro-2"))),
    ("V-02", "listening", lambda p: item(p, "uh-ls-1").update(cycle_pos=1)),
    ("V-02", "speaking", lambda p: p["items"].remove(item(p, "uh-sq-2"))),
    ("V-02", "target_words", lambda p: word(p, "mitigate").update(introduced_at=5)),
    ("V-02", "uh-intro-0", lambda p: item(p, "uh-intro-0")["payload"].update(passage="Short.")),
    (
        "V-02",
        "intro",
        lambda p: [
            i["payload"].update(passage=" ".join(i["payload"]["passage"].split()[:39]))
            for i in p["items"]
            if i["kind"] == "intro"
        ],
    ),
    (
        "V-02",
        "check",
        lambda p: [item(p, f"uh-ck-{n}")["payload"].update(passage="Text.") for n in (1, 2, 3)],
    ),
    ("V-03", "uh-intro-0", lambda p: item(p, "uh-intro-0")["payload"]["words"].pop()),
    ("V-03", "uh-intro-1", lambda p: item(p, "uh-intro-1")["payload"].pop("passage")),
    ("V-03", "uh-ls-1", lambda p: item(p, "uh-ls-1").pop("answer")),
    ("V-03", "uh-ck-1", lambda p: item(p, "uh-ck-1").pop("answer")),
    ("V-03", "uh-ck-1", lambda p: item(p, "uh-ck-1")["payload"].pop("question")),
    ("V-03", "uh-ls-2", lambda p: item(p, "uh-ls-2").pop("explanation_en")),
    ("V-03", "uh-ck-2", lambda p: item(p, "uh-ck-2").update(explanation_vi="")),
    ("V-04", "density", lambda p: word(p, "density").update(accepted_forms=["densities"])),
    ("V-04", "absorb", lambda p: word(p, "absorb").update(introduced_at=1)),
    ("V-05", "uh-sq-1", lambda p: item(p, "uh-sq-1")["payload"]["turns"].pop()),
    ("V-05", "uh-sq-1", lambda p: turn(p).update(turn_index=2)),
    ("V-05", "uh-sq-1 turn 1", lambda p: turn(p).pop("prompt_en")),
    ("V-05", "uh-sq-1 turn 1", lambda p: turn(p).pop("reply_en")),
    ("V-05", "uh-sq-1 turn 1", lambda p: turn(p).pop("reply_vi")),
    ("V-05", "uh-sq-1 turn 1", lambda p: turn(p)["win"].update(ideas=[])),
    ("V-06", "uh-sq-1 turn 1", lambda p: turn(p)["win"].update(min_target_words=6)),
    ("V-07", "uh-ck-1", lambda p: item(p, "uh-ck-2").update(item_id="uh-ck-1")),
    ("V-07", "nope.mp3", lambda p: item(p, "uh-ck-7")["payload"].update(audio="nope.mp3")),
    ("V-07", "uh-ls-1", lambda p: item(p, "uh-ls-1")["payload"].update(duration_sec=66)),
    (
        "V-08",
        "uh-ck-6",
        lambda p: item(p, "uh-ck-6").update(payload=copy.deepcopy(item(p, "uh-ck-5")["payload"])),
    ),
    (
        "V-08",
        "uh-ck-1",
        lambda p: item(p, "uh-ck-1")["payload"].update(
            question="city surfaces absorb more heat than grass"
        ),
    ),
    (
        "V-08",
        "uh-ck-1",
        lambda p: item(p, "uh-ck-1")["payload"].update(question=turn(p)["prompt_en"]),
    ),
    ("V-09", "absorb, density", lambda p: word(p, "absorb").update(meaning_vi="Mật  độ")),
    (
        "V-09",
        "absorb, density",
        lambda p: word(p, "absorb").update(meaning_en=word(p, "density")["meaning_en"].upper()),
    ),
    ("V-10", "absorb", lambda p: word(p, "absorb").update(accepted_forms=["absorbs"])),
    ("V-10", "absorb", lambda p: word(p, "absorb")["accepted_forms"].append("...")),
    ("V-11", "absorb, Absorb", lambda p: word(p, "resident").update(lemma="Absorb")),
    ("V-12", "absorb", lambda p: word(p, "absorb")["accepted_forms"].append("Heat")),
    ("V-13", "absorb", lambda p: word(p, "absorb").update(source_sentence="They absorb it.")),
    ("V-13", "absorb", lambda p: word(p, "absorb").pop("source_sentence")),
    (
        "V-13",
        "absorb",
        lambda p: word(p, "absorb").update(source_sentence=word(p, "resident")["source_sentence"]),
    ),
    ("V-14", "uh-ls-1", lambda p: item(p, "uh-ls-1")["payload"].update(sentence_count=2)),
    ("V-14", "uh-ls-1", lambda p: item(p, "uh-ls-1")["answer"]["sentences"].pop()),
    ("V-14", "uh-ls-1", lambda p: item(p, "uh-ls-1")["payload"]["sentence_at"].pop()),
    (
        "V-14",
        "uh-ls-1",
        lambda p: item(p, "uh-ls-1")["answer"]["sentences"].__setitem__(0, "Only four words here."),
    ),
    (
        "V-14",
        "uh-ls-1",
        lambda p: item(p, "uh-ls-1")["answer"]["sentences"].__setitem__(0, "It is 30 degrees now."),
    ),
    ("V-14", "uh-ls-1", lambda p: item(p, "uh-ls-1")["payload"]["sentence_at"].reverse()),
    (
        "V-14",
        "uh-ls-1",
        lambda p: item(p, "uh-ls-1")["payload"]["sentence_at"].__setitem__(0, [15.0, 30.0]),
    ),
    (
        "V-14",
        "uh-ls-1",
        lambda p: item(p, "uh-ls-1")["payload"]["sentence_at"].__setitem__(2, [44.7, 64.5]),
    ),
    (
        "V-14",
        "uh-ls-1",
        lambda p: item(p, "uh-ls-1")["payload"]["sentence_at"].__setitem__(0, [15.0, 15.0]),
    ),
    ("V-15", "uh-ck-1", lambda p: item(p, "uh-ck-1")["answer"].update(value="Reflective")),
    ("V-15", "uh-ck-1", lambda p: item(p, "uh-ck-1")["payload"]["options"].append("reflective")),
    ("V-16", "absorb", lambda p: word(p, "absorb").pop("meaning_vi")),
    ("V-16", "absorb", lambda p: word(p, "absorb").update(meaning_en="to absorb heat")),
    ("V-16", "uh-sq-1", lambda p: item(p, "uh-sq-1")["payload"].pop("title_vi")),
    ("V-16", "uh-sq-1", lambda p: item(p, "uh-sq-1")["payload"].pop("role_en")),
    ("V-16", "uh-sq-1 turn 1", lambda p: turn(p).pop("hint_vi")),
    ("V-17", "listening", lambda p: p["items"].remove(item(p, "uh-ls-3"))),
    ("V-17", "speaking", lambda p: item(p, "uh-sq-3").update(cycle_pos=6)),
    ("V-17", "items.uh-ls-3", lambda p: item(p, "uh-ls-3").update(kind="extra")),
    ("V-18", "schema_version", lambda p: p.update(schema_version=3)),
    ("V-18", "pack_id", lambda p: p.update(pack_id="../other")),
    ("V-18", "topic", lambda p: p.pop("topic")),
    ("V-18", "target_words.absorb.meaning", lambda p: word(p, "absorb").update(meaning="x")),
    ("V-18", "items.uh-ck-1.cycle_pos", lambda p: item(p, "uh-ck-1").update(cycle_pos=7)),
    (
        "V-18",
        "items.uh-ls-1.payload.audio",
        lambda p: item(p, "uh-ls-1")["payload"].update(audio="../secret.mp3"),
    ),
    (
        "V-18",
        "uh-sq-2 turn 1",
        lambda p: [idea.update(id="same") for idea in turn(p, "uh-sq-2")["win"]["ideas"]],
    ),
]


@pytest.mark.req("FR-05", "FR-18", "NFR-12")
@pytest.mark.parametrize(
    ("rule", "where", "damage"), BROKEN, ids=[f"{n}-{b[0]}-{b[1]}" for n, b in enumerate(BROKEN)]
)
def test_each_rule_finds_its_problem(
    rule: str, where: str, damage: Callable[[Data], object]
) -> None:
    data = copy.deepcopy(GOOD)
    damage(data)
    assert (rule, where) in {(problem.rule, problem.where) for problem in problems(data)}


def test_every_rule_is_tested() -> None:
    spec = (PACKS.parent / "docs/new_docs/03_content_pedagogy_spec.md").read_text(encoding="utf-8")
    rules = {line[2:6] for line in spec.splitlines() if line.startswith("| V-")}
    assert {rule for rule, _, _ in BROKEN} == rules


@pytest.mark.req("FR-05")
def test_speaking_may_ask_for_words_taught_on_the_same_day() -> None:
    data = copy.deepcopy(GOOD)
    turn(data)["win"]["min_target_words"] = 5  # 3 words at position 0 and 2 at position 1
    assert problems(data) == []


@pytest.mark.parametrize(
    ("seconds", "fits"), [(59.9, False), (60.0, True), (90.0, True), (90.1, False), (None, False)]
)
def test_audio_length_limits(seconds: float | None, fits: bool) -> None:
    found = problems(GOOD, {**AUDIO, "uh-ck-a.mp3": seconds})
    assert [problem.rule for problem in found] == ([] if fits else ["V-07"])


def test_the_same_question_about_another_text_is_allowed() -> None:
    data = copy.deepcopy(GOOD)
    item(data, "uh-ck-5")["payload"]["question"] = item(data, "uh-ck-4")["payload"]["question"]
    assert problems(data) == []


def test_a_second_pack_cannot_reuse_words_or_item_ids() -> None:
    pack = parse_pack(GOOD)
    assert isinstance(pack, PackFile)
    assert clashes(pack, {"other"}, {"other-1"}) == []
    found = clashes(pack, {"ABSORB"}, {"uh-ck-1"})
    assert [(p.rule, p.where) for p in found] == [("V-11", "absorb"), ("V-07", "uh-ck-1")]

    data = copy.deepcopy(GOOD)
    word(data, "absorb")["lemma"] = "Absorb"
    capital = parse_pack(data)
    assert isinstance(capital, PackFile)
    assert [p.where for p in clashes(capital, {"absorb"}, set())] == ["Absorb"]


@pytest.mark.parametrize("data", [None, [], "text", {}, {"items": 3, "target_words": [1]}])
def test_nonsense_is_reported_and_never_crashes(data: object) -> None:
    found = parse_pack(data)
    assert isinstance(found, list)
    assert {problem.rule for problem in found} == {"V-18"}


# --- MP3


def test_mp3_length_of_real_files() -> None:
    """Lengths measured with a real decoder (miniaudio)."""
    known = {"uh-ls-1.mp3": 63.744, "uh-ls-2.mp3": 72.912, "uh-ls-3.mp3": 76.680}
    for name, seconds in known.items():
        assert AUDIO[name] == pytest.approx(seconds, abs=0.03)


def test_mp3_length_ignores_tags() -> None:
    data = (PACK_1 / "uh-ls-1.mp3").read_bytes()
    tag = b"ID3\x04\x00\x00" + bytes([0, 0, 1, 2]) + bytes(130)  # 1 * 128 + 2 bytes
    assert mp3_seconds(tag + data) == mp3_seconds(data)
    assert mp3_seconds(data + b"TAG" + bytes(125)) == mp3_seconds(data)


def test_mpeg1_frames() -> None:
    frame = bytes.fromhex("fffb9000") + bytes(413)  # 128 kbit/s, 44.1 kHz: 417 bytes
    padded = bytes.fromhex("fffb9200") + bytes(414)  # one byte longer
    assert mp3_seconds((frame + padded) * 50) == pytest.approx(100 * 1152 / 44100)


@pytest.mark.parametrize(
    "data", [b"", b"ID3", b"RIFF" + bytes(5000), (PACK_1 / "uh-ls-1.mp3").read_bytes()[:-50]]
)
def test_files_that_are_not_whole_mp3s(data: bytes) -> None:
    assert mp3_seconds(data) is None
