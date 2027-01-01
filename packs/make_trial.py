"""Build a page to try out a pack by hand before approving it (T-03, T-16).

    python packs/make_trial.py packs/urban-heat-01

The result is dist/trial-<pack_id>/: index.html and the audio files. It is not part of the app.
Answers are scrambled, so reading the page source does not spoil them, but they are not secret.
"""

import base64
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent


def scramble(text: str) -> str:
    data = bytes(byte ^ (37 + i * 7) % 251 for i, byte in enumerate(text.encode("utf-8")))
    return base64.b64encode(data).decode("ascii")


def main() -> None:
    folder = Path(sys.argv[1])
    pack = json.loads((folder / "pack.json").read_text(encoding="utf-8"))
    out = HERE.parent / "dist" / f"trial-{pack['pack_id']}"
    out.mkdir(parents=True, exist_ok=True)
    page = (HERE / "trial" / "template.html").read_text(encoding="utf-8")
    page = page.replace("__DATA__", scramble(json.dumps(pack, ensure_ascii=False)))
    page = page.replace("Làm thử gói học</title>", f"Làm thử gói {pack['topic']}</title>")
    (out / "index.html").write_text(page, encoding="utf-8", newline="\n")
    for name in {i["payload"]["audio"] for i in pack["items"] if i["payload"].get("audio")}:
        shutil.copyfile(folder / name, out / name)
    print(out)


if __name__ == "__main__":
    main()
