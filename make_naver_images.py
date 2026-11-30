"""네이버 블로그용 이미지 생성 — 계산기 캡처 + 원본 도식.

네이버는 직접 만든 이미지를 높게 평가하고, 다른 블로그와 겹치는 무료 이미지는 불리하다.
여기서 만드는 것은 전부 우리 자산이라 저작권 문제가 없다.

    python -X utf8 make_naver_images.py
결과: assets/naver_img/*.png
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from naver_paste import PALETTE

OUT = Path(__file__).parent / "assets" / "naver_img"
CALC_DIR = Path(__file__).parent / "assets" / "calc"
W = 860  # 네이버 본문 기준 넉넉한 폭

FONT = "'Malgun Gothic','맑은 고딕',system-ui,sans-serif"

CARD_CSS = f"""
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: {FONT}; background: #fff; }}
.card {{ width: {W}px; padding: 34px 0; background: #fff; word-break: keep-all; }}  /* 좌우 여백 0: 블로그 본문 폭에 꽉 차게(2026-10-15 사용자 요청 — 38px 여백 때문에 구분선보다 좁아 보였다) */
h2 {{ font-size: 30px; color: #1a1a1a; margin-bottom: 6px; letter-spacing: -0.5px; word-break: keep-all; }}
.sub {{ font-size: 16px; color: #888; margin-bottom: 24px; }}
.row {{ display: flex; align-items: center; gap: 14px; padding: 16px 18px;
        border-radius: 12px; background: #f6f8fa; margin-bottom: 10px; }}
.row .tag {{ min-width: 92px; font-size: 19px; font-weight: 700; color: #1b64da; }}
.row .txt {{ font-size: 19px; color: #333; }}
.row .num {{ margin-left: auto; font-size: 21px; font-weight: 700; color: #1a1a1a; }}
.foot {{ margin-top: 20px; font-size: 14px; color: #999; }}
.bar {{ display: flex; height: 84px; border-radius: 10px; overflow: hidden; margin: 10px 0 14px; }}
.seg {{ display: flex; flex-direction: column; align-items: center; justify-content: center;
        gap: 3px; text-align: center; line-height: 1.3;
        font-size: 16px; font-weight: 500; color: #fff; }}
.seg b {{ font-size: 18px; font-weight: 700; }}
.legend {{ display: flex; gap: 22px; font-size: 15px; color: #555; margin-top: 4px; }}
.legend i {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; }}

/* 계산 흐름(공식) 카드 — 단계를 화살표로 잇는다 */
.flow {{ display: flex; align-items: stretch; gap: 10px; margin: 18px 0 8px; }}
.flow .step {{ flex: 1; border-radius: 16px; padding: 22px 14px; text-align: center;
               background: linear-gradient(180deg, #f8fafc 0%, #eef1f5 100%);
               border: 1px solid #e8ebef; }}
.flow .step .k {{ font-size: 13px; font-weight: 700; color: #1b64da; letter-spacing: .3px; }}
.flow .step .v {{ font-size: 23px; font-weight: 800; color: #1a1a1a; margin-top: 8px; line-height: 1.25; }}
.flow .step .d {{ font-size: 13px; color: #868e96; margin-top: 6px; }}
.flow .arrow {{ display: flex; align-items: center; font-size: 24px; color: #ced4da; font-weight: 700; }}
.range {{ display: flex; gap: 12px; margin: 4px 0 14px; }}
.range .pill {{ flex: 1; border-radius: 14px; padding: 16px 18px; color: #fff; }}
.range .pill .t {{ font-size: 14px; opacity: .9; font-weight: 600; }}
.range .pill .n {{ font-size: 26px; font-weight: 800; margin-top: 4px; }}
.range .gap {{ text-align: center; align-self: center; font-size: 14px; color: #999; min-width: 90px; }}

/* 예시 비교 카드 — 세 금액을 나란히 */
.exgrid {{ display: flex; gap: 14px; margin: 6px 0 10px; }}
.exgrid .ex {{ flex: 1; border-radius: 16px; padding: 20px 16px; background: #fff;
               border: 1px solid #eceef1; box-shadow: 0 3px 14px rgba(20,30,50,.06); }}
.exgrid .ex .badge {{ display: inline-block; padding: 5px 12px; border-radius: 20px;
                       font-size: 13px; font-weight: 700; color: #fff; }}
.exgrid .ex .pay {{ font-size: 15px; color: #868e96; margin-top: 12px; }}
.exgrid .ex .amt {{ font-size: 25px; font-weight: 800; color: #1a1a1a; margin-top: 3px; }}
.exgrid .ex .note {{ font-size: 12.5px; color: #adb5bd; margin-top: 10px; line-height: 1.5; }}

/* 2026-10-09 추가 형태 4종 — 강조색(--accent) 머리띠가 붙는다. 기존 카드는 이 규칙을 쓰지 않는다 */
.band {{ height: 10px; border-radius: 6px; margin-bottom: 22px; background: var(--accent); }}
.hero {{ display: flex; align-items: baseline; gap: 12px; margin: 10px 0 4px; }}
.hero .big {{ font-size: 96px; font-weight: 800; letter-spacing: -3px; line-height: 1; color: var(--accent); }}
.hero .unit {{ font-size: 30px; font-weight: 700; color: #333; }}
.hero-desc {{ font-size: 20px; color: #444; margin-top: 14px; line-height: 1.5; }}
.bars .b {{ margin-bottom: 16px; }}
.bars .lab {{ display: flex; justify-content: space-between; align-items: baseline;
              font-size: 18px; color: #333; margin-bottom: 7px; }}
.bars .lab b {{ font-size: 21px; color: #1a1a1a; }}
.bars .track {{ height: 26px; border-radius: 13px; background: #eef1f5; overflow: hidden; }}
.bars .fill {{ height: 100%; border-radius: 13px; background: var(--accent); }}
.tl {{ margin: 10px 0 4px 12px; padding-left: 30px; border-left: 3px solid #dfe3e8; }}
.tl .ev {{ position: relative; padding-bottom: 22px; }}
.tl .ev:last-child {{ padding-bottom: 2px; }}
.tl .ev::before {{ content: ''; position: absolute; left: -41px; top: 3px; width: 13px; height: 13px;
                   border-radius: 50%; background: var(--accent); border: 3px solid #fff;
                   box-shadow: 0 0 0 2px var(--accent); }}
.tl .when {{ font-size: 15px; font-weight: 700; color: var(--accent); }}
.tl .what {{ font-size: 20px; font-weight: 700; color: #1a1a1a; margin-top: 2px; }}
.tl .why {{ font-size: 15px; color: #777; margin-top: 3px; }}
.chk .it {{ display: flex; gap: 14px; align-items: flex-start; padding: 14px 16px;
            border-radius: 12px; background: #f6f8fa; margin-bottom: 10px; }}
.chk .box {{ flex: none; width: 26px; height: 26px; border-radius: 7px; background: var(--accent);
             color: #fff; font-size: 17px; font-weight: 800;
             display: flex; align-items: center; justify-content: center; }}
.chk .t {{ font-size: 19px; color: #222; line-height: 1.4; }}
.chk .t small {{ display: block; font-size: 14px; color: #888; margin-top: 3px; }}
"""

# 카테고리마다 강조색 하나. 흰 바탕에 회색 줄만 있던 카드가 '글 같은 이미지'로 보였다.
ACCENT = {"실업급여": "#1b64da", "근로장려금": "#12b886", "세금": "#f76707", "연금·건강보험": "#7048e8"}
CARD_ZOOM = 1.5


def post_look(num: int) -> str:
    """14편부터 카드의 accent 자리에 넣는다 — 그 글의 박스·표와 같은 색(naver_paste.PALETTE) + 글자 1.5배.

    카드는 860px로 그리지만 폰에서는 360px 안팎으로 줄어든다. 15px 설명 줄이 6px 남짓이 돼 34번 카드가 안 읽혔다.
    `_framed`의 `style='--accent:…'`에 그대로 들어가므로 색 뒤에 zoom 선언을 붙여 보낸다. 13편까지는 ACCENT 그대로다.
    """
    return f"{PALETTE[num % len(PALETTE)][1]};zoom:{CARD_ZOOM}"


def card_html(body: str) -> str:
    return f"<style>{CARD_CSS}</style><div class='card'>{body}</div>"


def _framed(accent: str, title: str, sub: str, inner: str, foot: str) -> str:
    return card_html(f"<div style='--accent:{accent}'><div class='band'></div><h2>{title}</h2>"
                     f"<p class='sub'>{sub}</p>{inner}<p class='foot'>{foot}</p></div>")


class Card(str):
    """HTML 카드 + 만든 재료. `--canva-data`가 같은 재료로 Canva 템플릿을 채운다."""
    kind: str
    args: tuple


def _card(html: str, kind: str, *args) -> Card:
    c = Card(html)
    c.kind, c.args = kind, args
    return c


def hero_card(accent, title, sub, big, unit, desc, foot) -> str:
    """답이 되는 숫자 하나를 크게."""
    return _card(_framed(accent, title, sub, f"<div class='hero'><span class='big'>{big}</span>"
                         f"<span class='unit'>{unit}</span></div><p class='hero-desc'>{desc}</p>", foot),
                 "hero", title, sub, big, unit, desc, foot)


def bar_card(accent, title, sub, rows, foot) -> str:
    """값의 크기 차이를 막대 길이로. rows: [(이름, 표시값, 0~100 비율)]"""
    bars = "".join(f"<div class='b'><div class='lab'><span>{n}</span><b>{v}</b></div>"
                   f"<div class='track'><div class='fill' style='width:{p}%'></div></div></div>" for n, v, p in rows)
    return _card(_framed(accent, title, sub, f"<div class='bars'>{bars}</div>", foot), "bar", title, sub, rows, foot)


def timeline_card(accent, title, sub, events, foot) -> str:
    """날짜·순서가 있는 절차. events: [(언제, 무엇, 설명)]"""
    evs = "".join(f"<div class='ev'><div class='when'>{w}</div><div class='what'>{x}</div>"
                  f"<div class='why'>{y}</div></div>" for w, x, y in events)
    return _card(_framed(accent, title, sub, f"<div class='tl'>{evs}</div>", foot), "timeline", title, sub, events, foot)


def checklist_card(accent, title, sub, items, foot) -> str:
    """확인할 것의 목록. items: [(항목, 보충 설명)]"""
    its = "".join(f"<div class='it'><div class='box'>✓</div><div class='t'>{a}<small>{b}</small></div></div>"
                  for a, b in items)
    return _card(_framed(accent, title, sub, f"<div class='chk'>{its}</div>", foot), "checklist", title, sub, items, foot)


# ── Canva 브랜드 템플릿 (18편~) ─────────────────────────────────
# 자동 채우기는 글자만 넣는다. 색·막대 길이는 채운 뒤 MCP 편집으로 바꾼다 — 그 값도 여기서 같이 낸다.
CANVA_TEMPLATES = {"hero": "EAHYLqz_cuM", "bar": "EAHYL8tWtzI", "timeline": "EAHYL4ay_c4", "checklist": "EAHYLx47n-M"}
CANVA_BAR_MAX = 657.9       # 막대 템플릿에서 100%일 때 막대 폭(px)
CANVA_MAX_LEN = {"desc": 66, "row_label": 18}   # 큰숫자 설명 3줄×22자, 막대 이름 칸 2줄×9자 — 넘치면 칸 밖으로 나간다


def _light(hex_color: str, k: float = 0.25) -> str:
    """글 색을 흰색에 섞은 연한 색 — 짧은 막대용. PALETTE의 배경색은 흰 카드에서 안 보일 만큼 옅다."""
    rgb = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c * k + 255 * (1 - k)):02x}" for c in rgb)


def canva_fields(card: Card) -> dict:
    """카드 재료 → 템플릿 필드. 템플릿 칸 수와 안 맞으면 ValueError — 칸이 남거나 모자라면 시안 글자가 그대로 남는다."""
    k, a = card.kind, card.args
    if k == "hero":
        title, sub, big, unit, desc, foot = a
        if len(str(big)) > 2:      # 3자리부터 숫자가 오른쪽 단위·설명을 덮었다(큰숫자 템플릿 시험)
            raise ValueError(f"큰 숫자는 2자리까지: {big}")
        if len(desc) > CANVA_MAX_LEN["desc"]:
            raise ValueError(f"설명 {len(desc)}자 > {CANVA_MAX_LEN['desc']}자: {desc}")
        return {"title": title, "sub": sub, "big": str(big), "unit": unit, "desc": desc, "foot": foot}
    title, sub, rows, foot = a
    need = {"bar": 2, "timeline": 4, "checklist": 3}[k]
    if len(rows) != need:
        raise ValueError(f"{k} 템플릿은 {need}칸인데 {len(rows)}개다")
    f = {"title": title, "sub": sub, "foot": foot}
    for i, r in enumerate(rows, 1):
        if k == "bar":
            if len(r[0]) > CANVA_MAX_LEN["row_label"]:
                raise ValueError(f"막대 이름 {len(r[0])}자 > {CANVA_MAX_LEN['row_label']}자: {r[0]}")
            f[f"row{i}_label"], f[f"row{i}_value"] = r[0], r[1]
        elif k == "timeline":
            f[f"step{i}"] = f"{r[0]}\n{r[1]}"     # 설명(r[2])은 칸이 좁아 뺀다
        else:
            f[f"item{i}"], f[f"item{i}_desc"] = r
    return f


def canva_data(num: int) -> list:
    """그 편 원고에 자리가 있는 카드들의 템플릿 ID·필드·색. 세션에서 이 값으로 자동 채우기 → 색 → 내보내기를 한다."""
    md = draft_md(f"{num:02d}")
    _, main_c, _ = PALETTE[num % len(PALETTE)]
    out = []
    for name, card in CARDS.items():
        if f"{name}.png" not in md or not isinstance(card, Card):
            continue
        item = {"card": name, "kind": card.kind, "template": CANVA_TEMPLATES[card.kind],
                "fields": canva_fields(card), "color": main_c}
        if card.kind == "bar":
            item["light"] = _light(main_c)
            item["bar_widths"] = [round(CANVA_BAR_MAX * r[2] / 100, 1) for r in card.args[2]]
        out.append(item)
    return out


def canva_selftest():
    h = hero_card("#000", "제목", "부제", "10", "년", "설명", "주석")
    assert canva_fields(h) == {"title": "제목", "sub": "부제", "big": "10", "unit": "년", "desc": "설명", "foot": "주석"}
    b = bar_card("#000", "t", "s", [("가", "18만원", 57), ("나", "31만원", 100)], "f")
    assert canva_fields(b)["row2_value"] == "31만원" and b.args[2][0][2] == 57
    t = timeline_card("#000", "t", "s", [("1월", "내기", "x"), ("2월", "확정", "y"), ("3월", "받기", "z"), ("4월", "끝", "w")], "f")
    assert canva_fields(t)["step3"] == "3월\n받기"
    c = checklist_card("#000", "t", "s", [("a", "a설명"), ("b", "b설명"), ("c", "c설명")], "f")
    assert canva_fields(c)["item2_desc"] == "b설명"
    for bad in (hero_card("#000", "t", "s", "843", "만원", "d", "f"),
                checklist_card("#000", "t", "s", [("a", "b")], "f"),
                hero_card("#000", "t", "s", "3", "년", "가" * 67, "f"),
                bar_card("#000", "t", "s", [("총급여 6,000만원인 사람이 냄 (문턱 180만원)", "18만원", 57), ("나", "1", 100)], "f")):
        try:
            canva_fields(bad)
            raise AssertionError("칸 수·자릿수 위반을 못 잡음")
        except ValueError:
            pass
    assert _light("#1a5276") == "#c6d4dd"
    assert isinstance(CARDS["40_노령연금_기간채우기"], Card) and set(CANVA_TEMPLATES) == {"hero", "bar", "timeline", "checklist"}
    money = cards_thumb_html("연금저축 600, / IRP 300?", "보조", "하단", ["연금저축", "600만원", "IRP", "300만원", "+"], coins=True)
    assert money.count("class='coin'") == 2 and "class='num fit'>600<" in money and "class='unit'>만원<" in money and "class='plus'" in money
    assert money.count("class='main fit'") == 2, "메인의 /는 줄바꿈이다"
    plain = cards_thumb_html("메인?", "보조", "하단", ["A안", "600만원", "B안", "300만원"])
    assert "class='plus'" not in plain and "class='coin'" not in plain and "class='spark'" not in plain, "단순 비교에는 더하기·동전을 넣지 않는다"
    words = cards_thumb_html("메인?", "보조", "", ["연금저축", "한도 넘긴/돈은", "IRP", "남은"])
    assert "class='coin'" not in words and "class='plus'" not in words and ">한도 넘긴<" in words and "btext" not in words.split("</style>")[1], "하단은 생략할 수 있다"
    assert "AI 활용 이미지" in photo_thumb_html("photo_question", None, "질문?", "", "", ai=True) and \
        "AI 활용" not in photo_thumb_html("photo_question", None, "질문?", "", ""), "AI 배경이면 대표사진에 표시"
    ed = editorial_thumb_html(None, "외출모드 / 켜둘까?", "집 비울 때 설정 체크", "난방비 절약", "winter", "left", "", True)
    assert ed.count("class='main fit") == 2 and "main fit acc" in ed and "돈살림표 · AI 활용 이미지" in ed and "card" not in ed.split("</style>")[1], "편집형: 둘째 줄만 강조, 브랜드·AI 표시, 카드 없음"
    q = question_thumb_html("따로 사는 / 부모님도 / 공제될까?", "", "배지", "공제될까?")
    assert q.count("class='main fit'") == 3 and q.count("class='hl'") == 1 and "class='band'" not in q and "class='qsub" not in q.split("</style>")[1]
    for eol in ("\n", "\r\n"):     # 시안 원고(26·27편)가 CRLF라 `## 작성 메모\n`을 못 찾고 배지가 조용히 빠졌다
        m = set_memo(set_memo(f"본문{eol}## 작성 메모{eol}{eol}- 썸네일 문구: a | b{eol}", "썸네일 배지", "새 배지"), "썸네일 문구", "c | d")
        assert "- 썸네일 배지: 새 배지" in m and "- 썸네일 문구: c | d" in m and "a | b" not in m, repr(m)
    assert post_is_live("31", [{"post": "31", "status": "PUBLISHED"}]) and not post_is_live("38", [{"post": "38", "status": "DRAFT", "published": ""}]) and post_is_live("37", [{"post": "37", "status": "HUMAN_REVIEW", "published": "2026-11-08 12:20"}]), "발행 글 대표사진은 --thumb가 다시 그리지 않는다"
    assert published_cards(["61_경정청구_수정신고", "75_경정청구_처리일정"], [{"post": "28", "status": "PUBLISHED"}]) == ["61_경정청구_수정신고"], "발행 글 카드는 --card가 다시 그리지 않는다"
    n = number_thumb_html("총급여의 25%", "나는 넘겼을까?", "배지")
    assert ">총급여의<" in n and ">25%<" in n and "class='card'" not in n.split("</style>")[1] and "class='band'" not in n
    from thumb_gate import MASTER_DIR
    import base64 as _b, io as _io
    from PIL import Image as _I
    full = cards_thumb_html("메인?", "보조", "하단", ["가", "나", "다", "라"], MASTER_DIR / "pig_face.png")
    src = re.search(r"class='mascot' src='data:image/png;base64,([^']+)'", full).group(1)
    w, h = _I.open(_io.BytesIO(_b.b64decode(src))).size
    assert w < 1600 and h == 1200, "전신은 투명 여백을 잘라 넣는다"
    # 대표사진 판정은 thumb_gate.py --selftest가 본다. 여기서는 AI에 글자·돼지를 맡기지 않는지만 고정한다
    p30 = scene_prompt("- 썸네일 문구: 가 | 나\n- 썸네일 장면: a person\n", 30)
    assert "No text" in p30 and "Title at the top" not in p30 and '"가"' not in p30 and "piglet" not in p30.lower()
    assert 'Line 1' in scene_prompt("- 썸네일 문구: 가 | 나\n- 썸네일 장면: a person\n", 29)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "77.yaml").write_text('renderer: "canva"\n', encoding="utf-8")
        (Path(d) / "78.yaml").write_text('renderer: "code"\n', encoding="utf-8")
        assert canva_made("77", Path(d)) and not canva_made("78", Path(d)) and not canva_made("79", Path(d))
    assert canva_made("46"), "46편 manifest가 Canva 표시를 잃으면 --thumb 46이 Canva 대표사진을 덮어쓴다"
    print("selftest OK")


# ── 제목 썸네일 ──────────────────────────────────────────────────
# 정사각형으로 만든다. 12편 썸네일은 가로형(16:9)에 글자를 왼쪽 아래에 뒀는데, 네이버가 목록용으로
# 정사각형으로 자르면서(인물 쪽으로 치우쳐 자른다) 글자가 "…가족 / …만원이 기준입니다"만 남았다.
# 정사각형 원본은 정사각형으로 쓸 때 안 잘리고, 가로로 잘릴 때는 가운데 띠만 남으므로 글자를 그 띠 안에 둔다.
THUMB = 860
BAND = (188, 672)          # 16:9로 가운데를 잘랐을 때 남는 세로 구간
SIDE = 120                 # 글자 좌우 여백
THUMB_FONT = "Jalnan2TTF.ttf"      # 여기어때 잘난체 2
FONT_DIRS = [Path.home() / "AppData/Local/Microsoft/Windows/Fonts", Path("C:/Windows/Fonts")]

THUMB_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Thumb'; }
.thumb { width: %(size)dpx; height: %(size)dpx; position: relative; background-size: cover; background-position: center; }
.thumb::after { content: ''; position: absolute; inset: 0;
                background: linear-gradient(180deg, rgba(0,0,0,.04) 34%%, rgba(0,0,0,.74) 66%%, rgba(0,0,0,.34) 100%%); }
.thumb .txt { position: absolute; left: %(side)dpx; right: %(side)dpx; bottom: %(bottom)dpx; z-index: 1; text-align: center; }
.thumb .l1, .thumb .l2 { -webkit-text-stroke: 11px #111; paint-order: stroke fill; white-space: nowrap; }
.thumb .l1 { font-size: 62px; color: #fff; }
.thumb .l2 { font-size: 84px; color: #ffe033; line-height: 1.12; margin-top: 6px; }
""" % {"size": THUMB, "side": SIDE, "bottom": THUMB - BAND[1] + 24}


def thumb_font() -> Path:
    """썸네일 폰트 파일. 없으면 멈춘다 — 조용히 맑은 고딕으로 바뀌면 썸네일마다 글씨가 달라진다."""
    for d in FONT_DIRS:
        if (d / THUMB_FONT).exists():
            return d / THUMB_FONT
    raise SystemExit(f"썸네일 폰트 {THUMB_FONT}(여기어때 잘난체 2)를 찾지 못했습니다. "
                     f"설치 위치: {' 또는 '.join(str(d) for d in FONT_DIRS)}")


def thumb_text(md: str):
    """원고 작성 메모의 `- 썸네일 문구: 윗줄 | 아랫줄` → (윗줄, 아랫줄). 없으면 None.
    줄 안의 `/`는 줄바꿈이다(정사각형 폭에는 큰 글자 7~8자가 한계)."""
    import re
    m = re.search(r"^- 썸네일 문구:\s*(.+?)\s*\|\s*(.+?)\s*$", md, flags=re.M)
    return (m.group(1), m.group(2)) if m else None


def shoot_thumb(page, photo: Path, line1: str, line2: str, out: Path, font: Path = None, crop_preview: Path = None):
    """대표 사진 위에 제목 문구를 얹은 정사각형 썸네일. 사진은 사용자가 고른 것만 쓴다(AI 생성 없음).
    → 글자가 좌우 여백과 가로 크롭 띠 안에 다 들어갔으면 True"""
    import base64
    import html as html_lib
    font = font or thumb_font()
    mime = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}[photo.suffix.lower()]
    face = (f"@font-face {{ font-family: 'Thumb'; "
            f"src: url(data:font/ttf;base64,{base64.b64encode(font.read_bytes()).decode()}); }}")
    lines = ["<br>".join(html_lib.escape(part.strip()) for part in t.split("/")) for t in (line1, line2)]
    page.set_viewport_size({"width": THUMB, "height": THUMB})
    page.set_content(f"<style>{face}{THUMB_CSS}</style><div class='thumb' style=\"background-image:"
                     f"url('data:image/{mime};base64,{base64.b64encode(photo.read_bytes()).decode()}')\">"
                     f"<div class='txt'><div class='l1'>{lines[0]}</div><div class='l2'>{lines[1]}</div></div></div>")
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(500)
    # 글자의 실제 좌표를 잰다. 외곽선 두께(11px의 절반)만큼 여유를 둔다
    box = page.evaluate("""() => {
        const r = document.createRange(); let l = 1e9, t = 1e9, rt = -1e9, b = -1e9;
        document.querySelectorAll('.l1, .l2').forEach(el => { r.selectNodeContents(el);
            for (const q of r.getClientRects()) { l = Math.min(l, q.left); t = Math.min(t, q.top);
                                                  rt = Math.max(rt, q.right); b = Math.max(b, q.bottom); } });
        return {l, t, r: rt, b, font: document.fonts.check("52px Thumb")};
    }""")
    page.query_selector(".thumb").screenshot(path=str(out))
    if crop_preview:
        page.screenshot(path=str(crop_preview), clip={"x": 0, "y": BAND[0], "width": THUMB, "height": BAND[1] - BAND[0]})
    problems = []
    if not box["font"]:
        problems.append("폰트가 적용되지 않았다")
    if box["l"] < SIDE - 6 or box["r"] > THUMB - SIDE + 6:
        problems.append(f"글자가 좌우 여백을 넘는다 (폭 {box['r'] - box['l']:.0f}px, 한도 {THUMB - 2 * SIDE}px) — `/`로 줄을 나누거나 줄인다")
    if box["t"] < BAND[0] + 12 or box["b"] > BAND[1] - 6:
        problems.append("글자가 가로 크롭 띠를 벗어난다 — 줄 수를 줄인다")
    for x in problems:
        print(f"  ⚠ 썸네일: {x}  [{line1} | {line2}]")
    return not problems


# ── 15편~ 썸네일 두 유형 (NAVER_GUIDE 「벤치마크 템플릿 시험」) ─────────────
# scene: 벤치마크(sky09020) 대표 이미지는 Gemini가 글자까지 그린 그림이다(구석에 Gemini 표시가 남아 있었다).
#        글꼴을 얹어 흉내 내지 않고 같은 방식으로 만든다 — `--prompt NN`이 프롬프트를 내고, 코드는 정사각형 맞춤과 AI 표시만 한다.
# card:  사진 위에 카드를 코드로 얹는다. 글꼴은 상업 이용이 확인된 잘난체 2(G마켓 산스는 라이선스 원문을 못 찾았다, 2026-10-14).
OLIVE, CORAL = "#556b2f", "#ff6f61"

# 그림체는 2026-10-14 컨셉 시험에서 S1(반실사 페인팅 + 새싹돼지 조연)으로 정했다 — NAVER_GUIDE 「썸네일 컨셉 결정」.
# 새싹돼지는 글마다 같은 모습이어야 해서 MASCOT 문구를 바꾸지 않는다.
MASCOT = ("a chubby pastel-pink baby piglet with a small two-leaf green sprout on its head, "
          "round black eyes, rosy cheeks, tiny olive-green scarf")
SCENE_PROMPT = """Square 1:1 image, semi-realistic Korean webtoon digital painting with realistic human proportions and detailed faces, soft painterly shading, cinematic warm indoor lighting, olive, beige and coral tones.
A small cute mascot character appears beside the people, reacting to the situation, drawn in a soft 3D-like style that blends into the scene: """ + MASCOT + """.
Scene: {scene}
Composition: {composition}
Do not use the pose of resting the chin on a hand, and do not default to people sitting at a dining table.
Generic characters only (no real people), no brand logos, no real company or government names, marks or documents.
Keep the top 28% of the image a calm, uncluttered background for the title.
Title at the top, centered, in a heavy, clean Korean gothic typeface with a thick white outline and a soft drop shadow:
Line 1 — large, about 9% of the image height, color {color}: "{line1}"
Line 2 — about half the size of line 1, color #1a1a1a: "{line2}"
Render the Korean title exactly as written. No other text, numbers or labels anywhere in the image."""


def memo_value(md: str, key: str):
    import re
    m = re.search(rf"^- {re.escape(key)}:\s*(.+?)\s*$", md, flags=re.M)
    return m.group(1) if m else None


# 15~17편 썸네일이 전부 '식탁에 앉아 턱 괴고 종이·폰 보기'였다(2026-10-16 사용자 지적). 구도를 작성 메모에서 고르고
# 바로 앞 편과 같은 구도는 check_naver가 막는다. 목록은 check_naver.COMPOSITIONS와 같은 키를 쓴다.
from check_naver import COMPOSITIONS, V2_FROM, V2_THUMBS


def scene_prompt(md: str, num: int) -> str:
    line1, line2 = (t.replace("/", " ").strip() for t in thumb_text(md))
    comp = COMPOSITIONS.get(memo_value(md, "썸네일 구도") or "", "a natural, varied composition that fits the scene")
    if num >= V2_FROM:      # 30편부터 한글은 코드로 얹는다(명세 16.1). 모델에는 글자 없는 배경만 맡긴다
        head = SCENE_PROMPT.split("Title at the top")[0].format(scene=memo_value(md, "썸네일 장면"), composition=comp)
        head = re.sub(r"A small cute mascot.*?\n", "", head)      # 프로필과 다른 돼지가 그려진다. 돼지는 넣지 않는다
        return head + "No text, letters, numbers or labels anywhere in the image. No mascot or animal characters."

    return SCENE_PROMPT.format(scene=memo_value(md, "썸네일 장면"), composition=comp,
                               color=PALETTE[num % len(PALETTE)][1], line1=line1, line2=line2)


# ── 30편~ 대표사진: 코드 렌더 + 등록 자산 (판정은 thumb_gate.py) ─────────
def _thumb_page(body: str, extra_css: str = "") -> str:
    """compare·headline·number 공통 틀(1080 좌표)."""
    import base64
    green, dark, band = "#116530", "#222", "#207d31"
    face = f"@font-face{{font-family:'T';src:url(data:font/ttf;base64,{base64.b64encode(thumb_font().read_bytes()).decode()})}}"
    css = f"""{face}*{{margin:0;padding:0;box-sizing:border-box}}
.t{{width:1080px;height:1080px;position:relative;overflow:hidden;background:#fefcf5;font-family:'T'}}
.fit{{white-space:nowrap;display:block}}
.hero{{position:absolute;left:65px;width:950px;top:46px;height:344px;display:flex;flex-direction:column;justify-content:center;text-align:center;color:{green};font-size:150px;line-height:1.12;letter-spacing:-3px}}
.sub{{position:absolute;left:65px;width:950px;top:398px;text-align:center;color:{dark};font-size:76px;line-height:1.1}}
.card{{position:absolute;top:516px;height:372px;background:#f0fbea;border:5px solid #fff;border-radius:40px;box-shadow:0 4px 18px rgba(30,90,40,.13)}}
.pill{{position:absolute;left:22px;right:22px;top:20px;height:82px;line-height:80px;background:{band};color:#fff;border-radius:41px;text-align:center;font-size:50px}}
.num{{position:absolute;right:14px;left:40px;top:124px;font-size:112px;line-height:1;color:{green};letter-spacing:-2px;text-align:right}}
.unit{{position:absolute;right:22px;top:258px;font-size:58px;line-height:1;color:{green}}}
.body{{position:absolute;left:14px;right:14px;top:124px;text-align:center;color:{dark};font-size:52px;line-height:1.25}}
.coin{{position:absolute}}
.plus{{position:absolute;left:346px;top:644px;width:46px;font-size:72px;line-height:1;text-align:center;color:{green}}}
.band{{position:absolute;left:0;right:0;bottom:0;height:160px;background:{band}}}
.btext{{position:absolute;left:65px;width:841px;bottom:36px;color:#fff;font-size:76px;line-height:88px}}
.mascot{{position:absolute}}
.spark{{position:absolute;background:{band};height:10px;border-radius:5px}}
.topbadge{{position:absolute;top:84px;height:116px;line-height:114px;padding:0 50px;background:{green};border-radius:58px;color:#fff;font-size:68px}}
.hl{{background:linear-gradient(transparent 52%,#fff0a0 52%,#fff0a0 94%,transparent 94%)}}"""
    return f"<style>{css}{extra_css}</style><div class='t'>{body}</div>"


def _pig_tag(pig: Path, place: str = None) -> str:
    """돼지를 외곽 박스로 잘라 넣는다. 전신 파일은 1600 캔버스라 여백까지 크기로 잡힌다.
    상반신은 잘린 면을 띠 위에 올리고, 전신은 발을 띠 뒤로 넣어 같은 자리에 맞춘다."""
    import base64
    import io
    from PIL import Image
    place = place or ("right:-4px;bottom:160px;width:392px" if pig.name.startswith("pig_bust_") else "right:16px;bottom:100px;height:470px")
    im = Image.open(pig).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox())
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return f"<img class='mascot' src='data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}' style='{place}'>"


def _text_tags(main: str, sub: str, badge: str) -> tuple:
    import html as html_lib
    e = html_lib.escape
    hero = "<div class='hero'>" + "".join(f"<div class='main fit'>{e(x.strip())}</div>" for x in main.split("/")) + "</div>"
    return hero + (f"<div class='sub fit'>{e(sub)}</div>" if sub else ""), "<div class='band'></div>" + (f"<div class='btext fit'>{e(badge)}</div>" if badge else "")


def cards_thumb_html(main: str, sub: str, badge: str, cards: list, pig: Path = None, coins: bool = False) -> str:
    """compare: 메인, 비교 카드 2개, 돼지. 2026-11-01 사용자가 확정한 틀이다. 더하기는 합산할 때만, 동전·강조선은 `- 썸네일 소품: 동전`일 때만."""
    import base64
    import html as html_lib
    from thumb_gate import PROPS, can_add, card_amount
    e = html_lib.escape
    spark = lambda pos, deg: f"<div class='spark' style='{pos};width:38px;transform:rotate({deg}deg)'></div>"
    is_money = all(card_amount(c) for c in cards[1:4:2])
    coins = coins and is_money
    coin_src = "data:image/png;base64," + base64.b64encode((PROPS / "coins.png").read_bytes()).decode() if coins else ""
    tags = []
    for left, width, title, body, coin in ((36, 310, cards[0], cards[1], "left:26px;top:748px;width:150px"), (392, 296, cards[2], cards[3], "left:386px;top:782px;width:112px")):
        if is_money:
            num, unit = card_amount(body)
            inner = f"<div class='num fit'>{e(num)}</div><div class='unit'>{e(unit)}</div>"
        else:
            inner = "<div class='body'>" + "".join(f"<div class='fit'>{e(x.strip())}</div>" for x in body.split("/") if x.strip()) + "</div>"
        tags.append(f"<div class='card' style='left:{left}px;width:{width}px'><div class='pill fit'>{e(title)}</div>{inner}</div>")
        if coins:
            tags.append(f"<img class='coin' src='{coin_src}' style='{coin}'>")
    if coins:
        tags += [spark("left:30px;top:706px", 28), spark("left:56px;top:676px", 62)]
    if can_add(cards):
        tags.append("<div class='plus'>+</div>")
    pig_tag = (_pig_tag(pig) + (spark("right:44px;top:514px", -55) + spark("right:12px;top:552px", -25) if coins else "")) if pig else ""
    top, bottom = _text_tags(main, sub, badge)
    return _thumb_page(f"{top}{''.join(tags)}{pig_tag}{bottom}")


BRUSH_SVG = """<svg class='brush' viewBox='0 0 1120 300' preserveAspectRatio='none'>
<defs><filter id='rough' x='-5%' y='-20%' width='110%' height='140%'>
<feTurbulence type='fractalNoise' baseFrequency='0.035 0.18' numOctaves='3' seed='7'/>
<feDisplacementMap in='SourceGraphic' scale='34'/></filter></defs>
<g filter='url(#rough)'>
<path d='M30 70 C220 40 520 52 820 38 C930 34 1040 40 1100 52 L1094 238 C900 256 600 250 330 262 C200 268 90 262 22 250 L48 200 L8 168 L40 128 Z' fill='#fbeb9a'/>
<path d='M90 110 L1060 92' stroke='#fff6c8' stroke-width='10' opacity='.7'/>
<path d='M60 196 L1030 182' stroke='#f6e07a' stroke-width='12' opacity='.6'/>
</g></svg>"""     # 2026-11-04 사용자 시안의 마른 붓 띠. 시드를 고정해 매번 같은 모양이다


def _accent_marks(cx: int, cy: int, angles: tuple, r: int = 22, length: int = 42) -> str:
    """돼지 머리 쪽으로 모이는 노랑 강조 표기(시안의 `\\ |` 모양). (cx, cy)는 머리 가장자리, 각도는 그 점에서 바깥으로."""
    import math
    out = []
    for a in angles:
        x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        out.append(f"<div class='mark' style='left:{x:.0f}px;top:{y:.0f}px;width:{length}px;transform:rotate({a}deg)'></div>")
    return "".join(out)


def number_thumb_html(main: str, sub: str, badge: str, pig: Path = None) -> str:
    """number: 진초록 배지 → 기준 대상 → 화면을 채우는 큰 숫자(뒤에 연노랑 띠) → 자기확인 질문. 돼지는 오른쪽 위. 카드·초록 띠 없음.
    2026-11-04 사용자 시안을 따른다. 왼쪽 정렬로 화면을 채우고, 오른쪽 아래 안전영역은 비운다."""
    import html as html_lib
    from thumb_gate import number_parts
    e = html_lib.escape
    before, num, after = number_parts(main)
    css = """.crit{position:absolute;left:44px;width:680px;top:196px;color:#116530;font-size:176px;line-height:1.08;letter-spacing:-4px}
.brush{position:absolute;left:-10px;width:1100px;top:480px;height:310px;transform:rotate(-1.5deg)}
.mark{position:absolute;height:13px;margin-top:-6px;border-radius:7px;background:#ffcf33;transform-origin:0 50%}
.big{position:absolute;left:34px;width:1012px;top:420px;color:#116530;font-size:430px;line-height:1;letter-spacing:-16px}
.big .after{font-size:130px;letter-spacing:0}
.q{position:absolute;left:44px;width:860px;top:868px;color:#1d2b21;font-size:122px;line-height:1.08;letter-spacing:-2px}"""
    body = BRUSH_SVG + \
           (f"<div class='topbadge fit' style='left:44px;top:44px'>{e(badge)}</div>" if badge else "") + \
           (f"<div class='crit main fit'>{e(before)}</div>" if before else "") + \
           f"<div class='big main fit'>{e(num)}" + (f"<span class='after'> {e(after)}</span>" if after else "") + "</div>" + \
           (f"<div class='q sub fit'>{e(sub)}</div>" if sub else "") + \
           (_pig_tag(pig, "right:24px;top:20px;height:340px") + _accent_marks(832, 92, (200, 232)) if pig else "")
    return _thumb_page(body, css)


def question_thumb_html(main: str, sub: str, badge: str, highlight: str = "", pig: Path = None) -> str:
    """headline v2: 진초록 배지, 왼쪽에 상황·질문(최대 3줄, 강조 구절만 노랑 상자), 오른쪽 가장자리로 넘어가는 세이지 원 위의 돼지.
    카드·큰 숫자·초록 띠 없음. 2026-11-04 사용자 시안을 따른다. 돼지는 오른쪽으로만 넘기고 아래 안전영역은 비운다."""
    import html as html_lib
    e = html_lib.escape
    css = """.qmain{position:absolute;left:44px;width:690px;color:#116530;font-size:144px;line-height:1.22;letter-spacing:-3px}
.qmain .hl{background:#ffe45c;border-radius:22px;padding:0 14px;margin-left:-14px}
.qsub{position:absolute;left:44px;width:640px;top:842px;color:#1d2b21;font-size:78px;line-height:1.1}
.sage{position:absolute;left:0;top:0;width:1080px;height:1080px}
.mark{position:absolute;height:13px;margin-top:-6px;border-radius:7px;background:#ffcf33;transform-origin:0 50%}"""
    lines = []
    for x in [x.strip() for x in main.split("/")]:
        i = x.find(highlight) if highlight else -1
        lines.append(e(x) if i < 0 else e(x[:i]) + f"<span class='hl'>{e(highlight)}</span>" + e(x[i + len(highlight):]))
    top = 196 + (3 - len(lines)) * 82
    body = "<svg class='sage' viewBox='0 0 1080 1080'><ellipse cx='975' cy='655' rx='330' ry='480' transform='rotate(16 975 655)' fill='#dde9d5'/></svg>" + \
           (f"<div class='topbadge fit' style='left:44px;top:44px'>{e(badge)}</div>" if badge else "") + \
           f"<div class='qmain' style='top:{top}px'>" + "".join(f"<div class='main fit'>{x}</div>" for x in lines) + "</div>" + \
           (f"<div class='qsub sub fit'>{e(sub)}</div>" if sub else "") + \
           (_pig_tag(pig, "right:-40px;bottom:190px;height:560px") + _accent_marks(772, 412, (192, 226, 256), 34, 50) if pig else "")
    return _thumb_page(body, css)


EDITORIAL_PALETTES = {     # 시즌 편집형 썸네일 색(2026-11-09). 한 장에 주조색 하나 + 강조색 하나. 초록·크림 고정은 시즌 글에서 풀었다
    # light: 사진 밝기, fade: 그라데이션이 진하게 유지되는 끝(%)·완전히 사라지는 지점(%). 피사체가 글자 옆에 붙으면 fade를 좁힌다
    "winter": {"bg": "#0b1a33", "accent": "#ffc93c", "light": 1.35, "fade": (54, 72)},    # 난방·겨울: 딥 네이비 + 흰색 + 따뜻한 노랑
    "shopping": {"bg": "#18181b", "accent": "#ff6b57", "light": 1.45, "fade": (55, 76)},  # 소비·직구: 차콜 + 흰색 + 코랄. 검은 쇼핑백이 묻혀 밝게 올린다
}


def editorial_thumb_html(photo: Path, main: str, sub: str, label: str, palette: str = "winter", side: str = "left",
                         chip: str = "", ai: bool = False) -> str:
    """시즌 편집형: AI(또는 실사) 배경 위에 글자를 바로 얹는다. 카드로 덮지 않고, 글자 쪽만 국소 그라데이션.
    메인 2줄 중 둘째 줄만 강조색. 위계는 메인 질문 → 피사체 → 보조 → 작은 브랜드 표기."""
    import base64
    import html as html_lib
    e = html_lib.escape
    pal = EDITORIAL_PALETTES[palette]
    if photo:
        mime = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}[photo.suffix.lower()]
        bg = f"<img class='photo' src='data:image/{mime};base64,{base64.b64encode(photo.read_bytes()).decode()}'>"
    else:
        bg = "<div class='photo ph'></div>"
    to = {"left": "to right", "right": "to left", "top": "to bottom"}[side]
    box = {"left": "left:65px;top:120px;width:660px", "right": "right:65px;top:120px;width:660px;text-align:right",
           "top": "left:65px;top:80px;width:950px"}[side]
    css = f""".photo{{position:absolute;inset:0;width:1080px;height:1080px;object-fit:cover;filter:brightness({pal['light']})}}
.ph{{background:{pal['bg']}}}
.grad{{position:absolute;inset:0;background:linear-gradient({to},{pal['bg']}f2 0%,{pal['bg']}eb {pal['fade'][0]}%,{pal['bg']}00 {pal['fade'][1]}%)}}
.txt{{position:absolute;{box};color:#fff;text-shadow:0 2px 14px rgba(0,0,0,.45)}}
.lab{{display:block;font-size:76px;line-height:1.1;margin-bottom:24px}}
.lab i{{display:inline-block;width:120px;height:8px;margin:0 0 18px 22px;vertical-align:middle;background:{pal['accent']}}}
.txt .main{{display:block;font-size:156px;line-height:1.08;letter-spacing:-5px}}
.txt .main.acc{{color:{pal['accent']}}}
.chip{{display:inline-block;margin-top:34px;padding:6px 22px;border:3px solid #fff;font-size:44px;line-height:1.2}}
.txt .sub{{position:static;display:block;width:auto;text-align:inherit;margin-top:22px;color:#fff;font-size:58px;line-height:1.15}}
.brand{{position:absolute;left:65px;bottom:68px;color:#ffffffcc;font-size:30px;text-shadow:0 1px 6px rgba(0,0,0,.6)}}"""
    lines = [x.strip() for x in main.split("/")]
    mains = "".join(f"<span class='main fit{' acc' if i == len(lines) - 1 and len(lines) > 1 else ''}'>{e(x)}</span>" for i, x in enumerate(lines))
    body = ("<div class='grad'></div><div class='txt'>"
            + (f"<span class='lab fit'>{e(label)}<i></i></span>" if label else "") + mains
            + (f"<span class='chip'>{e(chip)}</span>" if chip else "")
            + (f"<span class='sub fit'>{e(sub)}</span>" if sub else "") + "</div>"
            + "<span class='brand'>돈살림표" + (" · AI 활용 이미지" if ai else "") + "</span>")
    return _thumb_page(bg + body, css)


def text_contrast(page, html: str) -> list:
    """글자 뒤 배경 대비 → [(class, 색, 대비)]. 글자를 숨긴 화면에서 각 글자 상자의 가장 밝은 10% 픽셀과 비교한다
    (흰 글자는 뒤가 가장 밝은 곳에서 가장 안 읽힌다). 평균으로 보면 밝은 부분이 가려진다."""
    import io as _io
    from PIL import Image
    from thumb_gate import contrast
    page.set_content(html)
    page.evaluate("() => document.fonts.ready")
    boxes = page.evaluate("""() => [...document.querySelectorAll('.txt .main, .txt .sub, .txt .lab')].map(el => {
        const g = document.createRange(); g.selectNodeContents(el); const r = g.getBoundingClientRect(); return {cls: el.className, color: getComputedStyle(el).color,
        x: r.left, y: r.top, w: r.width, h: r.height}; })""")
    page.add_style_tag(content=".txt, .brand{visibility:hidden}")
    shot = Image.open(_io.BytesIO(page.query_selector(".t").screenshot())).convert("RGB")
    out = []
    for b in boxes:
        rgb = tuple(int(v) for v in b["color"].replace("rgba(", "").replace("rgb(", "").rstrip(")").split(",")[:3])
        crop = shot.crop((int(b["x"]), int(b["y"]), int(b["x"] + b["w"]), int(b["y"] + b["h"])))
        px = sorted(crop.getdata(), key=lambda p: 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2])
        light = sum(rgb) > 382
        sample = px[-max(1, len(px) // 10):] if light else px[:max(1, len(px) // 10)]
        avg = tuple(sum(p[i] for p in sample) // len(sample) for i in range(3))
        out.append((b["cls"].split()[0], "#%02x%02x%02x" % rgb, round(contrast("#%02x%02x%02x" % rgb, "#%02x%02x%02x" % avg), 1)))
    return out


def photo_thumb_html(layout: str, photo: Path, main: str, sub: str, badge: str, cards: list = (), focus: str = "center",
                     card_alpha: float = 0.78, blur: int = 8, ai: bool = False) -> str:     # 2026-11-09 사용자 선택: 카드 78% + 흐림 8px(사진이 비치게)
    """시즌 글 대표사진: 실사 사진 + 코드로 그린 크림 카드. 돼지·AI 인물·가짜 화면은 쓰지 않는다(2026-11-09 노션 계획).
    photo가 없으면 회색 자리 표시로 그려 틀 승인용 시안만 만든다. 오른쪽 아래 160×90 보호 영역은 카드가 피한다."""
    import base64
    import html as html_lib
    from thumb_gate import card_amount
    e = html_lib.escape
    if photo:
        mime = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}[photo.suffix.lower()]
        bg = (f"<img class='photo' src='data:image/{mime};base64,{base64.b64encode(photo.read_bytes()).decode()}' "
              f"style='object-position:{e(focus)}'>")
    else:
        bg = "<div class='photo ph'><span>사진 자리</span></div>"
    css = f".t{{--card:rgba(254,252,245,{card_alpha});--blur:{blur}px}}" + """.photo{position:absolute;inset:0;width:1080px;height:1080px;object-fit:cover}
.ph{background:repeating-linear-gradient(45deg,#cfd3cf 0 40px,#c4c9c4 40px 80px);display:flex;align-items:flex-start;justify-content:flex-end}
.ph span{margin:90px 90px 0 0;font-size:44px;color:#7a807a}
.shade{position:absolute;left:0;right:0;bottom:0;height:560px;background:linear-gradient(transparent,rgba(20,30,22,.35))}
.qcard{position:absolute;left:65px;width:770px;bottom:80px;background:var(--card);backdrop-filter:blur(var(--blur));border-radius:36px;padding:40px 48px 44px;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.qcard .topbadge{position:static;display:inline-block;height:76px;line-height:74px;padding:0 34px;font-size:46px;margin-bottom:22px}
.qcard .main{display:block;color:#116530;font-size:104px;line-height:1.14;letter-spacing:-2px}
.qcard .sub,.qband .sub{position:static;display:block;width:auto;text-align:left;margin-top:14px;color:#1d2b21;font-size:58px;line-height:1.1}
.cmphead{position:absolute;left:65px;width:950px;top:65px}
.cmphead .topbadge{position:static;display:inline-block;height:76px;line-height:74px;padding:0 34px;font-size:46px;margin-bottom:18px}
.cmphead .qband{background:var(--card);backdrop-filter:blur(var(--blur));border-radius:30px;padding:22px 36px;box-shadow:0 8px 24px rgba(0,0,0,.22)}
.cmphead .main{display:block;color:#116530;font-size:92px;line-height:1.12;letter-spacing:-2px}
.ailabel{position:absolute;right:65px;top:65px;height:52px;line-height:52px;padding:0 22px;border-radius:26px;background:rgba(29,43,33,.72);color:#fff;font-size:30px}
.pcard{position:absolute;bottom:110px;height:330px;background:var(--card);backdrop-filter:blur(var(--blur));border-radius:32px;box-shadow:0 10px 30px rgba(0,0,0,.25);text-align:center}
.pcard .pill{position:absolute;left:22px;right:22px;top:20px;height:78px;line-height:76px;background:#116530;color:#fff;border-radius:39px;font-size:46px}
.pcard .num{position:absolute;left:20px;right:20px;top:120px;color:#116530;font-size:118px;line-height:1;letter-spacing:-2px}
.pcard .body{position:absolute;left:20px;right:20px;top:124px;color:#1d2b21;font-size:54px;line-height:1.22}
"""
    if layout == "photo_question":
        lines = "".join(f"<span class='main fit'>{e(x.strip())}</span>" for x in main.split("/"))
        body = (f"<div class='qcard'>" + (f"<span class='topbadge fit'>{e(badge)}</span>" if badge else "") + lines
                + (f"<span class='sub fit'>{e(sub)}</span>" if sub else "") + "</div>")
    else:
        head = (f"<div class='cmphead'>" + (f"<span class='topbadge fit'>{e(badge)}</span>" if badge else "")
                + "<div class='qband'>" + "".join(f"<span class='main fit'>{e(x.strip())}</span>" for x in main.split("/"))
                + (f"<span class='sub fit'>{e(sub)}</span>" if sub else "") + "</div></div>")
        tags = []
        for left, title, val in ((65, cards[0], cards[1]), (545, cards[2], cards[3])):
            amt = card_amount(val)
            inner = (f"<div class='num fit'>{e(val)}</div>" if amt else
                     "<div class='body'>" + "".join(f"<div class='fit'>{e(x.strip())}</div>" for x in val.split("/") if x.strip()) + "</div>")
            tags.append(f"<div class='pcard' style='left:{left}px;width:410px'><div class='pill fit'>{e(title)}</div>{inner}</div>")
        body = head + "".join(tags)
    label = "<span class='ailabel'>AI 활용 이미지</span>" if ai else ""      # AI 배경은 숨기지 않는다(2026-11-09). 오른쪽 아래 보호 영역을 피해 오른쪽 위
    return _thumb_page(bg + "<div class='shade'></div>" + body + label, css)


def shoot_thumb(page, html: str, out: Path, margin: bool = False) -> tuple:
    """렌더 → (QC 실패 목록, 돼지 비율, 축소본 목록). 글자가 넘치면 정해진 하한까지만 줄이고 실패 사유를 낸다. 재시도하지 않는다."""
    from thumb_gate import OUT_SIZE, THUMB as T, mobile_qc, save_previews
    page.set_viewport_size({"width": OUT_SIZE, "height": OUT_SIZE})
    page.set_content(html)
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(300)
    m = page.evaluate("""() => {
        document.querySelectorAll('.fit').forEach(el => { let s = parseFloat(getComputedStyle(el).fontSize);
            while (el.scrollWidth > el.clientWidth && s > 20) { s -= 2; el.style.fontSize = s + 'px'; } });
        const px = q => { const els = [...document.querySelectorAll(q)]; return els.length ? Math.min(...els.map(el => parseFloat(el.style.fontSize || getComputedStyle(el).fontSize))) : 0; };
        const rect = el => { const r = document.createRange(); r.selectNodeContents(el); const b = r.getBoundingClientRect();
                             return {left: b.left, right: b.right, top: b.top, bottom: b.bottom}; };
        const msEl = document.querySelector('.mascot'); const ms = msEl ? msEl.getBoundingClientRect() : {left: 0, right: 0, top: 0, bottom: 0};
        const bandEl = document.querySelector('.band'); const band = bandEl ? bandEl.getBoundingClientRect().top : 1080;
        const texts = [...document.querySelectorAll('.fit')].map(rect);
        const pig = {left: ms.left, right: Math.min(ms.right, 1080), top: ms.top, bottom: Math.min(ms.bottom, band)};
        const hit = texts.some(t => t.right > pig.left && t.left < pig.right && t.bottom > pig.top && t.top < pig.bottom);
        const edge = texts.filter(t => t.right > t.left && (t.left < 64.8 || t.top < 64.8 || t.right > 1015.2 || t.bottom > 1015.2)).length;
        return {main: px('.main'), sub: px('.sub'), badge: px('.btext'), title: px('.pill'), num: px('.num'), body: px('.body .fit'), focus: px('.focus'), top: px('.topbadge'), big: px('.big'), texts, pig, hit, edge};
    }""")
    k = T / OUT_SIZE
    scale = lambda r: {a: v * k for a, v in r.items()}
    ratio = (m["pig"]["right"] - m["pig"]["left"]) * (m["pig"]["bottom"] - m["pig"]["top"]) / OUT_SIZE ** 2
    qc = mobile_qc(m["main"] * k, m["sub"] * k, ratio, scale(m["pig"]), [scale(r) for r in m["texts"]], "#116530")
    fail = list(qc["fail"])
    if qc["drop_sub"] or (m["badge"] and m["badge"] < 56):
        fail.append(f"BLOCKED_MOBILE_READABILITY — 보조·하단 문구가 작아진다(보조 {m['sub']:.0f}px, 하단 {m['badge']:.0f}px). 글자를 줄이지 말고 문구를 줄이거나 생략한다")
    small_card = [n for n, v, lo in (("이름표", m["title"], 40), ("카드 숫자", m["num"], 70), ("카드 문장", m["body"], 40), ("핵심 숫자", m["focus"], 70), ("주제 배지", m["top"], 40), ("큰 숫자", m["big"], 200)) if v and v < lo]
    if small_card:
        fail.append(f"BLOCKED_MOBILE_READABILITY — {'·'.join(small_card)}가 작아진다. 내용을 줄이거나 headline으로 바꾼다")
    if m["hit"]:
        fail.append("BLOCKED_MOBILE_READABILITY — 글자가 돼지와 겹친다")
    if margin and m["edge"]:      # 사진 틀만 본다. 돼지 판들은 이 규칙 전에 승인돼 왼쪽 44px에 글자가 있다
        fail.append(f"BLOCKED_MOBILE_READABILITY — 글자 {m['edge']}곳이 사방 6% 안전 여백을 넘는다")
    page.query_selector(".t").screenshot(path=str(out))
    return fail, ratio, save_previews(out)


def thumb_html(md: str, layout: str, full: Path, bust: Path) -> str:
    """판 이름 → HTML. compare는 상반신, number·headline_v2는 전신 돼지를 쓴다."""
    from thumb_gate import PROP_FILES, copy_of, thumb_cards, trim_copy
    main, sub, badge = trim_copy(*copy_of(md))
    if layout == "compare":
        coins = PROP_FILES.get(memo_value(md, "썸네일 소품") or "") == "coins"
        return cards_thumb_html(main, sub, badge, thumb_cards(md), bust, coins)
    if layout == "number":
        return number_thumb_html(main, sub, badge, full)
    return question_thumb_html(main, sub, badge, (memo_value(md, "썸네일 강조 구절") or "").strip(), full)


def seasonal_thumb_cmd(num: str, md: str) -> int:
    """시즌 글 대표사진. 돼지 판으로 대체하지 않고, 사진·라이선스가 없으면 시안만 만든다. manifest는 core와 따로 표시한다."""
    from thumb_gate import (APPROVED_LAYOUTS, LAYOUT, copy_of, manual_reasons, parts_text, photo_status, review_copy, select_template,
                            thumb_cards, trim_copy, write_manifest, PHOTO_LEDGER)
    import csv
    blocks, warns = review_copy(md, parts_text(md))
    requested, template, reason = select_template(md)
    pblocks, photo = photo_status(md, parts_text(md))
    layout = LAYOUT[template]
    approved = layout in APPROVED_LAYOUTS
    final = approved and not pblocks
    out = OUT / f"{num}_썸네일.png" if final else Path(__file__).parent / "_workspace" / "naver" / f"{num}_{layout}_미리보기.png"
    fail, previews = [], []
    lic = {}
    if photo and PHOTO_LEDGER.exists():
        lic = next((r for r in csv.DictReader(open(PHOTO_LEDGER, encoding="utf-8-sig", newline="")) if r.get("file") == photo.name), {})
    if not blocks:
        main, sub, badge = trim_copy(*copy_of(md))
        ai = lic.get("provider") == "AI"
        if layout == "photo_editorial":
            html = editorial_thumb_html(photo if not pblocks else None, main, sub, badge, memo_value(md, "썸네일 색") or "winter",
                                        memo_value(md, "썸네일 배치") or "left", memo_value(md, "썸네일 칩") or "", ai)
        else:
            html = photo_thumb_html(layout, photo if not pblocks else None, main, sub, badge, thumb_cards(md),
                                    memo_value(md, "썸네일 사진 초점") or "center", ai=ai)
        with sync_playwright() as pw:
            b = pw.chromium.launch(headless=True)
            page = b.new_page(device_scale_factor=1)
            fail, _, previews = shoot_thumb(page, html, out, margin=True)
            if layout == "photo_editorial":
                contrasts = text_contrast(page, html)
                fail += [f"BLOCKED_MOBILE_READABILITY — 메인 글자 대비 {c}:1 (4.5 이상). 배경 여백을 더 어둡게 만든다"
                         for k, _, c in contrasts if k == "main" and c < 4.5]
                warns += [f"{k} 글자 대비 {c}:1 (4.5 미만)" for k, _, c in contrasts if k != "main" and c < 4.5]
            b.close()
    blocks += pblocks + fail
    manual = manual_reasons(md, template) + (["자동 검사 차단을 해결해야 한다"] if blocks else [])
    state = "BLOCKED" if blocks else ("OK" if approved else "PENDING_LAYOUT_APPROVAL")
    manifest = write_manifest(num, md, state, None, 0.0, not blocks, out, previews[0] if previews else out, "", "", "code", template, {
        "content_track": "seasonal", "requested_template": requested, "actual_template": template, "template_fallback_reason": reason,
        "layout": layout, "layout_approved": approved, "operating_layout": layout if final else "",
        "photo_file": photo.name if photo else "", "photo_license": lic, "background_source": str(photo) if photo else "",
        "palette": memo_value(md, "썸네일 색") or "", "placement": memo_value(md, "썸네일 배치") or "", "font": thumb_font().name,
        "blocks": blocks, "warnings": warns, "manual_review_required": bool(manual), "manual_review_reasons": manual,
        "previews": [str(p) for p in previews],
        "fact_note": "사진 이용 권한의 진위는 출처 페이지를 사람이 확인한다. 코드는 원장 기록과 파일 해시만 본다"})
    print(f"  시즌 글 · 틀: {template}" + ("" if approved else " (승인 전 — 시안만)") + (f" ({reason})" if reason else ""))
    for w in warns:
        print("  경고:", w)
    for x in blocks:
        print("  ⚠ 차단:", x)
    for x in manual:
        print("  사람 확인:", x)
    print(out)
    print(manifest)
    return 0 if state == "OK" else 1


def info_thumb_cmd(num: str, md: str, kind: str) -> int:
    """30편~ 대표사진. 카피 → 틀 선택 → 돼지 → 렌더·QC → manifest.
    고른 틀의 판이 승인 전이면 그 판은 미리보기(_workspace)로만 만들고, 운영 대표사진은 승인된 headline_v2로 만든다."""
    from thumb_gate import (APPROVED_LAYOUTS, LAYOUT, SAMPLE_EVERY, asset_info, card_mascot, choose_pose, manual_reasons, mascot_status,
                            operating_layout, parts_text, recent_poses, recent_templates, review_copy, select_template, track_of, write_manifest)
    if track_of(md) == "seasonal":
        return seasonal_thumb_cmd(num, md)
    blocks, warns = review_copy(md, parts_text(md))
    recent = recent_templates(num)
    requested, template, reason = select_template(md, recent)
    if reason and not reason.startswith("자동"):
        warns.append(f"{requested or '유형 없음'} → {template}: {reason}")
    pose, status, full, why = choose_pose(md, recent_poses(num))
    bust = full
    if status == "OK":
        status, bust = card_mascot(pose, full)
    if status != "OK":
        blocks.append(f"{status} — pig_{pose}.png")
    if coins_missing(md):
        blocks.append(f"{mascot_status('prop_coins')[0]} — 소품 coins.png")
    layout, operating = LAYOUT[template], operating_layout(template)
    out = OUT / f"{num}_썸네일.png"
    preview_out = Path(__file__).parent / "_workspace" / "naver" / f"{num}_{layout}_미리보기.png" if layout != operating else None
    fail, ratio, previews, preview_fail = [], 0.0, [], []
    if not blocks:
        with sync_playwright() as pw:
            b = pw.chromium.launch(headless=True)
            page = b.new_page(device_scale_factor=1)
            fail, ratio, previews = shoot_thumb(page, thumb_html(md, operating, full, bust), out)
            if preview_out:
                preview_fail, _, more = shoot_thumb(page, thumb_html(md, layout, full, bust), preview_out)
                previews += more
            b.close()
    blocks += fail
    manual = manual_reasons(md, template) + (["자동 검사 차단을 해결해야 한다"] if blocks else [])
    mascot = bust if operating == "compare" else full
    info = asset_info(mascot.stem.replace("pig_", "", 1)) if mascot else {}
    state = "BLOCKED" if blocks else "OK"
    manifest = write_manifest(num, md, state, mascot, ratio, not blocks, out, previews[0] if previews else out, pose, why, "code", template, {
        "requested_template": requested, "actual_template": template, "template_fallback_reason": reason,
        "layout": layout, "layout_approved": layout in APPROVED_LAYOUTS, "operating_layout": operating, "recent_templates": recent,
        "highlight_phrase": (memo_value(md, "썸네일 강조 구절") or "").strip(),
        "preview_layout_output": str(preview_out) if preview_out else "", "preview_layout_qc": preview_fail,
        "asset_version": info.get("version", ""), "asset_hash": info.get("hash", ""), "asset_status": info.get("status", ""),
        "blocks": blocks, "warnings": warns, "manual_review_required": bool(manual), "manual_review_reasons": manual,
        "sample_check_due": int(num) % SAMPLE_EVERY == 0, "previews": [str(p) for p in previews],
        "fact_note": "자동 검사 통과는 사실 정확성 보장이 아니다. 의미 일치는 근거 문장과 사람이 본다"})
    print(f"  틀: {template} / 판: {operating}" + (f" (미리보기 {layout})" if preview_out else "") + (f" ({reason})" if reason else "") + f" / 돼지: {pose} ({why})")
    for w in warns:
        print("  경고:", w)
    for x in blocks:
        print("  ⚠ 차단:", x)
    for x in preview_fail:
        print("  미리보기 QC:", x)
    for x in manual:
        print("  사람 확인:", x)
    print(out)
    if preview_out:
        print(preview_out)
    print(manifest)
    return 0 if state == "OK" else 1


def coins_missing(md: str) -> bool:
    """동전 소품을 쓰는 글인데 소품 자산이 승인 상태가 아니다."""
    from thumb_gate import PROP_FILES, mascot_status
    return PROP_FILES.get(memo_value(md, "썸네일 소품") or "") == "coins" and mascot_status("prop_coins")[0] != "OK"


def set_memo(md: str, key: str, value: str) -> str:
    """작성 메모의 `- key:` 줄을 바꾸거나 추가한다(시안용, 파일은 바꾸지 않는다)."""
    line = f"- {key}: {value}"
    if not value:      # 빈 값은 그 메모 줄을 지운다(시안에서 돼지 메모를 빼는 데 쓴다)
        return re.sub(rf"^- {re.escape(key)}:.*\r?\n", "", md, flags=re.M)
    if re.search(rf"^- {re.escape(key)}:.*$", md, re.M):
        return re.sub(rf"^- {re.escape(key)}:.*$", lambda _: line, md, count=1, flags=re.M)
    return re.sub(r"^## 작성 메모[^\n]*\n", lambda m: m.group(0) + line + "\n", md, count=1, flags=re.M)     # 원고가 CRLF여도 들어가게 줄 끝까지 잡는다


THUMB_SAMPLES = [     # (판, 원고 번호, 메모 덮어쓰기) — 2026-11-04 사용자가 준 시안 문구
    ("compare", "32", {}),
    ("number", "27", {"돼지 자세": "calculator", "카테고리 색": "tax", "썸네일 후보": "총급여의 25% | 카드공제 문턱 | 25% 넘겼나", "썸네일 선택 이유": "시안", "썸네일 유형": "number", "썸네일 문구": "총급여의 25% | 나는 넘겼을까?", "썸네일 배지": "연말정산 카드공제"}),
    ("headline_v2", "26", {"돼지 자세": "thinking", "카테고리 색": "tax", "썸네일 후보": "따로 사는 부모님 | 공제될까 | 조건", "썸네일 선택 이유": "시안", "썸네일 유형": "headline", "썸네일 문구": "따로 사는 / 부모님도 / 공제될까? | 나이·소득 조건 확인",
                           "썸네일 배지": "연말정산 인적공제", "썸네일 강조 구절": "공제될까?"}),
    ("photo_question", "27", {"콘텐츠 트랙": "seasonal", "카테고리 색": "tax", "썸네일 후보": "외출모드 켜둘까 | 난방비 | 설정", "썸네일 선택 이유": "시안",
                              "썸네일 유형": "photo_question", "썸네일 문구": "외출모드 / 켜둘까? | 난방비 설정 체크", "썸네일 배지": "겨울 난방비",
                              "돼지 자세": "", "돼지 주제": ""}),
    ("photo_compare", "27", {"콘텐츠 트랙": "seasonal", "카테고리 색": "tax", "썸네일 후보": "직구가 더 쌀까 | 총비용 | 배송비", "썸네일 선택 이유": "시안",
                             "썸네일 유형": "photo_compare", "썸네일 문구": "직구가 더 쌀까? | 배송비·관세까지 비교", "썸네일 배지": "블랙프라이데이",
                             "썸네일 카드": "국내 구매 | 표시가 / 그대로 | 해외 직구 | 배송비 / 관세 더함", "돼지 자세": "", "돼지 주제": ""}),
]


def thumb_samples_cmd() -> int:
    """compare·number·headline_v2와 시즌 photo 두 틀 시안을 그리고 160px 축소본을 나란히 붙인다. 원고·운영 파일은 바꾸지 않는다.
    photo 틀은 사진 없이 회색 자리 표시로 그린다(틀 승인용)."""
    from PIL import Image
    from thumb_gate import card_mascot, choose_pose, copy_of, parts_text, review_copy, thumb_cards, trim_copy
    dest = Path(__file__).parent / "_workspace" / "naver" / "thumb_samples"
    dest.mkdir(parents=True, exist_ok=True)
    smalls, bad = [], 0
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        page = b.new_page(device_scale_factor=1)
        for layout, num, memo in THUMB_SAMPLES:
            md = draft_md(num)
            for k, v in memo.items():
                md = set_memo(md, k, v)
            blocks, warns = review_copy(md, parts_text(md))
            if layout.startswith("photo_"):
                html, pose = photo_thumb_html(layout, None, *trim_copy(*copy_of(md)), thumb_cards(md)), "없음"
            else:
                pose, status, full, _ = choose_pose(md)
                bust = card_mascot(pose, full)[1] if status == "OK" else full
                html = thumb_html(md, layout, full, bust)
            fail, ratio, previews = shoot_thumb(page, html, dest / f"{layout}.png", margin=layout.startswith("photo_"))
            bad += bool(blocks or fail)
            print(f"{layout} ({num}편 본문, 돼지 {pose} {ratio:.1%})")
            for x in blocks + fail:
                print("  ⚠", x)
            for w in warns:
                print("  경고:", w)
            smalls.append(Image.open(previews[0]))
        b.close()
    gap = 16
    sheet = Image.new("RGB", (160 * len(smalls) + gap * (len(smalls) + 1), 160 + gap * 2), "#dddddd")
    for i, im in enumerate(smalls):
        sheet.paste(im, (gap + i * (160 + gap), gap))
    sheet.save(dest / "compare_160.png")
    print(dest / "compare_160.png")
    return 1 if bad else 0


def _img_url(photo: Path) -> str:
    import base64
    mime = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}[photo.suffix.lower()]
    return f"data:image/{mime};base64,{base64.b64encode(photo.read_bytes()).decode()}"


def shoot_thumb_scene(page, photo: Path, out: Path):
    """Gemini 그림(글자 포함) → 정사각형 860 + 왼쪽 아래 'AI 활용' 표시. 오른쪽 아래는 Gemini 표시 자리라 피한다."""
    page.set_viewport_size({"width": THUMB, "height": THUMB})
    page.set_content(f"<style>*{{margin:0}} .t{{width:{THUMB}px;height:{THUMB}px;position:relative;background:url('{_img_url(photo)}') center/cover}}"
                     f".ai{{position:absolute;left:18px;bottom:18px;font:700 18px {FONT};color:#333;background:rgba(255,255,255,.82);"
                     f"padding:5px 12px;border-radius:14px}}</style><div class='t'><span class='ai'>AI 활용</span></div>")
    page.wait_for_timeout(300)
    page.query_selector(".t").screenshot(path=str(out))


def shoot_thumb_card(page, photo: Path, line1: str, line2: str, big: str, label: str, out: Path, font: Path = None):
    """사진(20% 어둡게) 위 흰 카드: 윗줄 올리브 글자, 아랫줄 올리브 띠, 오른쪽 아래 '예시' 서류에 코랄 원으로 숫자 강조.
    카드 글자는 가로 크롭 띠(BAND) 안에 둔다. → 글자가 카드 안에 다 들어갔으면 True"""
    import base64
    import html as html_lib
    font = font or thumb_font()
    face = f"@font-face {{ font-family: 'Thumb'; src: url(data:font/ttf;base64,{base64.b64encode(font.read_bytes()).decode()}); }}"
    e = html_lib.escape
    css = f"""{face} *{{margin:0;padding:0;box-sizing:border-box}}
.t{{width:{THUMB}px;height:{THUMB}px;position:relative;overflow:hidden;font-family:'Thumb'}}
.bg{{position:absolute;inset:0;background:url('{_img_url(photo)}') center/cover;filter:brightness(.8) blur(1.5px)}}
.card{{position:absolute;left:8%;right:8%;top:{BAND[0] + 14}px;height:236px;background:#fff;border:6px solid {OLIVE};
      border-radius:24px;box-shadow:0 10px 30px rgba(0,0,0,.28);text-align:center;overflow:hidden}}
.l1{{color:{OLIVE};font-size:76px;line-height:1.1;padding:26px 20px 0;white-space:nowrap}}
.l2{{position:absolute;left:0;right:0;bottom:0;background:{OLIVE};color:#fff;font-size:58px;line-height:1.1;padding:16px 20px 20px;white-space:nowrap}}
.mock{{position:absolute;right:5%;top:{BAND[0] + 236}px;width:46%;background:#fdfcf8;border:2px solid #d9d4c7;border-radius:14px;
      padding:22px 24px;box-shadow:0 12px 26px rgba(0,0,0,.3);transform:rotate(-3deg);font-family:{FONT}}}
.mock .tag{{display:inline-block;font:700 15px {FONT};color:#777;border:1.5px solid #bbb;border-radius:6px;padding:2px 8px}}
.mock .ln{{height:10px;background:#e6e2d8;border-radius:5px;margin:12px 0}}
.mock .row{{display:flex;justify-content:space-between;align-items:center;margin-top:16px;font:700 20px {FONT};color:#444}}
.mock .big{{font:900 34px {FONT};color:#222;border:4px solid {CORAL};border-radius:50%;padding:6px 14px}}"""
    page.set_viewport_size({"width": THUMB, "height": THUMB})
    page.set_content(f"<style>{css}</style><div class='t'><div class='bg'></div><div class='card'>"
                     f"<div class='l1'>{e(line1)}</div><div class='l2'>{e(line2)}</div></div>"
                     f"<div class='mock'><span class='tag'>예시</span><div class='ln'></div><div class='ln' style='width:70%'></div>"
                     f"<div class='row'><span>{e(label)}</span><span class='big'>{e(big)}</span></div></div></div>")
    page.evaluate("() => document.fonts.ready")
    # 카드 폭에 맞춰 글자를 줄인다. 52px 밑으로 내려가야 들어가면 문구가 긴 것이다
    small = page.evaluate("""() => { const bad = [];
        for (const [sel, min] of [['.l1', 52], ['.l2', 40]]) { const el = document.querySelector(sel);
            let fs = parseFloat(getComputedStyle(el).fontSize);
            while (el.scrollWidth > el.clientWidth && fs > min) { fs -= 2; el.style.fontSize = fs + 'px'; }
            if (el.scrollWidth > el.clientWidth) bad.push(sel); }
        // 목업이 카드 글자를 가리면 안 된다(첫 견본에서 아랫줄 절반을 덮었다)
        const m = document.querySelector('.mock').getBoundingClientRect(), r = document.createRange();
        for (const sel of ['.l1', '.l2']) { r.selectNodeContents(document.querySelector(sel));
            for (const q of r.getClientRects()) if (q.bottom > m.top && q.top < m.bottom && q.right > m.left && q.left < m.right)
                { bad.push(sel + ' 겹침'); break; } }
        return bad; }""")
    page.wait_for_timeout(300)
    page.query_selector(".t").screenshot(path=str(out))
    font_ok = page.evaluate("() => document.fonts.check('52px Thumb')")
    problems = (["폰트가 적용되지 않았다"] if not font_ok else []) + \
               [f"{'윗줄' if s.startswith('.l1') else '아랫줄'}이 " + ("서류 목업에 가려진다" if "겹침" in s else "카드 폭을 넘는다 — 문구를 줄인다")
                for s in small]
    for x in problems:
        print(f"  ⚠ 썸네일(card): {x}  [{line1} | {line2}]")
    return not problems


CARDS = {
    "01_근로장려금_가구유형": card_html("""
      <h2>근로장려금 가구 유형별 기준</h2>
      <p class='sub'>2025년 소득 기준 · 국세청 신청자격</p>
      <div class='row'><span class='tag'>단독</span><span class='txt'>연 소득 2,200만 원 미만</span><span class='num'>최대 165만 원</span></div>
      <div class='row'><span class='tag'>홑벌이</span><span class='txt'>연 소득 3,200만 원 미만</span><span class='num'>최대 285만 원</span></div>
      <div class='row'><span class='tag'>맞벌이</span><span class='txt'>연 소득 4,400만 원 미만</span><span class='num'>최대 330만 원</span></div>
      <p class='foot'>배우자 총급여 300만 원을 기준으로 홑벌이와 맞벌이가 갈립니다.</p>
    """),
    "02_근로장려금_재산구간": card_html("""
      <h2>재산이 얼마면 깎이나</h2>
      <p class='sub'>가구원 전체 합계 · 2025년 6월 1일 기준</p>
      <div class='bar'>
        <div class='seg' style='flex:1.5;background:#1b64da;'>1.7억 미만<br><b>전액 지급</b></div>
        <div class='seg' style='flex:1;background:#f59f00;'>1.7억~2.4억<br><b>50%만 지급</b></div>
        <div class='seg' style='flex:1;background:#e03131;'>2.4억 이상<br><b>지급 없음</b></div>
      </div>
      <div class='row'><span class='txt'>전세보증금도 재산에 포함됩니다</span></div>
      <div class='row'><span class='txt'>대출은 빼주지 않습니다</span></div>
      <p class='foot'>보증금 2억 원에 대출 1억 5천만 원이 있어도 재산은 2억 원으로 잡힙니다.</p>
    """),
    "03_실업급여_180일": card_html("""
      <h2>180일은 달력 6개월이 아닙니다</h2>
      <p class='sub'>피보험단위기간 · 보수를 받은 날만 계산</p>
      <div class='row'><span class='tag'>주 6일</span><span class='txt'>일요일만 유급인 주 5일제</span><span class='num'>약 7개월</span></div>
      <div class='row'><span class='tag'>주 7일</span><span class='txt'>토·일 모두 유급</span><span class='num'>약 6개월</span></div>
      <div class='row'><span class='tag'>주 4일</span><span class='txt'>주 3일 근무</span><span class='num'>약 10개월</span></div>
      <p class='foot'>무급휴일과 무급 결근은 빠집니다. 이직일 이전 18개월 안에서 합산합니다.</p>
    """),
    "04_실업급여_상하한": card_html("""
      <h2>2026년 구직급여, 하루 얼마</h2>
      <p class='sub'>상한과 하한의 차이가 2,052원뿐입니다</p>
      <div class='row'><span class='tag'>상한</span><span class='txt'>평균임금의 60%가 이보다 높아도</span><span class='num'>68,100원</span></div>
      <div class='row'><span class='tag'>하한</span><span class='txt'>평균임금의 60%가 이보다 낮아도</span><span class='num'>66,048원</span></div>
      <p class='foot'>월급 200만 원과 300만 원의 하루 금액이 같습니다. 총액은 소정급여일수가 가릅니다.</p>
    """),
    "08_근로장려금_제외대상": card_html("""
      <h2>소득·재산을 통과해도 탈락하는 경우</h2>
      <p class='sub'>근로장려금 신청 제외 대상 · 국세청 신청자격</p>
      <div class='row'><span class='tag'>전문직</span><span class='txt'>본인이나 배우자가 변호사·세무사·의사·약사 등</span></div>
      <div class='row'><span class='tag'>부양가족</span><span class='txt'>다른 사람의 부양가족으로 등록되어 있는 경우</span></div>
      <div class='row'><span class='tag'>고소득</span><span class='txt'>월 평균 근로소득 500만 원 이상인 상용근로자</span></div>
      <p class='foot'>사회초년생은 두 번째가 자주 걸립니다. 부모님 연말정산에 올라가 있으면 본인 소득과 무관하게 제외됩니다.</p>
    """),
    "09_근로장려금_신청경로": card_html("""
      <h2>안내문이 없어도 신청되는 경로</h2>
      <p class='sub'>근로장려금 신청 방법 4가지 · 국세청</p>
      <div class='row'><span class='tag'>모바일</span><span class='txt'>안내문 문자의 링크로 접속</span><span class='num' style='color:#e03131;'>안내문 필요</span></div>
      <div class='row'><span class='tag'>ARS</span><span class='txt'>1544-9944, 인증번호 8자리 입력</span><span class='num' style='color:#e03131;'>안내문 필요</span></div>
      <div class='row'><span class='tag'>홈택스</span><span class='txt'>손택스 포함, 본인인증만 하면 됨</span><span class='num' style='color:#1b64da;'>불필요</span></div>
      <div class='row'><span class='tag'>세무서</span><span class='txt'>신분증 지참 방문</span><span class='num' style='color:#1b64da;'>불필요</span></div>
      <p class='foot'>ARS에서 막히는 이유는 입력할 인증번호가 없기 때문입니다. 홈택스로 가면 됩니다.</p>
    """),
    "10_근로장려금_미입금": card_html("""
      <h2>신청했는데 입금이 없다면</h2>
      <p class='sub'>지급일이 지난 뒤 확인하는 순서</p>
      <div class='row'><span class='tag'>계좌</span><span class='txt'>본인 명의 계좌가 정확히 등록됐는지</span></div>
      <div class='row'><span class='tag'>체납</span><span class='txt'>국세 체납이 있으면 환급액의 30% 한도로 먼저 충당</span></div>
      <div class='row'><span class='tag'>요건</span><span class='txt'>요건 미달로 제외됐는지, 사유가 화면에 표시됨</span></div>
      <p class='foot'>셋 다 홈택스 조회 화면에서 확인됩니다. 애매하면 장려금 상담센터 1566-3636.</p>
    """),
    "11_실업급여_신청3단계": card_html("""
      <h2>실업급여 신청은 세 단계뿐</h2>
      <p class='sub'>앞의 둘을 끝내야 센터에서 접수된다</p>
      <div class='row'><span class='tag'>1단계</span><span class='txt'>워크넷 구직등록 — 구직신청 버튼까지 눌러야 인정</span><span class='num'>집에서</span></div>
      <div class='row'><span class='tag'>2단계</span><span class='txt'>수급자격 온라인 교육 — 1시간 안팎</span><span class='num'>집에서</span></div>
      <div class='row'><span class='tag'>3단계</span><span class='txt'>수급자격 신청 — 이 날이 모든 날짜의 기준</span><span class='num'>센터에서</span></div>
      <p class='foot'>이직확인서는 회사 몫입니다. 안 나왔다고 3단계를 미룰 필요는 없습니다.</p>
    """),
    "12_실업급여_첫입금": card_html("""
      <h2>첫 입금까지 걸리는 시간</h2>
      <p class='sub'>수급자격 신청일을 0일로 놓고</p>
      <div class='row'><span class='tag'>0일</span><span class='txt'>고용센터 방문, 수급자격 신청</span><span class='num'>기준일</span></div>
      <div class='row'><span class='tag'>+7일</span><span class='txt'>대기기간 — 이 기간은 지급되지 않음</span><span class='num'>0원</span></div>
      <div class='row'><span class='tag'>+14일</span><span class='txt'>1차 실업인정일</span><span class='num'>8일분</span></div>
      <div class='row'><span class='tag'>3주 안팎</span><span class='txt'>첫 입금, 상한액 기준</span><span class='num'>544,800원</span></div>
      <p class='foot'>첫 달은 한 달치가 아닙니다. 두 번째 회차부터 4주 단위로 커집니다.</p>
    """),
    "13_실업급여계산_공식": card_html("""
      <h2>구직급여, 계산기는 이렇게 돌아갑니다</h2>
      <p class='sub'>이직 전 3개월 평균임금 → 60% → 상하한 조정, 세 단계뿐</p>
      <div class='flow'>
        <div class='step'><div class='k'>STEP 1</div><div class='v'>3개월 총급여<br>÷ 91일</div><div class='d'>평균임금일액</div></div>
        <div class='arrow'>→</div>
        <div class='step'><div class='k'>STEP 2</div><div class='v'>× 60%</div><div class='d'>구직급여 기본값</div></div>
        <div class='arrow'>→</div>
        <div class='step'><div class='k'>STEP 3</div><div class='v'>상·하한<br>사이로 조정</div><div class='d'>최종 하루 금액</div></div>
      </div>
      <div class='range'>
        <div class='pill' style='background:#4263eb;'><div class='t'>이보다 낮으면 올림</div><div class='n'>하한 66,048원</div></div>
        <div class='gap'>차이<br><b>2,052원</b></div>
        <div class='pill' style='background:#f76707;'><div class='t'>이보다 높으면 내림</div><div class='n'>상한 68,100원</div></div>
      </div>
      <p class='foot'>하한은 2026년 최저임금 10,320원 × 80% × 8시간으로 정해집니다.</p>
    """),
    "14_실업급여계산_예시표": card_html("""
      <h2>월급별로 어디에 걸리는지</h2>
      <p class='sub'>같은 공식, 다른 결과 · 세 가지 월급으로 계산</p>
      <div class='exgrid'>
        <div class='ex'>
          <span class='badge' style='background:#4263eb;'>하한 적용</span>
          <div class='pay'>월 300만 원</div>
          <div class='amt'>66,048원 / 일</div>
          <div class='note'>60% 계산값 59,341원이<br>하한보다 낮아 올림</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#12b886;'>그대로 적용</span>
          <div class='pay'>월 340만 원</div>
          <div class='amt'>67,253원 / 일</div>
          <div class='note'>상·하한 사이라<br>계산값 그대로</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#f76707;'>상한 적용</span>
          <div class='pay'>월 500만 원</div>
          <div class='amt'>68,100원 / 일</div>
          <div class='note'>60% 계산값 98,901원이<br>상한보다 높아 내림</div>
        </div>
      </div>
      <p class='foot'>300만 원 × 180일 = 11,888,640원. 같은 월급도 가입기간에 따라 수백만 원 차이 납니다.</p>
    """),
    "15_국민연금_수령나이표": card_html("""
      <h2>출생연도별 국민연금 수령나이</h2>
      <p class='sub'>노령연금 지급개시연령 · 국민연금법 제61조</p>
      <div class='row'><span class='tag'>~1952년생</span><span class='txt'>60세부터</span></div>
      <div class='row'><span class='tag'>1953~56년생</span><span class='txt'>61세부터</span></div>
      <div class='row'><span class='tag'>1957~60년생</span><span class='txt'>62세부터</span></div>
      <div class='row'><span class='tag'>1961~64년생</span><span class='txt'>63세부터</span></div>
      <div class='row'><span class='tag'>1965~68년생</span><span class='txt'>64세부터</span></div>
      <div class='row'><span class='tag'>1969년생~</span><span class='txt'>65세부터</span></div>
      <p class='foot'>출생연도가 늦을수록 수령 나이가 1세씩 늦춰지도록 단계적으로 조정됩니다.</p>
    """),
    "16_국민연금_조기연기비교": card_html("""
      <h2>조기수령·연기수령, 5년 기준 얼마나 차이날까</h2>
      <p class='sub'>기본연금액 월 100만 원일 때 · 1년당 조기 6% 감액, 연기 7.2% 가산</p>
      <div class='exgrid'>
        <div class='ex'>
          <span class='badge' style='background:#e03131;'>5년 조기</span>
          <div class='pay'>30% 감액</div>
          <div class='amt'>70만 원</div>
          <div class='note'>당겨 받는 대신<br>평생 감액 적용</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#495057;'>정상 수령</span>
          <div class='pay'>기준 금액</div>
          <div class='amt'>100만 원</div>
          <div class='note'>출생연도별<br>수령나이 도달 시</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#1b64da;'>5년 연기</span>
          <div class='pay'>36% 가산</div>
          <div class='amt'>136만 원</div>
          <div class='note'>늦게 받는 대신<br>평생 가산 적용</div>
        </div>
      </div>
      <p class='foot'>한 번 정해진 감액·가산율은 평생 유지되고, 취소나 재조정은 되지 않습니다.</p>
    """),
    "17_지역가입자_건보료계산흐름": card_html("""
      <h2>지역가입자 건강보험료, 이렇게 더합니다</h2>
      <p class='sub'>소득보험료 + 재산보험료 = 월 보험료</p>
      <div class='flow'>
        <div class='step'><div class='k'>소득</div><div class='v'>연소득<br>× 7.19%</div><div class='d'>소득보험료</div></div>
        <div class='arrow'>+</div>
        <div class='step'><div class='k'>재산</div><div class='v'>재산 점수<br>× 211.5원</div><div class='d'>재산보험료</div></div>
        <div class='arrow'>=</div>
        <div class='step'><div class='k'>합산</div><div class='v'>월<br>보험료</div><div class='d'>최저 20,160원</div></div>
      </div>
      <p class='foot'>재산은 기본공제 1억 원을 뺀 금액부터 점수가 매겨지고, 자동차는 2024년 2월부터 빠졌습니다.</p>
    """),
    "18_직장가입자_지역가입자_비교": card_html("""
      <h2>직장가입자 vs 지역가입자, 계산이 다릅니다</h2>
      <p class='sub'>보는 항목 자체가 다르다</p>
      <div class='row'><span class='tag'>직장가입자</span><span class='txt'>보수월액 × 보험료율, 회사와 절반씩</span></div>
      <div class='row'><span class='tag'>지역가입자</span><span class='txt'>소득보험료 + 재산보험료, 전액 본인 부담</span></div>
      <p class='foot'>소득만 보던 직장가입자에서 은퇴 등으로 전환되면, 집이 있다는 이유로 보험료가 늘어날 수 있습니다.</p>
    """),
    "19_근로장려금_기한후_감액": card_html("""
      <h2>기한후 신청하면 5% 깎입니다</h2>
      <p class='sub'>가구 유형별 최대액 기준 · 신청은 12월 1일까지</p>
      <div class='exgrid'>
        <div class='ex'>
          <span class='badge' style='background:#1b64da;'>단독</span>
          <div class='pay'>165만 원 →</div>
          <div class='amt'>156.75만 원</div>
          <div class='note'>8만 2,500원 감액</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#12b886;'>홑벌이</span>
          <div class='pay'>285만 원 →</div>
          <div class='amt'>270.75만 원</div>
          <div class='note'>14만 2,500원 감액</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#f76707;'>맞벌이</span>
          <div class='pay'>330만 원 →</div>
          <div class='amt'>313.5만 원</div>
          <div class='note'>16만 5천 원 감액</div>
        </div>
      </div>
      <p class='foot'>소득·재산 요건은 정기신청과 같습니다. 줄어드는 것은 지급액 5%뿐입니다.</p>
    """),
    "20_근로장려금_기한후_지급일정": card_html("""
      <h2>기한후 신청, 입금은 언제 되나</h2>
      <p class='sub'>신청일로부터 4개월 이내 · 세무서 개별 심사</p>
      <div class='row'><span class='tag'>~12/1</span><span class='txt'>기한후 신청 마감 (12월 2일부터 접수 불가)</span></div>
      <div class='row'><span class='tag'>11/10 신청</span><span class='txt'>신청일부터 4개월 이내</span><span class='num'>2027년 3월 10일까지</span></div>
      <div class='row'><span class='tag'>12/1 신청</span><span class='txt'>신청일부터 4개월 이내</span><span class='num'>2027년 4월 1일까지</span></div>
      <p class='foot'>정기신청처럼 일괄 지급되지 않고 심사가 끝나는 순서대로 입금됩니다.</p>
    """),
    "21_납부확인서_자격득실확인서_비교": card_html("""
      <h2>납부확인서 vs 자격득실확인서</h2>
      <p class='sub'>이름은 비슷하지만 증명하는 내용이 다릅니다</p>
      <div class='row'><span class='tag'>납부확인서</span><span class='txt'>기간별로 보험료를 얼마 냈는지</span><span class='num'>금액</span></div>
      <div class='row'><span class='tag'>자격득실</span><span class='txt'>언제 가입하고 언제 빠졌는지</span><span class='num'>가입 이력</span></div>
      <p class='foot'>납부확인서는 2001년 이후 납부분부터 발급됩니다. 제출처가 어느 쪽을 원하는지 먼저 확인하세요.</p>
    """),
    "22_납부확인서_발급경로": card_html("""
      <h2>건강보험료 납부확인서 발급 경로 4가지</h2>
      <p class='sub'>국민건강보험공단 안내 기준</p>
      <div class='row'><span class='tag'>홈페이지</span><span class='txt'>로그인 → 개인민원 → 보험료 납부확인서</span></div>
      <div class='row'><span class='tag'>모바일 앱</span><span class='txt'>건강보험25시 (옛 The건강보험)</span></div>
      <div class='row'><span class='tag'>전화</span><span class='txt'>디지털ARS로 직접 신청</span><span class='num'>1577-1000</span></div>
      <div class='row'><span class='tag'>지사 방문</span><span class='txt'>신분증 지참</span></div>
      <p class='foot'>직장가입자의 피부양자는 보험료 납부 대상이 아니어서 발급되지 않습니다.</p>
    """),
    "23_납부확인서_발급화면_순서": card_html("""
      <h2>발급 화면에서 고르는 순서</h2>
      <p class='sub'>공단 홈페이지 기준 · 용도를 잘못 고르면 다시 발급해야 합니다</p>
      <div class='flow'>
        <div class='step'><div class='k'>1</div><div class='v'>발급<br>언어</div><div class='d'>국내 제출은 한글</div></div>
        <div class='arrow'>→</div>
        <div class='step'><div class='k'>2</div><div class='v'>기간</div><div class='d'>연월 정하고 조회</div></div>
        <div class='arrow'>→</div>
        <div class='step'><div class='k'>3</div><div class='v'>용도</div><div class='d'>제출처에 먼저 확인</div></div>
        <div class='arrow'>→</div>
        <div class='step'><div class='k'>4</div><div class='v'>보험<br>종류</div><div class='d'>건강보험 등</div></div>
      </div>
      <p class='foot'>고른 뒤 프린트 발급 또는 팩스전송을 누릅니다. 납부 직후에는 반영까지 영업일 2~3일이 걸립니다.</p>
    """),
    "24_실업급여_소정급여일수표": card_html("""
      <h2>실업급여 받는 일수, 가입기간과 나이로 정해집니다</h2>
      <p class='sub'>소정급여일수 · 고용보험법 별표 1 · 나이는 이직일 기준</p>
      <div class='row'><span class='tag'>1년 미만</span><span class='txt'>50세 미만 120일</span><span class='num'>50세 이상 120일</span></div>
      <div class='row'><span class='tag'>1~3년</span><span class='txt'>50세 미만 150일</span><span class='num'>50세 이상 180일</span></div>
      <div class='row'><span class='tag'>3~5년</span><span class='txt'>50세 미만 180일</span><span class='num'>50세 이상 210일</span></div>
      <div class='row'><span class='tag'>5~10년</span><span class='txt'>50세 미만 210일</span><span class='num'>50세 이상 240일</span></div>
      <div class='row'><span class='tag'>10년 이상</span><span class='txt'>50세 미만 240일</span><span class='num'>50세 이상 270일</span></div>
      <p class='foot'>장애인은 나이와 관계없이 50세 이상 기준을 적용합니다.</p>
    """),
    "25_실업급여_경계_하루차이": card_html("""
      <h2>경계를 하루 넘기면 달라지는 일수</h2>
      <p class='sub'>금액은 2026년 하한액 하루 66,048원 기준</p>
      <div class='exgrid'>
        <div class='ex'>
          <span class='badge' style='background:#1b64da;'>가입 1년 · 50세 미만</span>
          <div class='pay'>120일 →</div>
          <div class='amt'>150일</div>
          <div class='note'>+30일<br>약 198만 원</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#12b886;'>가입 1년 · 50세 이상</span>
          <div class='pay'>120일 →</div>
          <div class='amt'>180일</div>
          <div class='note'>+60일<br>약 396만 원</div>
        </div>
        <div class='ex'>
          <span class='badge' style='background:#f76707;'>50세 생일 · 가입 1~3년</span>
          <div class='pay'>150일 →</div>
          <div class='amt'>180일</div>
          <div class='note'>+30일<br>약 198만 원</div>
        </div>
      </div>
      <p class='foot'>3년·5년·10년 경계에서도 30일씩 늘어납니다. 기준일은 퇴사한 날(이직일)입니다.</p>
    """),
    "26_실업급여_가입기간_합산": card_html("""
      <h2>이전 직장 가입기간, 합쳐지는 경우와 아닌 경우</h2>
      <p class='sub'>고용보험법 제50조</p>
      <div class='row'><span class='tag'>합산</span><span class='txt'>이전 직장 상실일부터 3년 안에 다시 가입</span></div>
      <div class='row'><span class='tag'>제외</span><span class='txt'>이전 직장을 나오며 실업급여를 받은 기간</span></div>
      <div class='row'><span class='tag'>제외</span><span class='txt'>상실 후 3년을 넘겨 다시 가입한 경우의 이전 기간</span></div>
      <p class='foot'>지금 회사 근속만이 아니라 합산된 가입기간으로 일수가 정해집니다.</p>
    """),
    "27_실업급여_해외여행_기준": card_html("""
      <h2>실업급여 받는 중 해외여행, 기준은 세 가지</h2>
      <p class='sub'>고용노동부 고객상담센터 안내 기준</p>
      <div class='row'><span class='tag'>여행</span><span class='txt'>출국·해외여행 자체는 제한 없음</span><span class='num'>가능</span></div>
      <div class='row'><span class='tag'>실업인정일</span><span class='txt'>그날은 국내에서 본인이 직접 신청</span><span class='num'>필수</span></div>
      <div class='row'><span class='tag'>해외 접속</span><span class='txt'>해외에서 인터넷으로 신청하면 부정수급</span><span class='num'>환수</span></div>
      <p class='foot'>여행 기간이 2주든 한 달이든, 따지는 것은 실업인정일과 겹치는지입니다.</p>
    """),
    "28_실업급여_실업인정일_날짜변경": card_html("""
      <h2>여행과 실업인정일이 겹칠 때</h2>
      <p class='sub'>실업인정일 변경 · 고용보험법 시행규칙</p>
      <div class='row'><span class='tag'>출국 전</span><span class='txt'>고용센터에 실업인정일 변경이 되는지 문의</span></div>
      <div class='row'><span class='tag'>놓쳤다면</span><span class='txt'>실업인정일 다음 날부터 고용센터 출석</span><span class='num'>14일 이내</span></div>
      <div class='row'><span class='tag'>착오 사유</span><span class='txt'>날짜를 잊은 경우의 변경</span><span class='num'>수급기간 중 1회</span></div>
      <p class='foot'>해외 취업이 목적이면 출국 전 해외 재취업활동계획서를 내고 해외에서 인정받는 길이 따로 있습니다.</p>
    """),
    "29_연말정산_부양가족_150만원": hero_card(
        ACCENT["세금"], "부양가족 한 명마다 빠지는 소득", "기본공제 · 2026년 귀속 연말정산",
        "150", "만 원", "나이 요건과 소득 요건을 둘 다 채운 가족 한 명당 소득에서 150만 원을 뺍니다.",
        "장애인은 나이 요건이 없고 200만 원이 더 공제됩니다."),
    "30_연말정산_부양가족_개편안_시점": timeline_card(
        ACCENT["세금"], "소득 기준 300만 원, 언제부터인가", "2026년 세제개편안 · 국회 통과 전",
        [("2026년 8월 3일", "정부가 세제개편안 발표", "소득금액 100만 원 → 300만 원, 총급여 500만 원 → 750만 원"),
         ("2027년 1~2월", "이번 연말정산 (2026년 소득분)", "지금 기준 그대로 100만 원 · 500만 원"),
         ("2027년 1월 1일 이후", "개편안이 적용되는 소득", "국회를 통과해야 확정됩니다"),
         ("2028년 초", "새 기준으로 하는 첫 연말정산", "2027년 소득분부터")],
        "100만 원 기준은 1996년부터, 총급여 500만 원 기준은 2016년부터 유지돼 왔습니다."),
    "31_연말정산_부양가족_실수": checklist_card(
        ACCENT["세금"], "부양가족을 올리기 전에 확인할 것", "국세청이 안내한 자주 틀리는 유형",
        [("가족의 소득금액이 100만 원 이하인가", "근로소득만 있으면 총급여 500만 원 이하"),
         ("집이나 상가를 판 해가 아닌가", "양도소득금액도 소득 기준에 들어갑니다"),
         ("형제자매와 부모님을 겹쳐 올리지 않았는가", "같은 부모님은 한 명만 공제받습니다"),
         ("소득 초과 가족의 카드·보험료를 넣지 않았는가", "의료비만 소득 요건 없이 공제됩니다")],
        "과다공제로 점검받으면 덜 낸 세금에 가산세가 붙습니다."),
    "32_연말정산_월세_공제액": bar_card(
        ACCENT["세금"], "월세에 따라 줄어드는 세금", "총급여 5,500만 원 이하 · 공제율 17% · 2026년 귀속",
        [("월세 40만 원 (연 480만 원)", "81만 6천 원", 48), ("월세 60만 원 (연 720만 원)", "122만 4천 원", 72),
         ("월세 100만 원 (한도 1,000만 원 적용)", "170만 원", 100)],
        "총급여 5,500만 원 초과 8,000만 원 이하는 15%, 최대 150만 원입니다."),
    "33_연말정산_월세_조건": checklist_card(
        ACCENT["세금"], "월세 세액공제를 받는 조건", "국세청 연말정산 안내 · 2026년 귀속",
        [("12월 31일 기준 무주택 세대인가", "세대주가 공제받지 않으면 세대원도 가능합니다"),
         ("총급여가 8,000만 원 이하인가", "종합소득금액으로는 7,000만 원 이하"),
         ("전용 85㎡ 이하이거나 기준시가 4억 원 이하인가", "주거용 오피스텔과 고시원도 포함됩니다"),
         ("계약서 주소로 전입신고를 했는가", "주민등록등본 주소와 계약서 주소가 같아야 합니다")],
        "확정일자는 요건이 아닙니다."),
    "34_연말정산_중도퇴사_순서": timeline_card(
        post_look(14), "2026년에 퇴사했다면 이 순서로", "소득세법 제137조·제138조·제143조",
        [("퇴사하는 달", "회사가 그날까지의 급여로 먼저 정산", "공제신고서를 안 냈다면 본인 기본공제와 표준세액공제 13만 원만"),
         ("다음 달 말일까지", "근로소득 원천징수영수증 받기", "전 회사가 발급합니다"),
         ("2027년 1~2월", "같은 해에 재취업했다면", "새 회사에 영수증을 내고 합산해 연말정산"),
         ("2027년 5월", "재취업하지 않았다면", "홈택스에서 종합소득세 신고로 빠진 공제 넣기")],
        "영수증의 결정세액에 금액이 있어야 더 돌려받을 세금이 있습니다."),
    "35_연말정산_의료비_문턱": hero_card(
        post_look(15), "의료비는 여기서부터 공제됩니다", "국세청 특별세액공제 안내 · 2026년 귀속",
        "3", "% 초과", "총급여의 3%를 넘긴 의료비에만 15%를 공제합니다. 총급여 5,000만원이면 150만원까지는 공제되지 않습니다.",
        "실손보험으로 돌려받은 금액은 의료비에서 먼저 뺍니다."),
    "36_연말정산_의료비_부부": bar_card(
        post_look(15), "병원비 300만원, 낸 사람에 따라", "의료비 15% · 실손보험금 없음 가정",
        [("총급여 6,000만원인 사람이 냄 (문턱 180만원)", "18만원", 57), ("총급여 3,000만원인 사람이 냄 (문턱 90만원)", "31만 5천원", 100)],
        "줄어드는 세금은 그 사람이 낼 세금(결정세액)보다 클 수 없습니다."),
    "37_건강보험료_환급금_3년": hero_card(
        post_look(16), "환급금을 받을 수 있는 기간", "국민건강보험법 제91조(시효)",
        "3", "년", "보험료 과오납, 상한액 초과, 과다 본인부담금 모두 3년 동안 신청하지 않으면 받을 권리가 사라집니다.",
        "조회는 공단 홈페이지·건강보험25시 앱·1577-1000에서 합니다."),
    "38_건강보험료_환급금_정산": timeline_card(
        post_look(16), "여러 병원 병원비가 상한액을 넘었다면", "국민건강보험공단 본인부담상한제 안내",
        [("2026년 1~12월", "진료받고 병원비 내기", "비급여·상급병실(2~3인실) 입원료 등은 합산에서 빠집니다"),
         ("2027년 8월경", "공단이 상한액과 초과금 확정", "연평균 건강보험료로 소득 구간을 정합니다"),
         ("확정 뒤", "지급신청서가 든 안내문 받기", "홈페이지·앱·전화·지사·팩스·우편으로 신청"),
         ("3년 안", "신청해야 받을 수 있음", "국민건강보험법 제91조")],
        "한 병원에서 843만원을 넘긴 몫은 병원 창구에서 바로 빠집니다(사전급여)."),
    "39_노령연금_10년": hero_card(
        post_look(17), "노령연금을 받는 기준은 하나", "국민연금법 제61조",
        "10", "년 이상", "국민연금 가입기간이 10년 이상이면 노령연금을 평생 매달 받습니다. 자동차나 재산은 보지 않습니다.",
        "10년 미만이면 낸 보험료에 이자를 더해 반환일시금으로 받습니다."),
    "40_노령연금_기간채우기": checklist_card(
        post_look(17), "10년이 모자랄 때 확인할 것", "국민연금법 제13조·제78조·제92조",
        [("보험료를 못 낸 기간이 있는가", "추후납부 — 10년 미만의 범위에서 신청"),
         ("반환일시금을 받은 적이 있는가", "반납하면 그 기간을 다시 가입기간으로 셉니다"),
         ("60세가 지났는가", "65세까지 임의계속가입을 신청할 수 있습니다")],
        "내 가입 이력은 국민연금공단에서 확인합니다."),
    "41_연말정산_카드공제_문턱": hero_card(
        post_look(18), "카드 공제는 여기서부터", "조세특례제한법 제126조의2 · 2026년 사용분",
        "25", "% 초과", "총급여의 25%를 넘긴 카드 사용액부터 공제합니다. 총급여 5,000만원이면 1,250만원까지는 공제가 없습니다.",
        "국외에서 쓴 돈과 자동차 구입액은 사용액에서 빠집니다."),
    "42_연말정산_카드공제_구성": bar_card(
        post_look(18), "같은 2,000만원, 공제액이 다릅니다", "총급여 5,000만원 · 문턱 1,250만원 가정",
        [("신용카드만 2,000만원", "112만 5천원", 60), ("신용 1,500만 + 체크 500만원", "187만 5천원", 100)],
        "문턱은 신용카드 사용분으로 먼저 채운 것으로 계산합니다."),
    "43_실업급여_구직활동_횟수": hero_card(
        post_look(19), "5차부터 필요한 횟수", "고용노동부 실업인정 안내 · 일반 수급자",
        "2", "회", "5차부터는 재취업활동이 2회 필요하고, 그중 입사지원이나 채용면접 같은 구직활동이 1회 이상 들어가야 합니다.",
        "2·3·4차는 재취업활동 1회입니다."),
    "44_실업급여_구직활동_확인": checklist_card(
        post_look(19), "실업인정 전에 확인할 것", "고용노동부 실업인정 안내",
        [("입사지원이나 면접이 1회 이상 있는가", "취업특강만으로는 5차의 구직활동 요건을 채우지 못합니다"),
         ("취업특강이 3회를 넘지 않았는가", "직업심리검사와 심리안정프로그램은 각각 1회까지입니다"),
         ("활동 날짜가 서로 다른가", "같은 날 여러 활동은 1건으로만 인정됩니다")],
        "내 차수와 횟수는 고용24 또는 담당 고용센터에서 확인합니다."),
    "45_연말정산_환급_계산": bar_card(
        post_look(20), "같은 120만원을 냈어도 결과가 갈립니다", "기납부세액 120만원 가정 · 결정세액에 따라",
        [("결정세액 100만원", "20만원 환급", 80), ("결정세액 130만원", "10만원 추가", 40),
         ("결정세액 145만원", "25만원 추가", 100)],
        "결정세액 − 기납부세액이 마이너스면 환급, 플러스면 추가 납부입니다."),
    "46_연말정산_분납_기준": hero_card(
        post_look(20), "나눠 내는 기준은 이 금액입니다", "소득세법 제137조 제4항",
        "10", "만원 초과", "추가 납부세액이 10만원을 넘으면 2월분부터 4월분 급여를 줄 때까지 나누어 원천징수할 수 있습니다.",
        "신청 방법은 회사 급여 담당에 확인하세요."),
    "47_조기재취업수당_금액": hero_card(
        post_look(21), "남은 일수가 160일이면 받는 금액", "고용보험법 시행령 제85조 · 일액 6만원 가정",
        "480", "만원", "구직급여일액 6만원 × 미지급일수 160일 × 1/2로 계산합니다. 소정급여일수가 240일인 사람을 가정했습니다.",
        "남은 일수가 절반(120일)에 못 미치면 받을 수 없습니다."),
    "48_조기재취업수당_제외": checklist_card(
        post_look(21), "12개월 일해도 빠지는 경우", "고용보험법 시행령 제84조",
        [("옛 직장이나 관련 사업주로 돌아갔는가", "최후 이직 사업주에게 재고용되면 지급하지 않습니다"),
         ("실업 신고 전에 채용을 약속했는가", "신고일 이전에 약속한 사업주에게 고용된 경우도 제외됩니다"),
         ("월 임금이 574만원 이상인가", "고용노동부 고시 기준이며 중간에 바뀔 수 있습니다")],
        "공무원 채용과 병역 대체복무 근무도 제외 대상입니다."),
    "49_국민연금추납_기한": hero_card(
        post_look(22), "납부 기한이 해를 넘기면 더 냅니다", "국민연금법 제92조 · 부칙 · 기준소득월액 300만원 · 12개월 가정",
        "18", "만원 차이", "기한이 2026년이면 9.5%로 342만원, 2027년으로 넘어가면 10%로 360만원입니다.",
        "12월에 신청해 같은 달에 내면 2026년 비율 9.5%를 씁니다."),
    "50_국민연금추납_체크": checklist_card(
        post_look(22), "추납 신청 전에 확인할 것", "국민연금법 제92조 · 시행령 제62조",
        [("안 낸 기간이 대상 사유에 해당하는가", "납부예외·군 복무·적용 제외 기간이며 10년 미만까지 가능합니다"),
         ("신청 달과 납부 기한이 같은 해인가", "기한이 2027년으로 넘어가면 10%를 씁니다"),
         ("한 번에 낼지 나눠 낼지 정했는가", "분할은 60회 범위에서 월 1회이고 이자가 붙습니다")],
        "이자율과 분할 때의 금액은 국민연금공단에서 확인합니다."),
    "51_이직확인서_기한": hero_card(
        post_look(23), "회사가 이직확인서를 줘야 하는 기한", "고용보험법 시행규칙 제82조의2",
        "10", "일 이내", "발급요청서를 제출받은 날부터 10일 이내에 사업주가 이직확인서를 발급해야 합니다.",
        "10일 안에 못 받아도 서류 없이 수급자격 인정을 신청할 수 있습니다."),
    "52_이직확인서_체크": checklist_card(
        post_look(23), "이직확인서 받기 전에 확인할 것", "고용보험법 제42조 · 시행규칙 제82조의2",
        [("회사에 발급요청서를 냈는가", "요청한 날짜를 적어 두면 10일 기한을 셀 수 있습니다"),
         ("월 보수와 피보험 단위기간이 맞는가", "구직급여 기초일액 산정에 이직확인서의 월 보수가 쓰입니다"),
         ("이직 후 바로 신고했는가", "구직신청과 수급자격 인정신청은 이직 후 지체 없이 합니다")],
        "서류가 늦어도 신청은 미루지 않고 고용센터에 먼저 문의합니다."),
    "53_간소화_일정": timeline_card(
        post_look(24), "지난해 간소화 일정은 이랬습니다", "정책브리핑 · 2025년 귀속 기준",
        [("11월 30일까지", "회사 일괄제공 신청", "근로자 명단을 홈택스에 등록합니다."),
         ("12월 1일~1월 15일", "근로자 동의", "홈택스나 손택스에서 동의합니다."),
         ("1월 15일", "간소화 서비스 개통", "수정·추가 자료는 1월 18일까지 받았습니다."),
         ("1월 20일", "최종 확정 자료 제공", "일괄제공 회사는 17일 또는 20일에 받았습니다.")],
        "올해 일정은 국세청 공지로 확인하세요."),
    "54_간소화_체크": checklist_card(
        post_look(24), "간소화 조회 전에 확인할 것", "소득세법 제165조 · 시행령 제216조의3",
        [("부양가족의 동의를 받았는가", "동의가 있어야 근로자에게 부양가족 정보를 제공할 수 있습니다"),
         ("부양가족 소득이 100만원을 넘는가", "근로소득만 있으면 총급여 500만원이 기준이며 넘으면 제외됩니다"),
         ("조회되지 않는 자료를 정리했는가", "일괄제공 제외 자료와 의료비는 영수증으로 직접 챙깁니다")],
        "공제 요건 충족 여부는 근로자가 직접 확인합니다."),
    "55_연금소득공제_구간": timeline_card(
        post_look(25), "연금소득공제는 구간마다 다릅니다", "국세청 연금소득 안내 · 소득세법 제47조의2",
        [("350만원 이하", "총연금액 전액 공제", "공제를 빼면 연금소득금액은 0원입니다."),
         ("350만원 초과 700만원 이하", "350만원 + 초과분의 40%", "480만원이면 공제 402만원입니다."),
         ("700만원 초과 1,400만원 이하", "490만원 + 초과분의 20%", "구간이 오를수록 공제율이 낮아집니다."),
         ("1,400만원 초과", "630만원 + 초과분의 10%", "공제 한도는 900만원입니다.")],
        "총연금액은 과세 대상 연금만 말합니다."),
    "56_연금액별_계산예": bar_card(
        post_look(25), "같은 부모님도 연금액에 따라 갈립니다", "과세 대상 연금 기준 · 가상 사례 · 소득금액 100만원 이하면 가능",
        [("연 480만원", "소득금액 78만원 · 가능", 52), ("연 5,166,667원", "소득금액 100만원 · 경계", 67),
         ("연 600만원", "소득금액 150만원 · 불가능", 100)],
        "연금소득금액은 총연금액에서 연금소득공제를 뺀 값입니다."),
    "57_따로사는부모님_요건": checklist_card(
        post_look(26), "따로 사는 부모님 공제, 3가지를 봅니다", "정책브리핑(국세청) · 2024년 12월 게시",
        [("실제로 부양하고 있는가", "주거 형편상 따로 살아도 실제로 부양하면 기본공제가 가능합니다"),
         ("소득금액이 100만원 이하인가", "근로소득만 있으면 총급여 500만원이 기준입니다"),
         ("1966년 12월 31일 이전 출생인가", "2026년 귀속은 계산한 값이니 홈택스에서 확인합니다")],
        "형제자매 중 1명만 같은 부모님을 공제받을 수 있습니다."),
    "58_형제자매_중복공제": hero_card(
        post_look(26), "같은 부모님은 한 명만 올릴 수 있습니다", "국세청 안내 · 형제자매 중복공제",
        "1", "명만 공제",
        "다른 형제자매의 기본공제대상자이면 본인의 공제 대상으로는 받을 수 없습니다.",
        "연말정산 전에 형제끼리 누가 올릴지 정해 두세요."),
    "59_카드공제_문턱": hero_card(
        post_look(27), "카드 공제는 각자의 문턱부터", "국세청 국세상담센터 Q&A · 신용카드 등 사용액",
        "25", "% 넘게 쓴 금액부터",
        "문턱은 부부 각자의 총급여로 따로 계산합니다. 맞벌이 부부의 카드 사용액은 합칠 수 없습니다.",
        "공제율: 신용카드 15% · 현금영수증·체크카드 30% · 전통시장·대중교통 40%"),
    "60_맞벌이_카드배분": bar_card(
        post_look(27), "같은 1,800만원도 누구 카드냐에 따라 다릅니다", "가상 사례 · 전부 신용카드(15%)로 가정",
        [("남편 카드로 1,800만원", "소득공제 45만원", 67), ("아내 1,200만원 + 남편 600만원", "소득공제 67.5만원", 100)],
        "남편 총급여 6,000만원(문턱 1,500만원) · 아내 3,000만원(문턱 750만원)"),
    "61_경정청구_수정신고": timeline_card(
        post_look(28), "잘못 공제는 방향마다 고치는 길이 다릅니다", "국세기본법 제45조의2·제48조 · 정책브리핑(국세청)",
        [("5월 신고 기간", "그 신고에서 바로 정정", "국세청은 가급적 이 기간에 고치라고 안내합니다."),
         ("공제를 덜 받음", "경정청구", "법정신고기한 후 5년 이내, 세무서는 2개월 안에 통지합니다."),
         ("공제를 더 받음", "수정신고", "과소납부세액의 10% 가산세와 1일 0.022% 납부지연 가산세가 붙습니다.")],
        "결정세액이 없었다면 경정청구로 돌려받을 세금도 없습니다."),
    "62_수정신고_시점별가산세": bar_card(
        post_look(28), "고치는 시점에 따라 가산세가 10배 차이", "가상 사례 · 과소납부세액 30만원 가정",
        [("1개월 이내 (90% 감면)", "3,000원", 10), ("6개월 이내 (50% 감면)", "15,000원", 50),
         ("2년 넘게 지남 (감면 없음)", "30,000원", 100)],
        "납부지연 가산세는 감면과 별개로 날짜만큼 붙습니다."),
    "63_미리보기_3단계": timeline_card(
        post_look(29), "미리보기는 3단계로 계산합니다", "국세청 안내 · 올해 이용 기간 10월 28일~12월 18일",
        [("1단계", "연봉과 카드 사용액", "예상 총급여를 넣고 1~9월 카드 사용액을 확인합니다."),
         ("2단계", "공제 항목 지출", "주택자금·보험료·의료비·교육비 예상액을 넣습니다."),
         ("3단계", "3년 추이 비교", "총급여·공제액·결정세액 변화를 그래프로 봅니다.")],
        "결과는 참고값이고, 확정은 1월 간소화 자료로 합니다."),
    "64_문턱후_결제수단": bar_card(
        post_look(29), "문턱을 넘긴 뒤에는 공제액이 2배 차이", "가상 사례 · 공제 한도 미반영",
        [("신용카드 100만원", "소득공제 15만원", 50), ("체크카드·현금영수증 100만원", "소득공제 30만원", 100)],
        "총급여 5,000만원이면 문턱은 1,250만원입니다. 넘기 전에는 공제가 없습니다."),
    "65_IRP_한도두겹": timeline_card(
        post_look(30), "IRP 공제 한도는 두 겹입니다", "소득세법 제59조의3 · 국세상담센터 Q&A",
        [("연금저축", "연 600만원까지", "넘긴 돈은 IRP 칸을 채워 주지 않습니다."),
         ("IRP(퇴직연금)", "합산 연 900만원까지", "연금저축 없이 퇴직연금만으로도 인정됩니다."),
         ("공제율(지방소득세 포함)", "총급여 5,500만원 이하 16.5%", "넘으면 13.2%입니다.")],
        "DC형 회사 부담금은 공제 대상이 아닙니다."),
    "66_IRP_배분별공제": bar_card(
        post_look(30), "같은 1,000만원도 공제액이 갈립니다", "가상 사례 · 총급여 5,000만원 · 지방소득세 포함 16.5%",
        [("연금저축 600만원 + IRP 400만원", "세액공제 148.5만원", 100), ("연금저축 800만원 + IRP 200만원", "세액공제 132만원", 89)],
        "둘째 줄은 연금저축 200만원이 한도를 넘어 빠집니다."),
    "67_건보료_11월기준": timeline_card(
        post_look(31), "11월 고지서를 바꾸는 자료", "국민건강보험공단 안내 규칙 · 2026년 11월분",
        [("소득", "2025년 귀속 소득", "지금 번 돈이 줄어도 바로 반영되지 않습니다."),
         ("재산", "2026년 6월 1일 재산세 과세표준", "이 값이 바뀐 세대는 재산 보험료가 달라집니다."),
         ("적용", "2026년 11월~2027년 10월", "새 자료로 계산한 보험료를 이 기간에 냅니다.")],
        "소득이나 재산이 바뀐 세대만 금액이 달라집니다."),
    "68_건보료_소득별": bar_card(
        post_look(31), "연소득이 늘면 소득 보험료도 오릅니다", "가상 사례 · 보험료율 7.19% · 장기요양보험료 제외",
        [("연소득 3,600만원", "월 215,700원", 86), ("연소득 4,200만원", "월 251,650원", 100)],
        "연소득이 600만원 늘면 월 35,950원 오릅니다."),
    "69_퇴직소득세_계산순서": timeline_card(
        post_look(32), "퇴직소득세는 이렇게 계산합니다", "국세청 퇴직소득세 계산방법 · 소득세법 제48조·제55조",
        [("1. 근속연수공제", "퇴직금 - 근속연수별 공제", "근속 10년이면 1,500만원을 뺍니다."),
         ("2. 1년치로 환산", "÷ 근속연수 × 12", "오래 일할수록 1년치 금액이 작아집니다."),
         ("3. 세율 뒤 되돌리기", "세율 6~45% → ÷ 12 × 근속연수", "마지막에 근속연수를 다시 곱합니다.")],
        "지방소득세 10%가 함께 원천징수됩니다."),
    "70_퇴직소득세_근속별": bar_card(
        post_look(32), "같은 3,000만원, 근속연수로 갈립니다", "가상 사례 · 지방소득세 포함",
        [("근속 5년", "85.25만원", 100), ("근속 10년", "22만원", 26)],
        "세후로는 2,914.75만원과 2,978만원을 받습니다."),
    "71_반환일시금_지급사유": checklist_card(
        post_look(33), "반환일시금은 이럴 때 받습니다", "국민연금법 제77조",
        [("가입기간 10년 미만으로 60세", "특례노령연금을 받는 사람은 제외"),
         ("가입자·가입자였던 사람의 사망", "유족연금이 나오면 제외"),
         ("국적 상실·국외 이주", "외국인은 본국법·협정에 따라 다름")],
        "퇴사만으로는 받을 수 없습니다."),
    "72_반환일시금_분할반납": bar_card(
        post_look(33), "반납금은 이만큼 나눠 낼 수 있습니다", "국민연금법 시행령 제52조",
        [("1년 미만", "3회", 12), ("1년 이상 5년 미만", "12회", 50), ("5년 이상", "24회", 100)],
        "60세 사유로 받은 반환일시금은 반납할 수 없습니다."),
    "73_임의계속가입_기한": timeline_card(
        post_look(34), "임의계속가입은 이 기간에 신청합니다", "국민연금법 제13조 · 국민연금공단 안내",
        [("60세", "신청 시작", "가입기간이 모자라거나 연금을 더 받으려 할 때"),
         ("65세 생일 전날", "신청 마감", "65세가 되면 새로 가입할 수 없습니다"),
         ("6개월 체납", "자격 상실", "보험료를 계속 안 내면 공단이 직권으로 없앱니다")],
        "60세 사유로 반환일시금을 받았다면 가입할 수 없습니다."),
    "74_임의계속가입_최소보험료": hero_card(
        post_look(34), "기타임의계속가입자의 가장 낮은 보험료", "국민연금공단 안내 · 2026년 4월~2027년 3월",
        "96,235", "원", "기준소득월액 101.3만원 × 보험료율 9.5%",
        "회사 몫 없이 본인이 전부 냅니다."),
    "75_경정청구_처리일정": timeline_card(
        post_look(35), "경정청구 뒤 일정은 이렇게 흘러갑니다", "국세기본법 제45조의2 · 제51조",
        [("청구일", "세무서 접수", "청구서를 받은 날부터 기한을 셉니다"),
         ("2개월 안", "결과 통지", "결정하거나 할 이유가 없다고 알립니다"),
         ("결정 후 30일 안", "환급 지급", "밀린 국세가 있으면 먼저 충당합니다")],
        "실제로는 기한보다 일찍 처리되기도 합니다."),
    "76_경정청구_통지지연": checklist_card(
        post_look(35), "2개월이 지나도 소식이 없다면", "국세기본법 제45조의2 제3항·제4항",
        [("관할 세무서에 진행 상황 묻기", "결정이 늦으면 세무서가 진행 상황을 알려야 합니다"),
         ("2개월 다음 날부터 불복 청구", "이의신청·심사청구·심판청구"),
         ("결정 통지 뒤 입금 확인", "결정한 날부터 30일 안에 지급")],
        "통지가 없어도 기다리지 않고 다음 절차로 넘어갈 수 있습니다."),
    "77_실업급여_취업기준": checklist_card(
        post_look(36), "알바라도 이러면 취업으로 봅니다", "고용24 · 고용노동부 민원 답변",
        [("월 60시간 이상 일하기로 정함", "주 15시간 이상 포함"),
         ("월 60시간 미만이어도 3개월 이상 계속", "생업 목적의 계속 근로"),
         ("하루 소득이 구직급여일액 이상", "그날은 취업일로 봅니다")],
        "취업이 아니어도 일한 날은 실업인정일에 신고합니다."),
    "78_실업급여_부정수급제재": bar_card(
        post_look(36), "신고 안 하면 이만큼 더 냅니다", "고용보험법 제62조 · 추가징수 한도",
        [("혼자 숨긴 경우", "받은 금액의 2배 이하", 40), ("사업주와 공모", "받은 금액의 5배 이하", 100)],
        "받은 구직급여는 따로 돌려줍니다. 자진신고하면 추가징수를 면제받을 수 있습니다."),
    "79_임의가입_대상": checklist_card(
        post_look(37), "임의가입은 이런 사람이 합니다", "국민연금공단 임의가입자 안내",
        [("소득 없는 배우자", "사업장·지역가입자, 공적연금 가입자의 배우자"),
         ("소득 없는 18세 이상 27세 미만", "학생·군복무 중, 보험료를 낸 적이 없는 경우"),
         ("기초생활 수급자", "생계·의료급여 또는 보장시설 수급자")],
        "18세 이상 60세 미만이면서 의무 가입 대상이 아닐 때입니다."),
    "80_임의가입_최소보험료": hero_card(
        post_look(37), "임의가입 최소 월 보험료", "국민연금공단 안내 · 2026년 4월~2027년 3월",
        "96,235", "원", "중위수 기준소득월액 101.3만원 × 보험료율 9.5%",
        "최소 금액으로 1년이면 1,154,820원입니다."),
    "81_직구_면세기준": checklist_card(
        post_look(38), "직구 면세 기준은 물건값", "관세청 안내 · 자가사용 물품",
        [("미국에서 보내는 물품", "물건값 200달러 이하"), ("그 밖의 나라", "물건값 150달러 이하"),
         ("국제 배송비·보험료", "명확히 구분되면 물건값에서 뺍니다")],
        "넘으면 배송비까지 더한 금액에 관세·부가세가 붙습니다."),
    "82_직구_한도초과_계산": bar_card(
        post_look(38), "한도 위아래 총비용 (가상 계산)", "미국 · 배송비 25달러 · 환율 1,400원 · 관세 8% 가정",
        [("물건 190달러 (면세)", "301,000원", 71), ("물건 230달러 (과세)", "424,116원", 100)],
        "물건값 차이는 56,000원, 총비용 차이는 123,116원입니다."),
    "83_직구_결제전_체크": checklist_card(
        post_look(38), "직구 결제 전 체크", "국내가와 같은 조건으로 비교",
        [("물건값과 국제 배송비", "결제 화면에서 따로 적기"), ("카드 해외 이용 수수료", "카드사 상품설명서"),
         ("반품 국제 배송비", "판매자 반품 정책")],
        "같은 모델, 같은 구성의 국내가와 총비용으로 비교합니다."),
    "84_퇴직금_지급기한": timeline_card(
        post_look(39), "퇴직금 지급 기한", "근로자퇴직급여 보장법 제9조 · 근로기준법 제37조",
        [("퇴직한 날", "지급 사유 발생", "여기서부터 날을 셉니다"), ("14일 안", "퇴직금 지급", "합의하면 늦출 수 있음"),
         ("그다음 날부터", "연 20% 지연이자", "늦은 날수만큼"), ("계속 안 주면", "노동포털 진정", "처리기간 25일")],
        "55세 전 퇴직이면 IRP 계좌로 받는 것이 원칙입니다."),
    "85_퇴직금_지연이자": hero_card(
        post_look(39), "퇴직금 지연이자 (가상 계산)", "퇴직금 1,000만원 · 30일 늦음 · 연 20%",
        "164,383", "원", "1,000만원 × 20% × 30일 ÷ 365일",
        "실제 금액은 늦어진 날수와 퇴직금으로 다시 계산하세요."),
    "86_중간정산_의료비기준": hero_card(
        post_look(40), "의료비 중간정산 기준 (가상 계산)", "6개월 이상 요양 · 연간 임금총액 4,000만원",
        "500", "만원 초과", "연간 임금총액 4,000만원 × 12.5%",
        "근로자가 부담한 의료비가 이 금액을 넘어야 사유가 됩니다."),
    "87_중간정산_받은뒤": checklist_card(
        post_look(40), "중간정산 받은 뒤 달라지는 것", "근로자퇴직급여 보장법 제8조 · 소득세법 시행령 제43조",
        [("근속기간", "정산 시점부터 새로 계산"), ("세금", "받은 날 퇴직으로 보고 퇴직소득세"),
         ("회사 서류", "퇴직 후 5년까지 보관")],
        "사유가 맞아도 회사가 반드시 줘야 하는 것은 아닙니다."),
    "88_중간정산_절차": timeline_card(
        post_look(40), "퇴직금 중간정산 순서", "퇴직금제도 가입자",
        [("1", "사유 확인", "시행령 9가지 중 해당하는지"), ("2", "회사에 요구", "증명 서류 제출"),
         ("3", "회사 승낙·지급", "퇴직소득세 떼고 지급"), ("4", "근속기간 새로", "정산 시점부터 다시 계산")],
        "원천징수영수증은 나중 퇴직 때까지 보관하세요."),
    "89_퇴직연금_수령한도": hero_card(
        post_look(41), "첫해 연금수령한도 (가상 계산)", "연금계좌 평가액 1억원 · 연금수령연차 1년",
        "1,200", "만원", "1억원 ÷ (11 − 1) × 120%",
        "한도를 넘겨 꺼낸 금액은 연금외수령으로 봅니다."),
    "90_퇴직연금_세금비교": bar_card(
        post_look(41), "받는 방식별 퇴직소득세 (가상 계산)", "미뤄 둔 퇴직소득세 300만원 · 같은 구간에서 받았다고 가정",
        [("일시금(연금외수령)", "300만원", 100), ("연금 1~10년차", "210만원", 70),
         ("연금 11~20년차", "180만원", 60), ("연금 20년 초과", "150만원", 50)],
        "소득세법 제129조 연금수령 원천징수세율 기준입니다."),
    "91_온풍기_전력량": hero_card(
        post_look(42), "히터 한 달 전력량 (가상 계산)", "소비전력 2kW · 하루 4시간 · 30일",
        "240", "kWh", "2kW × 4시간 × 30일",
        "실제 소비전력은 제품 표시를 확인하세요."),
    "92_온풍기_사용량별": bar_card(
        post_look(42), "같은 히터, 늘어나는 요금 (가상 계산)", "240kWh 추가 · 한전 주택용 저압 · 기본요금+전력량요금",
        [("원래 150kWh → 390kWh", "47,464원", 63), ("원래 350kWh → 590kWh", "74,817원", 100)],
        "기후환경·연료비조정요금, 부가세, 전력기금은 뺐습니다."),
    "93_온풍기_1시간": bar_card(
        post_look(42), "2kW 히터 1시간 전력량요금", "한전 주택용 저압 · 그 kWh가 들어가는 구간",
        [("200kWh 이하", "240원", 39), ("201~400kWh", "429.2원", 70), ("400kWh 초과", "614.6원", 100)],
        "400kWh를 넘긴 뒤에는 1단계의 약 2.6배입니다."),
    "94_고향사랑_공제율": bar_card(
        post_look(43), "고향사랑기부 세액공제율 (국세)", "조세특례제한법 제58조 · 2026년 1월 1일 이후 기부분",
        [("10만원 이하", "110분의 100", 100), ("10만원 초과 20만원 이하", "40%", 44), ("20만원 초과 2천만원 이하", "15%", 17)],
        "지방소득세는 따로 계산됩니다."),
    "95_고향사랑_20만원": hero_card(
        post_look(43), "20만원 기부하면 세액공제 (국세)", "10만원 × 110분의 100 + 10만원 × 40%",
        "130,909", "원", "90,909원 + 40,000원",
        "답례품은 매회 기부금액의 30% 이내, 최대 6만원입니다."),
    "96_주택청약_공제액": hero_card(
        post_look(44), "주택청약 최대 소득공제", "조세특례제한법 제87조 · 총급여 7천만원 이하 무주택 세대주·배우자",
        "120", "만원", "연 300만원 × 40%",
        "300만원보다 더 넣어도 공제는 120만원에서 멈춥니다."),
    "97_주택청약_세율별": bar_card(
        post_look(44), "120만원 공제로 줄어드는 세금 (국세)", "내 과세표준 구간의 세율 × 120만원",
        [("6% 구간", "72,000원", 25), ("15% 구간", "180,000원", 63), ("24% 구간", "288,000원", 100)],
        "지방소득세는 따로 계산됩니다."),
    "98_주택청약_순서": timeline_card(
        post_look(44), "주택청약 소득공제 받는 순서", "조세특례제한법 제87조",
        [("12월 31일까지", "올해 납입", "연 300만원 한도"), ("다음 해 2월 말", "무주택확인서", "청약통장 은행에 제출"),
         ("연말정산", "소득공제 반영", "40% 공제")],
        "그해 중간에 해지하면 그해 납입분은 빠집니다(당첨 등 예외)."),
    "99_성과급_원천징수": timeline_card(
        post_look(45), "성과급 달 원천징수 순서", "소득세법 제136조 · 지급대상기간이 없는 성과급",
        [("1", "기간 정하기", "1월부터 지급한 달까지"), ("2", "월평균에 얹기", "성과급 ÷ 월수 + 월평균 급여"),
         ("3", "간이세액표 × 월수", "높은 칸이 적용된다"), ("4", "이미 낸 세금 빼기", "남은 금액을 성과급 달에 뗀다")],
        "최종 세금은 연말정산에서 1년 치로 다시 맞춥니다."),
    # 2026-11-20 수정: 처음엔 '6%·15%·24% 구간 × 950만원'을 '늘어나는 소득세'로 그렸다 — 가정과 맞지 않는 행(6%·24%)과
    # 산출세액을 최종 세금처럼 부른 오류. 값은 content/naver/_calc/45.json(tax_calc.year_tax)에서만 가져온다
    "100_성과급_구간별": bar_card(
        post_look(45), "결정세액 전후 (국세, 가상 계산)", "총급여 5천만원 + 성과급 1,000만원 · 다른 공제·세액공제 그대로",
        [("성과급 전", "258만원", 64), ("성과급 후", "400.5만원", 100)],
        "지방소득세·4대 보험료 제외. 실수령액이 아닙니다."),
    "101_부모님_중복_순서": timeline_card(
        post_look(46), "형제가 둘 다 올렸을 때 정하는 순서", "소득세법 시행령 제106조",
        [("1", "신고서에 적은 사람", "형제 중 1명만 적는 것이 원칙"), ("2", "둘 다 적었다면", "직전 연도에 공제받은 사람"),
         ("3", "직전 연도 기록이 없으면", "종합소득금액이 가장 많은 사람")],
        "경로우대 추가공제도 기본공제를 받는 사람이 받습니다."),
    "102_부모님_따라가는_공제": checklist_card(
        post_look(46), "부모님을 올린 사람에게 같이 가는 것", "국세청 2026.1.23 안내 · 소득세법 제50·51조",
        [("기본공제 150만원", "부모님 1명당"), ("경로우대 100만원", "70세 이상일 때"),
         ("부모님 명의 카드 사용액", "소득 요건을 채울 때"), ("부모님 의료비", "다른 형제는 넣을 수 없음")],
        "의료비를 동생이 냈어도 형이 기본공제를 받으면 동생은 공제받지 못합니다."),
    "103_용돈_쓰임별": checklist_card(
        post_look(47), "부모님 용돈, 쓰임에 따라 갈립니다", "상속세 및 증여세법 제46조 · 시행령 제35조 제4항",
        [("식비·교통비로 바로 씀", "비과세 생활비"), ("학원비·등록금 직접 냄", "비과세 교육비"),
         ("모아서 예금·적금", "증여재산"), ("주식·부동산 매입", "증여재산")],
        "비과세는 해당 용도에 직접 지출한 것만입니다."),
    "104_증여공제_10년": hero_card(
        post_look(47), "부모님께 받은 돈, 10년 공제 한도", "상속세 및 증여세법 제53조 · 성인 자녀",
        "5천", "만원", "엄마·아빠가 준 돈은 10년간 합칩니다(제47조). 미성년 자녀는 2천만원",
        "공제를 넘는 증여는 받은 달 말일부터 3개월 안에 신고합니다."),
    "106_외출모드_기종별": checklist_card(
        post_look(48), "외출 버튼, 설명서마다 동작이 다릅니다", "각 회사 사용설명서 원문 · 2026년 11월 확인",
        [("나비엔 NCB354", "온수 기능과 동절기 동파 방지 기능만 작동"),
         ("린나이 RCX900N·RM550", "4시간 간격으로 최소 난방을 반복"),
         ("우리 집 보일러", "온도조절기 모델명으로 설명서의 '외출' 쪽 확인")],
        "같은 회사 제품도 모델마다 설명이 다를 수 있습니다."),
    "107_외출_기간별": timeline_card(
        post_look(48), "집 비우는 기간별로 확인할 것", "정책브리핑 · 나비엔·린나이 사용설명서",
        [("출근·등교", "끄지 말고 2~3도 낮추거나 외출", "정책브리핑 난방비 Q&A"),
         ("겨울철 2~3일", "전원 플러그·각방밸브·가스 중간밸브 유지", "동파 방지 기능은 전기로 작동합니다"),
         ("오래 사용 안 함", "물 빼기는 고객센터에 문의", "다시 켤 때는 물을 다시 채웁니다")],
        "기간을 나누는 기준은 기종과 집 조건에 따라 다릅니다."),
    "108_IRP_개설대상": checklist_card(
        post_look(49), "IRP를 열 수 있는 사람", "근로자퇴직급여 보장법 제24조 · 시행령 제17조",
        [("퇴직연금 가입 근로자", "자기 부담으로 추가 설정"),
         ("퇴직금 일시금을 받은 사람", "퇴직급여 수령자"),
         ("자영업자 · 공무원 · 군인", "시행령이 정한 노후소득 확보 대상"),
         ("퇴직금제도 근로자 · 1년 미만 근로자", "4주 평균 주 15시간 미만 근로자 포함")],
        "금융회사 개설 화면의 가입 자격과 함께 확인하세요."),
    "109_IRP_공제대상": bar_card(
        post_look(49), "같은 IRP 안에서도 공제되는 돈은 따로 (가상 예시)", "소득세법 제59조의3 · 총급여 5,500만원 이하 15%(국세)",
        [("퇴직금 이전액 2,000만원", "공제 0원", 2), ("본인 납입 300만원", "공제 45만원", 100)],
        "퇴직금이 옮겨 온 돈은 과세가 미뤄진 돈이라 공제 대상이 아닙니다."),
    "110_IRP_12월순서": timeline_card(
        post_look(49), "12월에 IRP를 여는 순서", "근로자퇴직급여 보장법 · 소득세법 제59조의3",
        [("먼저", "개설 대상인지 확인", "퇴직연금 가입 근로자·자영업자·공무원 등"),
         ("다음", "올해 연금저축 납입액 확인", "합산 한도 900만원에서 뺍니다"),
         ("마지막", "남은 한도 안에서 IRP 납입", "금융회사 연말 처리 마감 시각 확인")],
        "12월 31일까지 넣은 돈이 올해 공제 대상입니다."),
    "111_퇴직금_두조건": checklist_card(
        post_look(50), "퇴직금, 두 조건을 함께 봅니다", "퇴직급여법 제3조·제4조",
        [("계속근로기간 1년 이상", "1년 미만은 법정 퇴직금 대상이 아님"),
         ("4주 평균 주 15시간 이상", "회사와 정한 소정근로시간 기준"),
         ("알바·수습·계약직도 같은 기준", "이름이 아니라 근로자인지를 봄")],
        "회사 규정이나 계약에 더 주는 내용이 있는지도 확인하세요."),
    "112_퇴직금_하루차이": timeline_card(
        post_look(50), "하루가 가르는 법정 퇴직금 (가상 예시)", "2025년 12월 1일 입사 · 주 15시간 이상",
        [("11월 29일까지 근무", "364일, 대상 아님", "1년에서 하루가 모자랍니다"),
         ("11월 30일까지 근무", "365일, 퇴직금 대상", "1년을 채웠습니다"),
         ("30일까지 일했다면", "퇴직일은 12월 1일", "계산기에는 마지막 근무일의 다음 날을 넣습니다")],
        "근무를 쉬었거나 회사가 바뀐 기간이 있으면 다를 수 있습니다."),
    "113_퇴직금_통상임금": bar_card(
        post_look(50), "월급 300만원, 1년 일한 퇴직금 (가상 계산)", "30일분 · 월 209시간 · 상여금·연차수당 없음",
        [("평균임금만 쓰면", "약 297만원", 86), ("통상임금이 더 크면", "약 344만원", 100)],
        "이 사례는 더 큰 통상임금이 기준입니다. 세금을 떼기 전 금액입니다."),
}

# 34번(14편)부터는 글 색 + 글자 1.5배다. ACCENT를 습관대로 쓰면 작은 글자·다른 색 카드가 조용히 나온다.
# 번호는 `_` 앞 전체로 읽는다 — k[:2]로 읽어 100번 카드가 '10'으로 읽혀 검사에서 빠졌다(2026-11-20)
_old_look = [k for k in CARDS if int(k.split("_")[0]) >= 34 and f"zoom:{CARD_ZOOM}" not in CARDS[k]]
assert int("100_x".split("_")[0]) == 100
assert not _old_look, f"post_look(편 번호)를 쓰지 않은 카드: {_old_look}"


def find_overflow(page) -> list:
    """글자가 칸을 넘쳤는지 본다.

    2026-09 실업급여 막대 도식에서 라벨이 두 줄로 넘쳐 깨진 적이 있다. PNG는 정상적으로
    생성되므로 사람이 열어보지 않으면 모른다. 줄바꿈이 허용된 요소(.foot, .sub, .seg)는 뺀다.
    """
    return page.evaluate("""
        () => {
            const out = [];
            const card = document.querySelector('.card');
            // 칸보다 긴 글자는 .card를 가로로 밀어낸다 (.card 폭은 고정)
            if (card && card.scrollWidth > card.clientWidth + 1) {
                out.push(`가로 넘침 ${card.scrollWidth}px > ${card.clientWidth}px`);
            }
            // overflow:hidden 칸(.bar 등)에서는 넘친 글자가 그냥 잘려나간다.
            // scrollHeight로는 위아래로 삐져나간 경우를 못 잡아서 실제 좌표를 비교한다.
            document.querySelectorAll('.card *').forEach(box => {
                if (getComputedStyle(box).overflow === 'visible') return;
                const b = box.getBoundingClientRect();
                // 잘려나가는 것은 대개 태그 없는 텍스트 노드라 Range로 재야 잡힌다
                const walk = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
                const range = document.createRange();
                let node;
                while ((node = walk.nextNode())) {
                    if (!node.textContent.trim()) continue;
                    range.selectNodeContents(node);
                    const r = range.getBoundingClientRect();
                    if (r.height === 0) continue;
                    if (r.top < b.top - 1 || r.bottom > b.bottom + 1 ||
                        r.left < b.left - 1 || r.right > b.right + 1) {
                        out.push('잘림: ' + node.textContent.trim().slice(0, 24));
                    }
                }
            });
            return out;
        }
    """)


def shoot_cards(page, cards=None, out=None) -> list:
    broken = []
    cards, out = cards or CARDS, out or OUT
    for name, html in cards.items():
        page.set_viewport_size({"width": W, "height": 700})
        page.set_content(html)
        page.wait_for_timeout(400)
        over = find_overflow(page)
        el = page.query_selector(".card")
        el.screenshot(path=str(out / f"{name}.png"))
        if over:
            broken.append((name, over))
            print("  카드:", name, "⚠ 글자 넘침:", " / ".join(over))
        else:
            print("  카드:", name)
    return broken


def shoot_calc(page, js_file: str, container_id: str, fills: list, out_name: str):
    """계산기를 빈 페이지에 띄워 위젯만 캡처한다(티스토리 UI 없이 깨끗하게)."""
    js = (CALC_DIR / js_file).read_text(encoding="utf-8")
    page.set_viewport_size({"width": W, "height": 900})
    page.set_content(
        f"<style>body{{font-family:{FONT};background:#fff;padding:14px;}}</style>"
        f"<div id='{container_id}'></div>"
    )
    page.add_script_tag(content=js)
    page.wait_for_timeout(500)
    for sel, val, kind in fills:
        if kind == "fill":
            page.fill(sel, val)
            page.dispatch_event(sel, "input")
        else:
            page.select_option(sel, val)
        page.wait_for_timeout(200)
    page.wait_for_timeout(400)
    page.query_selector(f"#{container_id}").screenshot(path=str(OUT / out_name))
    print("  계산기:", out_name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        page = b.new_page(device_scale_factor=2)  # 선명하게

        broken = shoot_cards(page)

        shoot_calc(page, "deposit.js", "jg-calc-deposit",
                   [("#jg-amt", "10000000", "fill"), ("#jg-rate", "3.5", "fill"),
                    ("#jg-months", "12", "fill")],
                   "05_예금계산기_1000만원.png")

        shoot_calc(page, "unemployment.js", "jg-calc-unemp",
                   [("#jg-pay", "3000000", "fill"), ("#jg-term", "2", "select")],
                   "06_실업급여계산기_월300만원.png")

        shoot_calc(page, "unemployment.js", "jg-calc-unemp",
                   [("#jg-pay", "5000000", "fill"), ("#jg-term", "4", "select")],
                   "07_실업급여계산기_월500만원.png")

        b.close()
    print(f"\n완료: {OUT}")


# 새 형태 4종의 견본. 발행용이 아니라 모양을 확인하는 용도라 _workspace에 만든다.
SAMPLES = {
    "견본_큰숫자": hero_card(ACCENT["실업급여"], "실업인정일을 놓쳤다면", "고용노동부 고객상담센터 안내 기준",
                        "14", "일 이내", "실업인정일 다음 날부터 세고, 고용센터에 직접 출석해야 합니다.",
                        "착오로 날짜를 잊은 경우의 변경은 수급기간 중 1회만 인정됩니다."),
    "견본_막대비교": bar_card(ACCENT["실업급여"], "가입기간이 길수록 받는 일수가 늘어납니다", "50세 미만 · 고용보험법 별표 1",
                        [("1년 미만", "120일", 44), ("1~3년", "150일", 56), ("3~5년", "180일", 67),
                         ("5~10년", "210일", 78), ("10년 이상", "240일", 89)],
                        "막대 길이는 최대 270일(50세 이상·10년 이상) 대비 비율입니다."),
    "견본_타임라인": timeline_card(ACCENT["근로장려금"], "기한후 신청부터 입금까지", "신청한 달의 말일부터 4개월 이내",
                            [("~11월 30일", "기한후 신청 마감", "12월 1일부터는 접수 자체가 닫힙니다"),
                             ("신청 후", "세무서 개별 심사", "정기신청처럼 일괄 지급되지 않습니다"),
                             ("10월 신청 → 2027년 2월 말", "입금", "11월 신청이면 2027년 3월 말까지")],
                            "지급액은 정기신청보다 10% 적습니다."),
    "견본_체크리스트": checklist_card(ACCENT["실업급여"], "출국 전에 확인할 것", "실업급여 받는 중 해외여행",
                              [("여행 기간에 실업인정일이 들어 있는가", "겹치지 않으면 따로 할 일이 없습니다"),
                               ("겹친다면 고용센터에 날짜 변경을 문의했는가", "개인 여행이 변경 사유가 되는지는 고용센터가 판단합니다"),
                               ("그 기간의 구직활동을 채웠는가", "못 채우면 그 회차는 인정받지 못합니다"),
                               ("해외에서 접속해 신청하지 않기로 했는가", "해외에서 인터넷으로 신청하면 부정수급입니다")],
                              "실업인정일 당일에는 국내에서 본인이 직접 신청해야 합니다."),
}


def find_cover(num: str):
    """표지 원본은 편마다 하나여야 한다. 15편에서 card용 cover_15.jpg가 남아 있어 AI 그림 cover_15.png 대신 사진을 집을 뻔했다."""
    ws = Path(__file__).parent / "_workspace" / "naver"
    found = [p for ext in ("jpg", "jpeg", "png", "webp") for p in ws.glob(f"cover_{num}.{ext}")]
    if len(found) > 1:
        raise SystemExit(f"표지 원본이 {len(found)}개다 — 쓸 것 하나만 남기고 이름을 바꾸세요: {', '.join(p.name for p in found)}")
    return found[0] if found else None


def unreferenced(names) -> list:
    """원고 어디에도 `이름.png`가 없는 카드. 17편에서 40번 카드를 만들어 놓고 원고에 자리를 안 만들었다(2026-10-16)."""
    text = "".join(p.read_text(encoding="utf-8") for p in (Path(__file__).parent / "content" / "naver").glob("[0-9][0-9]_*.md"))
    return [n for n in names if f"{n}.png" not in text]


def published_cards(names, ledger=None) -> list:
    """이미 발행된 글(장부 LIVE)이 쓰는 카드. `--card 경정청구_`가 35편 카드를 만들면서 28편(발행)의 61번까지 다시 그렸다(2026-11-06)."""
    from pipeline import LEDGER, LEDGER_COLS, LIVE, read_csv
    live = {r["post"] for r in (ledger if ledger is not None else read_csv(LEDGER, LEDGER_COLS)) if r["status"] in LIVE or r.get("published")}
    texts = {p.name[:2]: p.read_text(encoding="utf-8") for p in (Path(__file__).parent / "content" / "naver").glob("[0-9][0-9]_*.md")}
    return [n for n in names if any(f"{n}.png" in t for k, t in texts.items() if k in live)]


def draft_md(num: str):
    drafts = list((Path(__file__).parent / "content" / "naver").glob(f"{num}_*.md"))
    return drafts[0].read_text(encoding="utf-8") if drafts else ""


def scene_md(num: str):
    md = draft_md(num)
    if memo_value(md, "썸네일 유형") != "scene" or not memo_value(md, "썸네일 장면") or not thumb_text(md):
        print(f"{num}편 작성 메모에 `- 썸네일 유형: scene`, `- 썸네일 장면:`, `- 썸네일 문구:` 줄이 모두 있어야 합니다")
        return None
    return md


def prompt_cmd(num: str) -> int:
    """scene 썸네일 프롬프트를 낸다(앱에서 손으로 만들 때). 장면·문구는 원고 작성 메모에서 읽는다."""
    md = scene_md(num)
    if not md:
        return 1
    print(scene_prompt(md, int(num)))
    print(f"\n→ 만든 그림을 _workspace/naver/cover_{num}.png로 저장하고 `--thumb {num}`")
    return 0


# 2026-10-14 모델 시험(NAVER_GUIDE 「썸네일 모델 결정」): 문구 3개 × 4장에서 두 줄이 모두 정확한 비율이 100%였고
# 1장 실측 비용이 후보 중 가장 낮았다(출력 토큰 × $30/1M). 가격이 바뀌면 GEN_COST만 고친다.
GEN_MODEL, GEN_QUALITY, GEN_N = "gpt-image-2.5-flare", "medium", 4
GEN_COST = 0.0132       # 달러, 1024×1024 medium 1장


def gen_cmd(num: str) -> int:
    """scene 썸네일 후보 GEN_N장을 만든다 → _workspace/naver/cover_NN_1~4.png. 고르는 것은 사람이 한다(글자 확인)."""
    import base64
    import os

    import requests
    from dotenv import load_dotenv
    md = scene_md(num)
    if not md:
        return 1
    load_dotenv(Path(__file__).parent / ".env")
    if not os.environ.get("OPENAI_API_KEY"):
        print(".env에 OPENAI_API_KEY가 없습니다")
        return 1
    # 폴더가 없으면 결제된 그림 4장을 받아 놓고 저장에서 터져 날렸다(2026-10-20, 새 작업폴더). 요청 전에 만든다.
    ws = Path(__file__).parent / "_workspace" / "naver"
    ws.mkdir(parents=True, exist_ok=True)
    print(f"{GEN_MODEL} {GEN_QUALITY} {GEN_N}장 생성 — 예상 비용 약 ${GEN_N * GEN_COST:.2f}")
    r = requests.post("https://api.openai.com/v1/images/generations",
                      headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                      json={"model": GEN_MODEL, "prompt": scene_prompt(md, int(num)), "size": "1024x1024",
                            "quality": GEN_QUALITY, "n": GEN_N}, timeout=300)
    if not r.ok:
        raise RuntimeError(f"OpenAI {r.status_code}: {r.text[:300]}")
    data = r.json().get("data") or []
    if not data:
        raise RuntimeError(f"OpenAI 응답에 이미지가 없다: {r.text[:300]}")
    for i, d in enumerate(data, 1):
        (ws / f"cover_{num}_{i}.png").write_bytes(base64.b64decode(d["b64_json"]))
        print(ws / f"cover_{num}_{i}.png")
    if len(data) < GEN_N:
        print(f"⚠ {GEN_N}장을 요청했는데 {len(data)}장만 왔다")
    tokens = r.json().get("usage", {}).get("output_tokens")
    if tokens:
        print(f"실제 비용 약 ${tokens * 30 / 1e6:.3f}")
    print(f"\n→ 그림 속 글자가 `{' / '.join(thumb_text(md))}`와 같은 것을 골라 cover_{num}.png로 복사한 뒤 `--thumb {num}`")
    return 0


def post_is_live(num: str, ledger=None) -> bool:
    """장부에서 발행된(LIVE) 글인가. 발행 글의 대표사진을 다시 그리면 라이브 이미지와 저장소 파일이 어긋난다."""
    from pipeline import LEDGER, LEDGER_COLS, LIVE, num_of, read_csv
    return any(num_of(r["post"]) == int(num) and (r["status"] in LIVE or r.get("published"))     # 상태 기록 전이어도 sync가 발행 시각을 채운다
               for r in (ledger if ledger is not None else read_csv(LEDGER, LEDGER_COLS)))


def canva_made(num: str, manifests: Path = None) -> bool:
    """대표사진이 Canva로 만들어졌나(manifest `renderer: "canva"`). 코드 렌더러가 덮어쓰면 안 된다."""
    p = (manifests or Path(__file__).parent / "content" / "naver" / "_thumb_manifests") / f"{num}.yaml"
    return p.exists() and re.search(r'^renderer: "canva"', p.read_text(encoding="utf-8"), re.M) is not None


def thumb_cmd(num: str) -> int:
    if canva_made(num) and "--force" not in sys.argv:
        # 46편: 돼지 판(headline_v2)을 습관대로 돌렸다가 사용자 지적으로 Canva 대표사진으로 바꿨다(2026-11-21).
        # 다시 --thumb을 돌리면 Canva 판이 돼지 판으로 조용히 덮어써진다
        print(f"{num}편 대표사진은 Canva로 만들었다(_thumb_manifests/{num}.yaml). 코드 판으로 바꿀 때만 --force")
        return 1
    if post_is_live(num) and "--force" not in sys.argv:
        # 회귀 확인으로 `--thumb 31`을 돌렸다가 발행된 31편 대표사진이 지금 판(headline_v2)으로 덮어써졌다(2026-11-09)
        print(f"{num}편은 발행된 글이라 대표사진을 다시 그리지 않는다(라이브 이미지와 어긋난다). 고칠 때만 --force")
        return 1
    md = draft_md(num)
    text, kind = thumb_text(md), memo_value(md, "썸네일 유형")
    if int(num) >= V2_FROM and kind in V2_THUMBS + ("scene",):
        return info_thumb_cmd(num, md, kind)
    photo = find_cover(num)
    if not text:
        print(f"{num}편 원고 작성 메모에 `- 썸네일 문구: 윗줄 | 아랫줄` 줄이 없습니다")
        return 1
    if not photo:
        print(f"{'Gemini 그림' if kind == 'scene' else '고른 대표 사진'}을 _workspace/naver/cover_{num}.jpg (또는 png·webp)로 저장한 뒤 다시 실행하세요")
        return 1
    out = OUT / f"{num}_썸네일.png"
    preview = Path(__file__).parent / "_workspace" / "naver" / f"{num}_썸네일_가로크롭.png"
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        page = b.new_page(device_scale_factor=2)
        if kind == "scene":
            shoot_thumb_scene(page, photo, out)
            ok = True
            print(f"  그림 속 글자가 문구와 같은지 눈으로 확인하세요: {' / '.join(text)}")
        elif kind == "card":
            big, _, label = (memo_value(md, "썸네일 강조 숫자") or "").partition("|")
            ok = shoot_thumb_card(page, photo, *(t.replace("/", " ") for t in text), big.strip(), label.strip(), out)
        else:       # 14편까지: 사진 + 아래 띠
            ok = shoot_thumb(page, photo, *text, out, crop_preview=preview)
            print(f"가로로 잘렸을 때: {preview}")
        b.close()
    print(out)
    return 0 if ok else 1


if __name__ == "__main__":
    if "--samples" in sys.argv:
        dest = Path(__file__).parent / "_workspace" / "naver" / "card_samples"
        dest.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw:
            b = pw.chromium.launch(headless=True)
            page = b.new_page(device_scale_factor=2)
            bad = shoot_cards(page, SAMPLES, dest)
            photo = next(iter(sorted((Path(__file__).parent / "_workspace" / "naver").glob("cover_*.jpg"))), None)
            if photo:       # card 썸네일 견본 — 글자가 카드에 다 들어가야 한다
                bad += [] if shoot_thumb_card(page, photo, "국민연금 일찍 받으면", "6% 줄 수 있어요", "6%",
                                              "1년당 감액", dest / "썸네일_card.png") else ["썸네일_card"]
            else:
                print("  ⚠ _workspace/naver/cover_*.jpg가 없어 card 썸네일 견본을 건너뜀")
            b.close()
        print(dest)
        sys.exit(1 if bad else 0)
    elif "--gen" in sys.argv:
        sys.exit(gen_cmd(sys.argv[sys.argv.index("--gen") + 1]))
    elif "--prompt" in sys.argv:
        sys.exit(prompt_cmd(sys.argv[sys.argv.index("--prompt") + 1]))
    elif "--thumb-samples" in sys.argv:
        sys.exit(thumb_samples_cmd())
    elif "--thumb" in sys.argv:
        sys.exit(thumb_cmd(sys.argv[sys.argv.index("--thumb") + 1]))
    elif "--selftest" in sys.argv:
        canva_selftest()
    elif "--canva-data" in sys.argv:
        import json
        try:
            print(json.dumps(canva_data(int(sys.argv[sys.argv.index("--canva-data") + 1])), ensure_ascii=False, indent=1))
        except ValueError as e:
            sys.exit(f"카드를 템플릿에 못 맞춤: {e}")
    elif "--card" in sys.argv:      # 이름 일부로 골라 그 카드만 다시 만든다
        key = sys.argv[sys.argv.index("--card") + 1]
        picked = {k: v for k, v in CARDS.items() if key in k}
        if not picked:
            sys.exit(f"'{key}'가 들어간 카드가 없습니다")
        locked = [] if "--force" in sys.argv else published_cards(picked)
        for n in locked:      # 발행 글의 카드는 다시 그리면 라이브 이미지와 파일이 어긋난다. 고칠 때만 --force
            print(f"  건너뜀: {n} — 발행된 글이 쓰는 카드다(다시 그리려면 --force)")
        picked = {k: v for k, v in picked.items() if k not in locked}
        with sync_playwright() as pw:
            b = pw.chromium.launch(headless=True)
            bad = shoot_cards(b.new_page(device_scale_factor=2), picked)
            b.close()
        missing = unreferenced(picked)
        for n in missing:
            print(f"  ⚠ {n}.png — 어느 원고에도 [이미지] 자리가 없다. 원고에 넣거나 카드를 지운다")
        sys.exit(1 if bad or missing else 0)
    elif len(sys.argv) > 1:
        # 인자 없이 돌리면 카드 전체를 다시 만든다. `--help`를 쳤다가 발행된 카드까지 전부 다시 그려졌다(2026-10-13).
        sys.exit("사용법: make_naver_images.py [--card 이름 | --canva-data NN | --gen NN | --thumb NN | --prompt NN | --samples | --selftest]  (인자 없음 = 전체 재생성)")
    else:
        main()
