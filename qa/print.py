"""Render the player manual and printable components. All inputs are local."""

import argparse
import hashlib
import re
import subprocess
import tempfile
from html import unescape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from tabletop import print_html

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "player"
FONT_HASH = "a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da"


def pdf_faces(font_path, text, temp):
    if hashlib.sha256(font_path.read_bytes()).hexdigest() != FONT_HASH:
        raise ValueError(
            "Noto Sans SC has changed. Review the upstream revision and license."
        )
    font = TTFont(font_path)
    codepoints = {ord(c) for c in text if c not in "\n\r\t"} | set(range(32, 127))
    missing = codepoints.difference(font.getBestCmap())
    if missing:
        raise ValueError(f"Missing glyphs: {sorted(missing)}")
    job = subset.Subsetter()
    job.populate(unicodes=codepoints)
    job.subset(font)
    # Static faces keep the Chinese text searchable in Chrome's PDF output.
    for weight in (400, 700):
        cut = instantiateVariableFont(font, {"wght": weight}, updateFontNames=True)
        cut.save(temp / f"{weight}.ttf")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("font", type=Path)
    parser.add_argument("out", type=Path, help="empty staging directory")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        raise ValueError("Choose an empty staging directory.")
    player = SITE / "index.html"
    html = player.read_text(encoding="utf-8")
    cards = print_html(html)
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        (temp / "tabletop.html").write_text(cards, encoding="utf-8")
        text = unescape(re.sub(r"<[^>]*>", "", html + cards))
        pdf_faces(args.font, text, temp)
        subprocess.run(
            ["node", ROOT / "qa/render.cjs", player, temp, args.out.resolve()],
            check=True,
        )


if __name__ == "__main__":
    main()
