"""Produce a plain text print proof using the quantities in the V7.1 manual."""

from html import escape
from html.parser import HTMLParser
from pathlib import Path


class OrderGrid(HTMLParser):
    """Read Q01–Q12 directly from §14 of the player file."""

    def __init__(self):
        super().__init__()
        self.rows, self.cell = [], None
        self.in_orders = False

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_orders = dict(attrs).get("class") == "orders"
        if self.in_orders and tag == "tr":
            self.rows.append([])
        if self.in_orders and tag in ("th", "td"):
            self.cell = ""

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if tag == "table":
            self.in_orders = False
        if tag in ("th", "td") and self.cell is not None:
            self.rows[-1].append(self.cell.strip())
            self.cell = None


FOODS = ("种子", "鱼", "骨头", "奶酪")
EFFECTS = {
    "Super": (
        "追加抽牌",
        "收牌的人再抽 1 张并处理。整条事件链结束后才弃本牌，后抽的 Super 先结算。",
    ),
    "Rotten": (
        "弃掉食物",
        "收牌的人从自己的普通食物中选 1 张弃掉。没有就跳过。随后弃本牌。",
    ),
    "Fresh": (
        "交换食物",
        "收牌人从自己和市场各选 1 张普通食物，必须互换，同种也行。任一边没有就跳过。随后弃本牌。",
    ),
}


def face(kind, title, subtitle, note, *, food=False):
    tag = "普通食物" if food else "事件"
    price = 3 if food else 2
    return f"""<article class="{kind}">
      <div class="bar"><b>{tag}</b><span>售价 {price} 币</span></div>
      <h2>{title}</h2><p class="sub">{subtitle}</p><p class="note">{note}</p>
    </article>"""


def coin(amount):
    if amount > 0:
        return face(
            "gain",
            f"＋{amount} 币",
            "获币",
            f"先弃本牌，再从公共储备拿 {amount} 币。不够就只拿剩下的，不记欠款。",
        )
    return face(
        "lose",
        f"−{-amount} 币",
        "扣币",
        f"先交回 {-amount} 币到公共储备。不够就交到 0 币，不欠钱。随后弃本牌。",
    )


def order(row):
    number, *counts = row
    demands = [
        f"<li><b>{food}</b><b>× {int(n)}</b></li>"
        for food, n in zip(FOODS, counts, strict=True)
        if int(n)
    ]
    return f"""<article class="order">
      <div class="bar"><b>公共订单</b><b>{escape(number)}</b></div>
      <ul>{"".join(demands)}</ul><p>交出 4 张普通食物</p>
    </article>"""


def sheets(html):
    grid = OrderGrid()
    grid.feed(html)
    if len(grid.rows) != 13 or [cell.split()[0] for cell in grid.rows[0][1:]] != list(
        FOODS
    ):
        raise ValueError("§14 订单表格式已变。请先复核。")
    foods = [
        face(
            "food",
            food,
            "普通食物",
            "公开摆在自己面前。\n交单时按要求弃置。",
            food=True,
        )
        for food in FOODS
        for _ in range(4)
    ]
    events = [
        face("effect", t, label, description)
        for t, (label, description) in EFFECTS.items()
        for _ in range(4)
    ]
    losses = [coin(n) for n in (-1, -1, -2, -3)]
    gains = [coin(n) for n, count in [(1, 6), (2, 5), (3, 4)] for _ in range(count)]
    blank = "<aside>留空，不入牌堆</aside>"
    coins = '<div class="tokens">' + "<b>1 币</b>" * 40 + "</div>"
    pages = [("普通食物　16 张", foods)] * 3 + [
        ("事件　16 张", events + losses),
        ("事件　15 张", gains + [blank]),
        ("订单 12 张　筹码 40 枚", [order(row) for row in grid.rows[1:]] + [coins]),
    ]
    for page, (label, items) in enumerate(pages, 1):
        tip = (
            "给 12 张订单的背面都标同一个“单”字，与主牌分开洗。最下方按小格剪成 40 枚筹码。"
            if page == 6
            else "单面印在同一种不透光的纸上。主牌背面保持一致。沿虚线裁切，市场展示的事件不执行。"
        )
        yield f"""<section>
          <header><strong>CritterQuest　V7.1</strong><b>{label}</b><span>{page} / 6</span></header>
          <div class="sheet">{"".join(items)}</div>
          <p class="tip">{tip}</p>
          <footer>JessToX · 文字试打件　游戏内容沿用现行非商业授权<span>A4　100%　每张 46 × 60 mm</span></footer>
        </section>"""


def print_html(guide):
    style = Path(__file__).with_name("tabletop.css").read_text(encoding="utf-8")
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <title>CritterQuest V7.1 · 文字试打件</title><style>{style}</style>
    <body>{"".join(sheets(guide))}</body></html>"""
