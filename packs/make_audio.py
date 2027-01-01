# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["kokoro-onnx==0.7.0", "lameenc==1.9.0"]
# ///
"""Create the listening audio of a pack with Kokoro (D-11). Runs on the author's machine only.

    uv run packs/make_audio.py packs/urban-heat-01 --models <folder>

<folder> holds kokoro-v1.0.onnx and voices-v1.0.bin, from the release model-files-v1.1 of
https://github.com/thewh1teagle/kokoro-onnx

Each segment of audio.json is spoken on its own and then joined, so the time of every dictated
sentence is known. `duration_sec` and `sentence_at` are written back to pack.json.
"""

import argparse
import json
from pathlib import Path

import lameenc
import numpy as np
from kokoro_onnx import Kokoro

PAUSE = 0.8  # seconds of silence between segments
BEFORE, AFTER = 0.2, 0.35  # room around a replayed sentence; must fit inside PAUSE
QUIET = 0.01
PEAK = 0.8


def trim(audio: np.ndarray) -> np.ndarray:
    loud = np.flatnonzero(np.abs(audio) > QUIET)
    if not loud.size:
        raise SystemExit("A segment came out silent.")
    return audio[loud[0] : loud[-1] + 1]


def to_mp3(audio: np.ndarray, rate: int) -> bytes:
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(64)
    encoder.set_in_sample_rate(rate)
    encoder.set_channels(1)
    encoder.set_quality(2)
    encoder.silence()
    samples = (audio / np.abs(audio).max() * PEAK * 32767).astype("<i2")
    return bytes(encoder.encode(samples.tobytes()) + encoder.flush())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pack", type=Path)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--only", help="create this file only, for example uh-ls-1.mp3")
    args = parser.parse_args()

    pack_path = args.pack / "pack.json"
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    scripts = json.loads((args.pack / "audio.json").read_text(encoding="utf-8"))
    listening = {i["payload"]["audio"]: i for i in pack["items"] if i["kind"] == "listening"}

    # Check every text first: creating audio is the slow part.
    for name, script in scripts.items():
        dictated = [s["text"] for s in script["segments"] if s.get("dictate")]
        expected = listening[name]["answer"]["sentences"] if name in listening else []
        if dictated != expected:
            raise SystemExit(f"{name}: dictated sentences differ from pack.json")

    model = Kokoro(str(args.models / "kokoro-v1.0.onnx"), str(args.models / "voices-v1.0.bin"))
    for name, script in scripts.items():
        if args.only and name != args.only:
            continue
        pieces: list[np.ndarray] = []
        sentence_at: list[list[float]] = []
        position, rate = 0, 0
        for segment in script["segments"]:
            audio, rate = model.create(
                segment["text"], voice=script["voice"], speed=script["speed"], lang=script["lang"]
            )
            silence = np.zeros(int(PAUSE * rate), dtype=np.float32)
            spoken = trim(audio)
            start = position + len(silence)
            position = start + len(spoken)
            if segment.get("dictate"):
                sentence_at.append(
                    [round(start / rate - BEFORE, 1), round(position / rate + AFTER, 1)]
                )
            pieces += [silence, spoken]
        pieces.append(np.zeros(int(PAUSE * rate), dtype=np.float32))
        whole = np.concatenate(pieces)
        (args.pack / name).write_bytes(to_mp3(whole, rate))
        duration = round(len(whole) / rate)
        if name in listening:
            listening[name]["payload"] |= {"duration_sec": duration, "sentence_at": sentence_at}
        print(name, script["voice"], f"{duration}s", sentence_at)

    text = json.dumps(pack, ensure_ascii=False, indent=2) + "\n"
    pack_path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
