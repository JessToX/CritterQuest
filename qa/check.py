"""Verify actual player files independently of the PDF generator."""

import re
import sys
import unicodedata
from collections import Counter
from hashlib import sha256
from html import unescape
from itertools import combinations
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "player"
# Locked to the verified DOCX, excluding whitespace and table pipes.
TEXT_DIGEST = "56451a83990b8b0b8151792680a704003b66dc3dde3080e69db58dded7ed56b2"
FOODS = ["种子", "鱼", "骨头", "奶酪"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compact(value):
    return re.sub(r"[\s|]", "", value)


def verify_manual(folder):
    html = (folder / "index.html").read_text(encoding="utf-8")
    sections = re.findall(r'<div class="source">(.*?)</div>', html, re.DOTALL)
    require(len(sections) == 4, "Expected four sections of official text")
    text = compact(unescape(re.sub(r"<[^>]*>", "", "".join(sections))))
    require(
        sha256(text.encode()).hexdigest() == TEXT_DIGEST,
        "HTML differs from official V7.1",
    )
    require(
        re.findall(r'<h3 id="s(\d\d)"', html) == [f"{i:02d}" for i in range(1, 17)],
        "Chapter numbers or order changed",
    )
    require(
        not re.search(
            r"<(script|iframe|object|embed|base|form|img)\b|\son\w+=|url\(",
            html,
            re.IGNORECASE,
        ),
        "Unexpected active or external content",
    )
    reader = check_pdf(folder / "guide.pdf", 5)
    actual = "".join(
        "".join(page.extract_text().strip().splitlines()[1:-1])
        for page in reader.pages[1:]
    )
    require(
        compact(unicodedata.normalize("NFKC", actual))
        == unicodedata.normalize("NFKC", text),
        "PDF does not reproduce §01–16",
    )
    first = compact(reader.pages[0].extract_text())
    opening = re.search(r'<article [^>]*id="first">(.*?)</article>', html, re.DOTALL)
    require(opening, "Missing teaching page")
    quick = compact(unescape(re.sub(r"<[^>]+>", "", opening.group(1))))
    require("市场种子骨头＋2币种子Rotten" in quick, "Check example market order")
    for item in (
        "种子×2",
        "鱼×1",
        "骨头×1",
        "Q01",
        "小夏先手，有种子、鱼、3币。阿乐有鱼、奶酪、3币。桌上是Q11、Q01、Q07。",
        "付3币到储备，先搁下种子，补市场，再收牌。",
        "储备有37币，轮到阿乐。",
        "不补订单、不抽牌、不整理。",
        "抽牌前交了单但还没赢，就补订单，照常抽牌，抽完不能再交。",
        "订单堆都剩9张",
        "主牌堆从顶往下放“＋2币”、骨头。订单堆顶放Q12。",
        "每回合最多一单",
        "补出“＋2币”只展示",
        "Q12",
        "0张食物、0币、1单",
        "标准局第3单或快速局第2单",
    ):
        require(item in first and item in quick, "Check the example: " + item)
    for n in (2, 3, 4):
        counts = f"{n}人{40 - 3 * n}币{79 - 2 * n - 5}张"
        require(
            counts in first and counts in quick,
            f"Check count for {n} players",
        )
    print(f"§01–16: {len(text)} characters. Setup and Q01 example verified.")


def check_pdf(path, expected):
    data = path.read_bytes()
    require(
        data.startswith(b"%PDF-") and b"/Users/" not in data and b"file://" not in data,
        f"PDF header or local path: {path.name}",
    )
    reader = PdfReader(path, strict=True)
    require(
        not reader.is_encrypted and len(reader.pages) == expected,
        "PDF pages/encryption",
    )
    root = reader.trailer["/Root"]
    require(
        all(key not in root for key in ("/OpenAction", "/AA", "/AcroForm", "/Names")),
        "Unexpected PDF action or embedded file",
    )
    names = reader.named_destinations
    for page in reader.pages:
        require(
            abs(page.mediabox.width - 595.28) < 1
            and abs(page.mediabox.height - 841.89) < 1,
            "Page must be A4",
        )
        for annotation in page.get("/Annots", []):
            link = annotation.get_object()
            require(
                link.get("/Subtype") == "/Link"
                and link.get("/Dest") in names
                and "/A" not in link
                and "/AA" not in link,
                "Non-local or broken PDF link",
            )
        for ref in page["/Resources"]["/Font"].values():
            font = ref.get_object()
            require("NotoSansSC" in str(font.get("/BaseFont")), "Unexpected font")
            descriptor = font["/DescendantFonts"][0].get_object()["/FontDescriptor"]
            require(
                "/FontFile2" in descriptor and "/ToUnicode" in font,
                "Missing searchable font",
            )
    return reader


def cell(page, x, y, width, height):
    # Dimensions in mm, with a 1 mm safety margin at each cut.
    box = tuple(n * 72 / 25.4 for n in (x, y, x + width, y + height))
    cut = page.crop(box)
    for c in cut.chars:
        if not c["text"].strip():
            continue
        require(
            min(
                c["x0"] - box[0],
                c["top"] - box[1],
                box[2] - c["x1"],
                box[3] - c["bottom"],
            )
            >= 72 / 25.4,
            f"Text touches cut: page {page.page_number}, x={x}, y={y}",
        )
    return cut.extract_text().splitlines()


def expected_orders():
    for double in FOODS:
        for singles in combinations([food for food in FOODS if food != double], 2):
            yield "".join(
                f"{food}×{2 if food == double else 1}"
                for food in FOODS
                if food == double or food in singles
            )


def verify_cards(folder):
    file = folder / "tabletop.pdf"
    check_pdf(file, 6)
    actions = {
        "Super": "追加抽牌收牌的人再抽1张并处理。整条事件链结束后才弃本牌，后抽的Super先结算。",
        "Fresh": "交换食物收牌人从自己和市场各选1张普通食物，必须互换，同种也行。任一边没有就跳过。随后弃本牌。",
        "Rotten": "弃掉食物收牌的人从自己的普通食物中选1张弃掉。没有就跳过。随后弃本牌。",
    }
    found = Counter()
    with pdfplumber.open(file) as doc:
        for page in doc.pages[:5]:
            for idx in range(16):
                lines = cell(page, 13 + idx % 4 * 46, 22 + idx // 4 * 60, 46, 60)
                if page.page_number == 5 and idx == 15:
                    require(lines == ["留空，不入牌堆"], "Mark unused slot")
                    continue
                kind = compact(lines[1])
                found[kind] += 1
                cost = "普通食物售价3币" if kind in FOODS else "事件售价2币"
                require(compact(lines[0]) == cost, "Incorrect card cost: " + kind)
                note = compact("".join(lines[2:]))
                if kind in actions:
                    require(note == actions[kind], "Incorrect effect: " + kind)
                if kind in FOODS:
                    require(
                        note == "公开摆在自己面前。交单时按要求弃置。",
                        "Incorrect food text",
                    )
                if kind.startswith("＋"):
                    require(
                        note
                        == f"获币先弃本牌，再从公共储备拿{kind[1:]}。不够就只拿剩下的，不记欠款。",
                        "Gain timing",
                    )
                if kind.startswith("−"):
                    require(
                        note
                        == f"扣币先交回{kind[1:]}到公共储备。不够就交到0币，不欠钱。随后弃本牌。",
                        "Loss timing",
                    )
        expected = {name: 12 for name in FOODS}
        expected.update(Super=4, Rotten=4, Fresh=4)
        expected.update(
            {"＋1币": 6, "＋2币": 5, "＋3币": 4, "−1币": 2, "−2币": 1, "−3币": 1}
        )
        require(found == expected, f"Main cards: {found}")
        for idx, demand in enumerate(expected_orders()):
            lines = cell(doc.pages[5], 13 + idx % 4 * 46, 22 + idx // 4 * 60, 46, 60)
            require(
                compact("".join(lines))
                == f"公共订单Q{idx + 1:02d}{demand}交出4张普通食物",
                f"Wrong order Q{idx + 1:02d} {lines}",
            )
        for idx in range(40):
            lines = cell(
                doc.pages[5], 13 + idx % 10 * 18.4, 202 + idx // 10 * 15, 18.4, 15
            )
            require(compact("".join(lines)) == "1币", f"Coin {idx + 1}")
    print(
        "Cut grid: 48 food + 31 events; Q01–Q12; 40 single coins. A4 and fonts verified."
    )


def verify_delivery(folder):
    # This is the approved noncommercial notice, including attribution for embedded glyphs.
    notice = (folder / "NOTICE.txt").read_bytes()
    require(sha256(notice).hexdigest() ==
            "72b8fbd7f3ccd408e645797e5e184f0a7174495ccf9f4db1cebe8949f682184c",
            "Review any change to the existing game or font notice")
    readme = (folder / "README.txt").read_text(encoding="utf-8-sig")
    html = (folder / "index.html").read_text(encoding="utf-8")
    for label in ("guide.pdf 第 1 页", "tabletop.pdf", "index.html", "NOTICE.txt",
                  "非商业授权", "每回合最多交一单", "达标立即结束"):
        require(label in readme, "Readme: " + label)
    for label in ("A4", "单面", "实际大小（100%）", "6 页", "前 3 页"):
        require(label in html, "Print hint: " + label)
    ids = re.findall(r'\sid="([^"]+)"', html)
    require(len(set(ids)) == len(ids), "Repeated id")
    links = re.findall(r'\shref="([^"]+)"', html)
    require(sorted(h for h in links if not h.startswith("#")) ==
            ["NOTICE.txt", "guide.pdf", "tabletop.pdf"], "Unexpected player link")
    require(all(h[1:] in ids for h in links if h.startswith("#")), "Broken anchor")
    print("Local links, print instructions and noncommercial notice verified.")


def verify(folder):
    verify_manual(folder)
    verify_cards(folder)
    verify_delivery(folder)


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else SITE)
