"""briefings/ 폴더의 HTML 파일을 읽어 index.html을 다시 만듭니다.

파일명 규칙: YYYY-MM-DD_author_topic.html
  예) 2026-12-02_marik_endometrial-cancer.html
새 저자가 생기면 아래 AUTHORS에 한 줄만 추가하세요 (없으면 파일명의 slug가
그대로 표시됩니다).
각 HTML의 <head>에 아래 두 줄이 있으면 목차에 한 줄 요약과 키워드 태그가
표시됩니다:
  <meta name="description" content="한 줄 요약">
  <meta name="keywords" content="키워드1, 키워드2, 키워드3">

인덱스 구조 (5개 섹션):
  1. 주제 관계 지도 — Novak 개념도. NODES/EDGES/NODE_INFO는 아래 템플릿에
     고정돼 있습니다. 새 주제·연결은 원문 근거를 확인한 뒤 손으로 추가하고,
     나중에 topics.json 같은 별도 데이터 파일로 분리할 수 있습니다.
  2. 브리핑 목록 최신순 — 이 스크립트가 재생성합니다. JS의 BRIEFINGS 배열도
     함께 만듭니다 (지도 필터·최신순 카드가 이 배열을 씁니다).
  3. 암종별 — 템플릿에 고정. 암종이 새로 나오면 템플릿에 손으로 한 줄 추가.
  4. 저자별 — 이 스크립트가 재생성합니다.
  5. 근거 수준 안내 — 템플릿에 고정.

새 브리핑을 추가할 때:
  - CURATED에 파일명으로 배지(근거 수준)와 주제(topics) 한 줄을 추가하세요.
    없으면 배지는 "분류 필요", 주제는 빈 목록이 됩니다 (지도 필터에서 제외).
  - AUTHORS에 없는 새 저자면 AUTHORS와 AUTHOR_NOTES에 한 줄씩 추가하세요.

실행: python build_index.py
"""
import html
import json
import re
from collections import defaultdict
from pathlib import Path

AUTHORS = {
    "marik": "Dr. Paul Marik",
    "ben-fen": "Ben Fen",
    "mclelland": "Jane McLelland",
    "hope": "Justus R. Hope",
    "kast": "Richard E. Kast",
    "park": "Wungki Park",
    "lintern": "Mark Lintern",
    "cordos": "Cordos 외",
}

AUTHOR_NOTES = {
    "marik": "Cancer &amp; Metabolic Healing Playbook. 표준 치료를 먼저 세우고, "
             "그 위에 대사 접근(Five-Axis)을 얹는 구조가 일관됩니다.",
    "hope": "용도 변경 약물 전문 Substack. ROOT10 예방 프로토콜을 같은 원문으로 "
            "쉽게 읽기와 심층 분석, 두 편으로 나눴습니다.",
    "mclelland": "대사 차단 접근으로 알려진 저자. Jacquie Beltrao 사례와 "
                 "페롭토시스 겹침 가설을 제시합니다.",
    "ben-fen": "Galleri 검사 경험과 펜벤다졸 사례를 전합니다. 사례 주인공의 "
              "기록을 확보하지 못했다고 글 스스로 밝힙니다.",
    "kast": "약물 재창출 조합 제안의 중심 인물. CUSP9(교모세포종 9약 조합)를 설계했고, "
             "PCAIR는 그 연장선에 있습니다.",
    "park": "MSK 췌장암 연구자. 다라손라십+항암화학요법 1/2상(RMC-GI-102)의 책임 연구자입니다.",
    "lintern": "세포 억제 이론(Cell Suppression Theory)을 제시한 저자. Marik의 비판에 답하며 "
               "진균·마이코바이옴 각도에서 암을 봅니다.",
    "cordos": "펜벤다졸 장기 급여 쥐 연구(Antioxidants 2026)의 연구팀. "
              "동물 실험이며 사람 데이터가 아닙니다.",
}

# 파일명 -> 근거 배지 [CSS 클래스, 표시 문구], 지도 주제 id 목록
# 배지: b-std 표준 치료 / b-sup 근거 있는 지지 / b-hyp 가설 단계 / b-case 단일 사례
CURATED = {
    "2026-11-26_marik_cervical-cancer.html": {
        "badge": ["b-std", "표준 치료"],
        "topics": ["cancer", "immuno", "support", "metabolic"]},
    "2026-11-28_marik_five-axis-cancer-guide.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["metabolic", "repurposed", "cancer"]},
    "2026-11-30_ben-fen_galleri-test-fenbendazole.html": {
        "badge": ["b-case", "단일 사례"],
        "topics": ["diag", "repurposed", "case", "cancer"]},
    "2026-11-30_marik_cimetidine-perioperative.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "periop", "cancer", "metabolic"]},
    "2026-12-02_hope_root10-daily-pills-community.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["prevention", "repurposed", "support"]},
    "2026-12-02_hope_root10-daily-pills-expert.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["prevention", "repurposed", "support"]},
    "2026-12-02_marik_endometrial-cancer.html": {
        "badge": ["b-std", "표준 치료"],
        "topics": ["cancer", "immuno", "metabolic", "diag"]},
    "2026-12-03_mclelland_olaparib-jacquie-case.html": {
        "badge": ["b-case", "단일 사례"],
        "topics": ["diag", "target", "repurposed", "case"]},
    "2026-11-17_kast_pcair-aprepitant-itraconazole.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "cancer"]},
    "2026-11-20_park_daraxonrasib-pancreatic.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["cancer", "target"]},
    "2026-11-26_lintern_germ-free-mice-fungi.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["cancer", "immuno"]},
    "2026-12-04_marik_prolonged-fasting.html": {
        "badge": ["b-case", "단일 사례"],
        "topics": ["metabolic", "support"]},
    "2026-12-05_marik_ovarian-cancer.html": {
        "badge": ["b-std", "표준 치료"],
        "topics": ["cancer", "immuno", "metabolic", "diag"]},
    "2026-12-06_marik_niclosamide-cancer.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "metabolic", "cancer"]},
    "2026-12-07_hope_dual-blockade.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "metabolic", "cancer"]},
    "2026-12-08_hope_dual-blockade-ivermectin.html": {
        "badge": ["b-case", "단일 사례"],
        "topics": ["repurposed", "metabolic", "case", "cancer"]},
    "2026-12-08_marik_nitazoxanide.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "metabolic", "cancer"]},
    "2026-12-08_cordos_fenbendazole-mouse-survival.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "support"]},
    "2026-12-10_marik_thyroid-cancer.html": {
        "badge": ["b-std", "표준 치료"],
        "topics": ["cancer", "metabolic", "repurposed"]},
    "2026-12-11_marik_liver-cancer.html": {
        "badge": ["b-std", "표준 치료"],
        "topics": ["cancer", "immuno", "metabolic"]},
    "2026-12-12_lintern_fungi-part4.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["cancer", "immuno"]},
    "2026-12-12_marik_petri-dish-to-patient.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "cancer"]},
    "2026-12-13_ben-fen_prostate-case.html": {
        "badge": ["b-case", "단일 사례"],
        "topics": ["repurposed", "case", "cancer"]},
    "2026-12-13_marik_aspirin-nsaid.html": {
        "badge": ["b-sup", "근거 있는 지지"],
        "topics": ["prevention", "repurposed", "cancer"]},
    "2026-12-15_ben-fen_ovarian-case.html": {
        "badge": ["b-case", "단일 사례"],
        "topics": ["repurposed", "case", "cancer"]},
    "2026-12-16_marik_itraconazole-cancer.html": {
        "badge": ["b-hyp", "가설 단계"],
        "topics": ["repurposed", "cancer"]},
}

ROOT = Path(__file__).parent
NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9-]+)_([a-z0-9-]+)\.html$")


def read_meta(path: Path) -> dict:
    t = path.read_text(encoding="utf-8")
    m = re.search(r"<title>(.*?)</title>", t, re.S)
    out = {"title": html.unescape(m.group(1)).strip() if m else path.stem}
    for key in ("description", "keywords"):
        m = re.search(rf'<meta name="{key}" content="([^"]*)"', t)
        out[key] = html.unescape(m.group(1)).strip() if m else ""
    return out


def main() -> None:
    items, skipped = [], []
    for p in sorted((ROOT / "briefings").glob("*.html")):
        m = NAME_RE.match(p.name)
        if not m:
            skipped.append(p.name)
            continue
        date, author, _ = m.groups()
        meta = read_meta(p)
        curated = CURATED.get(p.name, {"badge": ["b-sup", "분류 필요"], "topics": []})
        items.append({"date": date, "author": author, "file": p.name, **meta,
                      "badge": curated["badge"], "topics": curated["topics"]})

    items.sort(key=lambda x: x["date"], reverse=True)
    by_author = defaultdict(list)
    for it in items:
        by_author[it["author"]].append(it)

    # 지도·최신순 카드가 쓰는 JS 배열 (JSON은 그대로 JS 리터럴로 유효)
    js_items = [{
        "date": it["date"], "file": it["file"], "title": it["title"],
        "author": AUTHORS.get(it["author"], it["author"]),
        "desc": it["description"],
        "tags": [k.strip() for k in it["keywords"].split(",") if k.strip()],
        "badge": it["badge"], "topics": it["topics"],
    } for it in items]
    briefings_js = json.dumps(js_items, ensure_ascii=False, indent=1)

    authors = "\n".join(
        f'<div class="author"><h3>{html.escape(AUTHORS.get(a, a))} '
        f'<small>({len(v)}편)</small></h3>'
        + (f'<p style="color:var(--muted);margin:0 0 6px;font-size:.93rem">'
           f'{AUTHOR_NOTES[a]}</p>' if a in AUTHOR_NOTES else "")
        + "<ul>" + "\n".join(
            f'<li><a href="briefings/{it["file"]}">{html.escape(it["title"])}</a> '
            f'({it["date"]})</li>' for it in v) + "</ul></div>"
        for a, v in sorted(by_author.items(), key=lambda kv: kv[1][0]["date"], reverse=True)
    )

    page = (TEMPLATE
            .replace("__BRIEFINGS_JS__", briefings_js)
            .replace("__AUTHORS_HTML__", authors)
            .replace("__COUNT__", str(len(items))))
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print(f"index.html: {len(items)}개 브리핑")
    for s in skipped:
        print(f"  ! 파일명 규칙에 맞지 않아 제외: {s}")
    missing = [it["file"] for it in items if it["file"] not in CURATED]
    for f in missing:
        print(f"  ! CURATED에 없음 (배지 '분류 필요', 주제 없음): {f}")


TEMPLATE = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light">
<meta name="description" content="히포크라테스의 친구들 회원 브리핑 26편을 Novak식 주제 관계 지도, 최신순·암종별·저자별 목록, 근거 수준 안내로 나눈 인덱스">
<meta name="keywords" content="용도 변경 약물, Five-Axis, 면역치료, 자궁경부암, 자궁내막암, Galleri, 올라파립, ROOT10, 시메티딘, PCAIR">
<link rel="icon" href="data:,">
<title>회원 브리핑 | 히포크라테스의 친구들</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&family=Noto+Serif+KR:wght@700;900&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#ffffff; --surface:#ffffff; --surface2:#f3f4f6; --ink:#1f2933; --muted:#5b6b64; --line:#d9e2de;
  --teal:#0f766e; --teal-bg:#ccfbf1; --teal-ink:#134e4a;
  --amber:#b45309; --amber-bg:#fef3c7;
  --blue:#2563eb; --rose:#be123c; --rose-bg:#ffe4e6;
  --gap:#2563eb;
  --radius:14px;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:#ffffff;overflow-x:hidden;color:var(--ink);font-family:"Noto Sans KR",-apple-system,"Malgun Gothic",sans-serif;line-height:1.65}
a{color:var(--teal);text-decoration:none} a:hover{text-decoration:underline}
.wrap{max-width:1060px;margin:0 auto;padding:28px 18px 56px}
h1{font-family:"Noto Serif KR",serif;font-size:2rem;line-height:1.25;margin:0 0 6px}
.sub{color:var(--muted);margin:0 0 14px}
.note{background:#fffbeb;border-left:4px solid #f0b429;padding:10px 14px;font-size:.92rem;border-radius:0 8px 8px 0;color:#451a03}
nav.toc{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 8px}
nav.toc a{background:#ffffff;border:1px solid var(--line);border-radius:999px;padding:12px 16px;min-height:44px;display:inline-flex;align-items:center;font-size:.9rem;color:var(--ink);font-weight:700}
section{margin-top:38px}
h2{font-family:"Noto Serif KR",serif;font-size:1.45rem;margin:0 0 6px;border-bottom:2px solid var(--ink);padding-bottom:8px}
h2 .no{color:var(--teal)}
.lead{color:var(--muted);margin:8px 0 16px;font-size:.96rem}
.map-box{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:10px 6px 4px;overflow:hidden}
svg{width:100%;height:auto;display:block}
.node{cursor:pointer}
.node circle{fill:var(--surface2);stroke:var(--line);stroke-width:1.5;transition:.15s}
.node text{fill:var(--ink);font-weight:800;text-anchor:middle;pointer-events:none}
.node .subt{font-weight:500;fill:var(--muted)}
.node.hub circle{fill:var(--teal);stroke:var(--teal)}
.node.hub text{fill:#fff}.node.hub .subt{fill:#ccfbf1}
.node.selected circle{stroke:var(--teal);stroke-width:3.5}
.node.dim,.edge.dim,.elabel.dim{opacity:.18}
.edge{cursor:pointer}
.edge line{stroke:#94a8a1;stroke-width:2}
.edge.weak line{stroke-dasharray:5 5;stroke:#9aa8a3}
.edge.gap line{stroke:var(--gap);stroke-dasharray:6 5;stroke-width:2}
.edge.selected line{stroke:var(--teal);stroke-width:3.5}
.elabel{cursor:pointer}
.elabel rect{fill:var(--surface);stroke:var(--line)}
.elabel text{fill:var(--ink);text-anchor:middle;font-size:13px;font-weight:700}
.elabel.gap text{fill:var(--blue)}
.legend{display:flex;flex-wrap:wrap;gap:14px;padding:10px 12px 14px;font-size:.85rem;color:var(--muted)}
.legend b{color:var(--ink)}
.ln{display:inline-block;width:28px;height:0;vertical-align:middle;margin-right:6px}
.ln.s{border-top:3px solid #94a8a1}.ln.w{border-top:3px dashed #9aa8a3}.ln.g{border-top:3px dashed var(--gap)}
.tier{font-size:13px;fill:var(--muted);font-weight:700;letter-spacing:.08em}
.info-panel{margin-top:12px;background:var(--surface2);border:1px solid var(--line);border-radius:12px;padding:14px 16px;min-height:86px}
.info-panel h3{margin:0 0 4px;font-size:1.05rem}
.info-panel p{margin:0;color:var(--muted);font-size:.93rem}
.info-panel .src{margin-top:8px;font-size:.83rem;color:var(--ink)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.chip{border:1px solid var(--line);background:#ffffff;color:var(--ink);border-radius:999px;padding:12px 16px;min-height:44px;font:inherit;font-size:.88rem;font-weight:700;cursor:pointer}
.chip.on{background:var(--teal);color:#fff;border-color:var(--teal)}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(max-width:680px){.cards{grid-template-columns:1fr} h1{font-size:1.6rem}}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:16px}
.card time{color:var(--muted);font-variant-numeric:tabular-nums;font-size:.85rem}
.card h3{margin:4px 0 6px;font-size:1.02rem;line-height:1.45}
.card p{margin:0;color:var(--muted);font-size:.92rem}
.who{color:var(--muted);font-size:.88rem}
.tags{margin-top:10px;display:flex;flex-wrap:wrap;gap:5px}
.tag{background:var(--surface2);border-radius:999px;padding:2px 9px;font-size:.78rem;color:var(--ink)}
.badge{display:inline-block;border-radius:999px;padding:2px 9px;font-size:.76rem;font-weight:800;margin-left:6px;vertical-align:2px}
.b-std{background:var(--teal-bg);color:var(--teal-ink)} .b-sup{background:#dbeafe;color:#1e40af} .b-hyp{background:var(--amber-bg);color:var(--amber)} .b-case{background:var(--rose-bg);color:var(--rose)}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
@media(max-width:820px){.grid3{grid-template-columns:1fr}}
.cancer{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:16px}
.cancer h3{margin:0 0 4px;font-size:1.05rem}.cancer p{margin:0 0 8px;color:var(--muted);font-size:.9rem}.cancer ul{margin:0;padding-left:18px;font-size:.92rem}
.author{margin-bottom:18px}.author h3{margin:0 0 8px;font-size:1.05rem}.author h3 small{color:var(--muted)}
table{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:.93rem}
th,td{padding:12px 14px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{background:var(--surface2)}
tr:last-child td{border-bottom:none}
@media(max-width:680px){ table,thead,tbody,tr,th,td{display:block} thead{display:none} td{border-bottom:none;padding:6px 14px} tr{border-bottom:1px solid var(--line);padding:8px 0} }
footer{margin-top:44px;color:var(--muted);font-size:.85rem;border-top:1px solid var(--line);padding-top:16px}
.map-box{background:#ffffff;border:1px solid #e5e7eb}
.map-simple .edge.weak,.map-simple .edge.gap,.map-simple .elabel.weak,.map-simple .elabel.gap{display:none}
.detail-toggle{display:inline-flex;align-items:center;min-height:44px;padding:12px 18px;margin-top:12px;border-radius:999px;border:1px solid #d9e2de;background:#ffffff;color:#1f2933;font:inherit;font-size:.92rem;font-weight:700;cursor:pointer}
@media(max-width:680px){.wrap{padding:20px 14px 48px} h1{font-size:1.6rem} .elabel text{font-size:13px} .map-box{padding:8px 2px 2px}}
.hidden-card{display:none !important}
</style>
</head>
<body>
<!--
  재생성 규칙: 이 파일은 build_index.py가 만듭니다.
  섹션 2(최신순)·섹션 4(저자별)와 지도 아래 JS의 BRIEFINGS 배열은
  briefings/*.html을 읽어 다시 만듭니다. 섹션 1(지도)·3(암종별)·5(근거 수준)
  와 지도 데이터(NODES/EDGES/NODE_INFO)는 이 템플릿에 고정돼 있습니다.
  새 브리핑이 오면 build_index.py의 CURATED에 배지·주제를 한 줄 추가하고,
  암종이 새로 나오면 섹션 3에 손으로 한 줄 추가하세요.
  지도 데이터는 나중에 topics.json 같은 별도 파일로 분리할 수 있습니다.
-->
<div class="wrap">

  <h1>회원 브리핑</h1>
  <p class="sub">히포크라테스의 친구들 — 해외 소식을 3분 분량으로 정리합니다 · 전체 __COUNT__편</p>
  <p class="note">교육·정보 목적의 요약이며 의학적 조언이 아닙니다. 치료 결정은 반드시 담당 의료진과 상의하세요. 특히 ‘가설 단계’로 표시된 내용은 임상시험으로 입증된 치료가 아닙니다.</p>

  <nav class="toc" aria-label="섹션 바로가기">
    <a href="#map">1. 주제 관계 지도</a><a href="#latest">2. 최신순</a><a href="#cancer">3. 암종별</a><a href="#authors">4. 저자별</a><a href="#evidence">5. 근거 수준 안내</a>
  </nav>

  <!-- 1. 주제 관계 지도 -->
  <section id="map">
    <h2><span class="no">1.</span> 주제 관계 지도</h2>
    <p class="lead">Novak 개념도 방식입니다. 위는 치료·예방의 목표, 중간은 기전과 전략, 아래는 적용 방식과 근거의 형태입니다. 선마다 <strong>왜 이어지는지(라벨)</strong>를 붙였고, 주제나 선을 누르면 근거가 된 브리핑이 아래에 뜹니다. 실선은 본문에 명시된 연결, 회색 점선은 근거가 약한 연결, <span style="color:var(--blue);font-weight:700">파란 점선은 아직 브리핑에 없지만 있으면 좋을 빈틈 후보</span>입니다. 확인되지 않은 연결(예: 항암제 내성 ↔ 용도 변경 약물)은 그리지 않았습니다 — 이 커뮤니티 26편에도 ‘내성’ 자체를 주제로 한 브리핑이 없습니다.</p>
    <div class="map-box map-simple" id="mapBox">
      <svg id="graph" viewBox="0 0 1000 640" role="img" aria-label="26편 브리핑의 주제 관계 지도"></svg>
      <div class="legend">
        <span><span class="ln s"></span><b>실선</b> 본문에 명시</span>
        <span><span class="ln w"></span><b>회색 점선</b> 근거 약함 · 가설</span>
        <span><span class="ln g"></span><b>파란 점선</b> 빈틈 후보 (InfraNodus식 gap)</span>
        <span><b>큰 원</b> 여러 브리핑을 잇는 허브 주제</span>
        <span>기본 보기에는 실선만 보입니다. 점선은 “자세히 보기”를 눌러야 나옵니다.</span>
      </div>
    </div>
    <button type="button" class="detail-toggle" id="detailToggle" aria-expanded="false">자세히 보기 — 근거 약함·빈틈 후보 보기</button>
    <div class="info-panel" id="info" aria-live="polite">
      <h3>주제나 선을 눌러 보세요</h3>
      <p>용도 변경 약물이 가장 큰 허브입니다 — 26편 중 18편에 등장합니다. 반대로 진단·검사와 수술 전후 전략 사이, 면역치료와 단일 사례 사이는 아직 브리핑으로 이어지지 않은 빈틈입니다.</p>
    </div>
    <div class="chips" id="chips" aria-label="주제로 브리핑 걸러 보기"></div>
  </section>

  <!-- 2. 최신순 : build_index.py 재생성 영역 -->
  <section id="latest">
    <h2><span class="no">2.</span> 브리핑 목록 — 최신순</h2>
    <p class="lead">날짜가 새 글부터입니다. 제목 옆 배지는 그 글의 핵심 내용이 어느 근거 수준인지 알려줍니다. 자세한 구분은 <a href="#evidence">5. 근거 수준 안내</a>를 보세요.</p>
    <div class="cards" id="latestList"></div>
  </section>

  <!-- 3. 암종별 -->
  <section id="cancer">
    <h2><span class="no">3.</span> 암종별</h2>
    <p class="lead">내 암, 가족의 암부터 찾아보는 길입니다. 26편은 부인과암(자궁경부·자궁내막·난소)에 가장 두껍고, 갑상선암·간암·전립선암이 새로 더해졌습니다. 대장암·폐암·유방암은 각각 다른 주제(수술 전후, 조기검진, 표적치료)를 통해 등장합니다.</p>
    <div class="grid3">
      <div class="cancer"><h3>자궁경부암</h3><p>표준 치료 변화와 지지 치료, Five-Axis 가설을 한 글에 나눠 정리. 회원 사례(Ashley, 4기 NED)와 함께 읽힙니다.</p><ul><li><a href="briefings/2026-11-26_marik_cervical-cancer.html">자궁경부암 브리핑 — 표준 치료, 통합 지지 치료, 그리고 Five-Axis</a></li></ul></div>
      <div class="cancer"><h3>자궁내막암</h3><p>분자 유형 4가지(POLE·MMRd·NSMP·p53)와 화학면역요법. 대사 요인이 가장 분명한 부인과암입니다.</p><ul><li><a href="briefings/2026-12-02_marik_endometrial-cancer.html">자궁내막암 브리핑</a></li></ul></div>
      <div class="cancer"><h3>유방암</h3><p>전이성 유방암에서 종양 DNA 검사 → BRCA 결함 → 올라파립으로 방향이 바뀐 단일 사례.</p><ul><li><a href="briefings/2026-12-03_mclelland_olaparib-jacquie-case.html">올라파립 Jacquie 사례 브리핑</a></li><li>Five-Axis 가이드의 삼중음성 유방암 항목</li></ul></div>
      <div class="cancer"><h3>폐암</h3><p>Galleri 혈액검사로 발견된 비소세포폐암 사례. Five-Axis 가이드에서는 KRAS 변이 폐암이 대사 접근 후보로 꼽힙니다.</p><ul><li><a href="briefings/2026-11-30_ben-fen_galleri-test-fenbendazole.html">갈레리 검사와 펜벤다졸 브리핑</a></li></ul></div>
      <div class="cancer"><h3>대장암</h3><p>시메티딘 근거가 가장 많이 쌓인 암 — 메타분석 HR 0.53과 실패한 2상 시험을 함께 봅니다.</p><ul><li><a href="briefings/2026-11-30_marik_cimetidine-perioperative.html">시메티딘 브리핑</a></li></ul></div>
      <div class="cancer"><h3>난소암</h3><p>표준 치료와 Five-Axis 가설, 그리고 BRCA1 양성 4B기에서 항암·완전 절제 수술 후 NED에 이른 단일 사례. 사례에서 약 기여는 분리할 수 없습니다.</p><ul><li><a href="briefings/2026-12-05_marik_ovarian-cancer.html">난소암 브리핑</a></li><li><a href="briefings/2026-12-15_ben-fen_ovarian-case.html">4B기 난소암 사례 브리핑</a></li></ul></div>
      <div class="cancer"><h3>갑상선암</h3><p>분화 갑상선암은 예후가 좋고 저분화·수질·역형성은 공격적입니다. 메트포르민·베르베린 단식 전 중단 경고 포함.</p><ul><li><a href="briefings/2026-12-10_marik_thyroid-cancer.html">갑상선암 브리핑</a></li></ul></div>
      <div class="cancer"><h3>간암</h3><p>종양과 간을 함께 치료하는 암. 이버멕틴+소라페닙 연구 철회와 보충제 간손상·영양 경고가 핵심입니다.</p><ul><li><a href="briefings/2026-12-11_marik_liver-cancer.html">원발성 간암 브리핑</a></li></ul></div>
      <div class="cancer"><h3>전립선암</h3><p>80세 감시 대상 질환에서 PSA가 내려간 단일 자기보고 사례. 증거가 아니라 기록으로 읽습니다.</p><ul><li><a href="briefings/2026-12-13_ben-fen_prostate-case.html">전립선암 사례 브리핑</a></li></ul></div>
      <div class="cancer"><h3>여러 암종 · 공통</h3><p>특정 암이 아니라 접근법 자체를 다루는 글. Five-Axis가 맞는 암 10가지, 매일 먹는 약으로 예방을 노리는 ROOT10.</p><ul><li><a href="briefings/2026-11-28_marik_five-axis-cancer-guide.html">Five-Axis 암 가이드</a></li><li><a href="briefings/2026-12-02_hope_root10-daily-pills-community.html">ROOT10 쉽게 읽기</a> · <a href="briefings/2026-12-02_hope_root10-daily-pills-expert.html">심층 분석</a></li><li><a href="briefings/2026-11-17_kast_pcair-aprepitant-itraconazole.html">PCAIR 브리핑 — 두 약을 항암화학요법에 더하는 제안 (가설 단계)</a></li></ul></div>
    </div>
  </section>

  <!-- 4. 저자별 : build_index.py 재생성 영역 -->
  <section id="authors">
    <h2><span class="no">4.</span> 저자별</h2>
    <p class="lead">글쓴이의 관점을 알고 읽으면 같은 숫자도 다르게 보입니다. 여덟 저자 중 다섯 명은 동료심사 논문이 아닌 Substack 글을 쓰고, Kast는 학술지(Oncoscience)의 리뷰, Park은 학회 발표(EORTC-NCI-AACR), Cordos 외는 학술지(Antioxidants)의 동물 연구가 원문입니다.</p>
__AUTHORS_HTML__
  </section>

  <!-- 5. 근거 수준 안내 -->
  <section id="evidence">
    <h2><span class="no">5.</span> 근거 수준 안내</h2>
    <p class="lead">이 목록의 글들은 무게가 서로 다릅니다. 읽을 때 아래 세 칸 중 어디에 속하는지 먼저 확인하세요. 브리핑 본문도 같은 구분을 씁니다.</p>
    <table>
      <thead><tr><th style="width:20%">구분</th><th style="width:42%">무엇인가</th><th>이 목록에서의 예</th></tr></thead>
      <tbody>
        <tr><td><span class="badge b-std" style="margin:0">표준 치료</span></td><td>대규모 임상시험에서 생존 개선이 확인돼 진료 지침에 들어간 치료. 치료 결정의 출발점입니다.</td><td>자궁경부암 KEYNOTE-A18(펨브롤리주맙+화학방사선)·INTERLACE, 자궁내막암 화학면역요법(NRG-GY018, MMRd HR 0.30), BRCA 결함에 쓰는 올라파립</td></tr>
        <tr><td><span class="badge b-sup" style="margin:0">근거 있는 지지</span></td><td>암 자체를 치료하지는 않지만, 학회 가이드라인이나 무작위 시험이 뒷받침하는 지지·예방 영역입니다.</td><td>운동·영양·심신 요법·침술(부작용·삶의 질), DO-HEALTH 시험(비타민D+오메가-3+근력운동, 암 발생 61% 감소 — 단 12명 대 4명의 작은 숫자), Galleri 검사의 PATHFINDER 2 수치</td></tr>
        <tr><td><span class="badge b-hyp" style="margin:0">가설 단계</span></td><td>생물학적 근거(세포·동물·관찰 연구)는 있지만, 사람을 대상으로 한 조합 임상시험이 없습니다. AI 모델 추정치와 단일 사례도 여기에 속합니다.</td><td>Five-Axis 5약 조합, ROOT10의 DO-HEALTH 위층(AI 외삽 65%→90~94%), 수술 전후 시메티딘(메타분석과 실패한 2상이 엇갈림), 펜벤다졸 단일 사례, 올라파립–페롭토시스 겹침 가설, PCAIR(아프레피탄트+이트라코나졸 병용 제안, 파일럿 연구 단계)</td></tr>
      </tbody>
    </table>
    <p style="color:var(--muted);font-size:.9rem;margin-top:12px">단일 사례( Jacquie의 5년 NED, Galleri 여성의 사례)는 소중한 기록이지만 ‘무엇이 효과를 냈는지’를 증명하지 못합니다. 브리핑마다 붙은 <span class="badge b-case">단일 사례</span> 배지가 그 표시입니다.</p>
  </section>

  <footer>히포크라테스의 친구들 · 회원 브리핑 인덱스 — 브리핑 본문을 직접 읽고 주제와 연결을 추출했습니다. 선의 근거가 된 파일명은 지도에서 선을 누르면 표시됩니다.</footer>
</div>

<script>
var BASE="briefings/";
var BRIEFINGS=__BRIEFINGS_JS__;
var NODES=[
 {id:"immuno",label:"면역치료",sub:"KEYNOTE-A18 · NRG-GY018",x:190,y:110,r:56},
 {id:"cancer",label:"암종별 치료",sub:"부인과암 중심",x:500,y:110,r:60},
 {id:"prevention",label:"암 예방",sub:"ROOT10 · HPV",x:810,y:110,r:56},
 {id:"diag",label:"진단·검사",sub:"Galleri · 종양 DNA",x:140,y:330,r:58},
 {id:"metabolic",label:"대사 접근",sub:"Five-Axis 5축",x:390,y:330,r:58},
 {id:"repurposed",label:"용도 변경 약물",sub:"26편 중 18편",x:650,y:330,r:68,hub:true},
 {id:"target",label:"표적치료",sub:"PARP · BRCA",x:885,y:330,r:56},
 {id:"periop",label:"수술 전후·전이",sub:"시메티딘 전략",x:210,y:545,r:58},
 {id:"support",label:"영양·운동·지지",sub:"가이드라인 지지 치료",x:500,y:545,r:62},
 {id:"case",label:"단일 사례",sub:"기록이지 증명은 아님",x:800,y:545,r:56}
];
var NODE_INFO={
 immuno:"펨브롤리주맙 병용이 자궁경부암(KEYNOTE-A18)과 자궁내막암(NRG-GY018)에서 새 표준이 된 흐름입니다.",
 cancer:"브리핑 26편이 다루는 암종별 치료. 자궁경부암·자궁내막암·난소암이 두껍고, 갑상선암·간암·전립선암이 더해졌습니다.",
 prevention:"치료가 아닌 예방 영역. HPV 백신·검진(자궁경부암)과 ROOT10(매일 먹는 약 쌓기)이 두 축입니다.",
 diag:"Galleri 다중암 혈액검사, 종양 DNA 검사(BRCA), 자궁내막암 분자 유형 — 검사가 치료 방향을 가르는 장면이 반복됩니다.",
 metabolic:"Marik의 Five-Axis 틀. 대사 의존성·줄기세포성·미세환경·면역 회피 등 5개 약점을 동시에 노린다는 가설입니다.",
 repurposed:"가장 큰 허브. Five-Axis 5약, 시메티딘, 펜벤다졸, ROOT10 처방약 층, Jacquie의 병행 약까지 — 원래 다른 병에 쓰던 약을 암에 다시 쓰는 시도입니다.",
 target:"올라파립(PARP 억제제) 사례가 중심. 종양 검사에서 찾은 BRCA 결함이 표적치료의 문을 열었습니다.",
 periop:"수술 전후 시기에 암세포가 혈관벽에 붙어 전이되는 과정을 막는다는 시메티딘 가설의 자리입니다.",
 support:"운동·영양·심신 요법·침술과 DO-HEALTH의 비타민D·오메가-3·근력운동. 암을 치료하는 게 아니라 치료를 버티는 몸을 지키는 영역입니다.",
 "case":"Jacquie(유방암, 5년 NED), Galleri 여성(폐암), Ashley(자궁경부암 NED). 한 사람의 경과는 기록이지 효과의 증명은 아닙니다."
};
var EDGES=[
 {a:"repurposed",b:"metabolic",label:"5약이 구성한다",type:"solid",lx:520,ly:302,src:"Marik Five-Axis 가이드 (2026-11-28) — 메트포르민·독시사이클린·메벤다졸·프로프라놀롤·멜라토닌, 모두 원래 다른 질환에 쓰던 약"},
 {a:"metabolic",b:"cancer",label:"암 10가지에 적용",type:"solid",lx:368,ly:212,src:"Marik Five-Axis 가이드 — 교모세포종·췌장암·TNBC·대장암 등 10개 암을 단계화 / 자궁경부암·자궁내막암 브리핑의 Five-Axis 적용"},
 {a:"immuno",b:"cancer",label:"새 표준이 됐다",type:"solid",lx:345,ly:72,src:"자궁경부암 KEYNOTE-A18·INTERLACE / 자궁내막암 NRG-GY018 — 두 브리핑 모두 면역 병용을 표준 치료 변화로 명시"},
 {a:"diag",b:"target",label:"BRCA를 찾는다",type:"solid",lx:512,ly:382,src:"McLelland Jacquie 사례 (2026-12-03) — 종양 DNA 검사에서 후천성 BRCA 결함 발견 → 올라파립 시작"},
 {a:"diag",b:"immuno",label:"MMRd에서 효과가 크다",type:"solid",lx:88,ly:225,src:"자궁내막암 브리핑 — 분자 유형 중 MMRd에서 NRG-GY018 HR 0.30, 12개월 무진행생존 74% vs 38%"},
 {a:"repurposed",b:"target",label:"함께 병행됐다",type:"solid",lx:768,ly:302,src:"Jacquie 사례 — 올라파립과 아토르바스타틴·메트포르민·메벤다졸 등을 담당의·약사 확인 아래 병행"},
 {a:"repurposed",b:"periop",label:"전이를 막는 가설",type:"weak",lx:492,ly:492,src:"Marik 시메티딘 (2026-11-30) — sialyl-Lewis X/A와 E-selectin 접착을 방해한다는 전이 차단 가설"},
 {a:"periop",b:"cancer",label:"대장암 근거 강하다",type:"solid",lx:238,ly:428,src:"시메티딘 브리핑 — 대장암 Cochrane 메타분석 HR 0.53, Matsumoto 2002 10년 생존율 비교"},
 {a:"prevention",b:"support",label:"근거는 DO-HEALTH뿐",type:"solid",lx:742,ly:432,src:"Hope ROOT10 두 편 — 기초층 DO-HEALTH(비타민D+오메가-3+근력운동) 61%만 실제 시험, 위층은 AI 외삽"},
 {a:"repurposed",b:"prevention",label:"층층이 더해진다",type:"solid",lx:742,ly:212,src:"Hope ROOT10 — ROOT7 셀레콕시브, ROOT8 메벤다졸, ROOT9 이버멕틴 등 처방약 층이 예방 프로토콜을 이룸"},
 {a:"support",b:"cancer",label:"가이드라인이 뒷받침",type:"solid",lx:572,ly:452,src:"자궁경부암 브리핑 2부 — 운동·영양·심신 요법·침술을 가이드라인 수준 지지 치료로 구분"},
 {a:"diag",b:"case",label:"검사 신호가 사례로",type:"solid",lx:330,ly:512,src:"Ben Fen (2026-11-30) — Galleri ‘암 신호 발견’ → 비소세포폐암 진단으로 이어진 여성의 사례"},
 {a:"case",b:"repurposed",label:"펜벤다졸 선택으로",type:"solid",lx:782,ly:478,src:"Ben Fen — 남편이 펜벤다졸을 조사해 복용으로 이어짐 (병행 치료·병기는 확인되지 않음)"},
 {a:"metabolic",b:"periop",label:"미세환경 축으로",type:"weak",lx:238,ly:472,src:"시메티딘 브리핑 6부 — Five-Axis 틀에서 시메티딘을 미세환경·면역 축에 배치. 틀 자체가 가설이라 점선"},
 {a:"metabolic",b:"immuno",label:"면역 회피를 건드린다?",type:"weak",lx:282,ly:252,src:"Five-Axis 가이드 축 5 — 멜라토닌의 면역 조절로 면역 회피를 건드린다는 가설. 면역치료제 자체와의 연결을 보인 시험은 없음"},
 {a:"diag",b:"periop",label:"빈틈: 바이오마커로 고르기",type:"gap",lx:92,ly:452,src:"빈틈 후보 — 시메티딘 효과는 sialyl-Lewis X/A 발현에 의존했다는 Matsumoto 결과는 있지만, 그 검사를 실제 수술 전후 선택에 쓰는 흐름을 다룬 브리핑은 아직 없음"},
 {a:"immuno",b:"case",label:"빈틈: 면역치료 사례",type:"gap",lx:612,ly:258,src:"빈틈 후보 — 면역치료는 표준 치료로만 등장하고, 회원·단일 사례의 경과와 이어진 브리핑은 아직 없음 (Ashley 사례는 치료 내역이 특정되지 않음)"},
 {a:"support",b:"metabolic",label:"빈틈: 생활 × 약물",type:"gap",lx:398,ly:422,src:"빈틈 후보 — 운동·영양이 대사를 바꾼다는 점에서 Five-Axis와 닿을 자리지만, 두 영역을 한 기전으로 이은 브리핑은 아직 없음"}
];
function nodeById(id){for(var i=0;i<NODES.length;i++)if(NODES[i].id===id)return NODES[i];}
function renderLatest(filter){
  var html="";
  BRIEFINGS.forEach(function(b){
    var hide=filter&&b.topics.indexOf(filter)<0;
    html+='<article class="card'+(hide?" hidden-card":"")+'"><time>'+b.date+'</time> <span class="who">'+b.author+'</span><span class="badge '+b.badge[0]+'">'+b.badge[1]+'</span><h3><a href="'+BASE+b.file+'">'+b.title+'</a></h3><p>'+b.desc+'</p><div class="tags">'+b.tags.map(function(t){return '<span class="tag">'+t+'</span>';}).join("")+'</div></article>';
  });
  document.getElementById("latestList").innerHTML=html;
}
function draw(){
  var svg=document.getElementById("graph"), NS="http://www.w3.org/2000/svg", s="";
  s+='<text class="tier" x="24" y="34">▲ 치료·예방의 목표</text><text class="tier" x="24" y="254">▲ 기전과 전략</text><text class="tier" x="24" y="474">▲ 적용 방식 · 근거의 형태</text>';
  EDGES.forEach(function(e,i){
    var A=nodeById(e.a),B=nodeById(e.b),mx=e.lx,my=e.ly,w=Math.max(96,e.label.length*12.5+22);
    s+='<g class="edge '+e.type+'" data-edge="'+i+'"><line x1="'+A.x+'" y1="'+A.y+'" x2="'+B.x+'" y2="'+B.y+'"/></g>';
    s+='<g class="elabel '+(e.type==="gap"?"gap":"")+'" data-edge="'+i+'"><rect x="'+(mx-w/2)+'" y="'+(my-13)+'" width="'+w+'" height="26" rx="13"/><text x="'+mx+'" y="'+(my+4)+'">'+e.label+'</text></g>';
  });
  NODES.forEach(function(n){
    s+='<g class="node'+(n.hub?" hub":"")+'" data-node="'+n.id+'"><circle cx="'+n.x+'" cy="'+n.y+'" r="'+n.r+'"/><text x="'+n.x+'" y="'+(n.y-2)+'" font-size="'+(n.label.length>6?16:18)+'">'+n.label+'</text><text class="subt" x="'+n.x+'" y="'+(n.y+18)+'" font-size="13">'+n.sub+'</text></g>';
  });
  svg.innerHTML=s;
  svg.querySelectorAll(".node").forEach(function(el){el.addEventListener("click",function(){selectNode(el.getAttribute("data-node"));});});
  svg.querySelectorAll("[data-edge]").forEach(function(el){el.addEventListener("click",function(){selectEdge(parseInt(el.getAttribute("data-edge"),10));});});
}
function clearSel(){document.querySelectorAll(".selected").forEach(function(e){e.classList.remove("selected");});document.querySelectorAll(".dim").forEach(function(e){e.classList.remove("dim");});}
function setInfo(title,body,src){document.getElementById("info").innerHTML="<h3>"+title+"</h3><p>"+body+"</p>"+(src?'<p class="src">근거: '+src+"</p>":"");}
function selectNode(id){
  clearSel(); var n=nodeById(id), linked={}; linked[id]=1;
  EDGES.forEach(function(e,i){ if(e.a===id||e.b===id){linked[e.a]=1;linked[e.b]=1; document.querySelectorAll('[data-edge="'+i+'"]').forEach(function(el){el.classList.add("selected");});}});
  document.querySelectorAll(".node").forEach(function(el){var nid=el.getAttribute("data-node"); if(nid===id)el.classList.add("selected"); else if(!linked[nid])el.classList.add("dim");});
  document.querySelectorAll(".edge,.elabel").forEach(function(el){if(!el.classList.contains("selected"))el.classList.add("dim");});
  setInfo(n.label, NODE_INFO[id], BRIEFINGS.filter(function(b){return b.topics.indexOf(id)>=0;}).map(function(b){return b.title;}).join(" · ")||"직접 다룬 브리핑 없음 (빈틈과 연결된 주제)");
  renderLatest(id); markChip(id);
}
function selectEdge(i){
  clearSel(); var e=EDGES[i],A=nodeById(e.a),B=nodeById(e.b);
  document.querySelectorAll('[data-edge="'+i+'"]').forEach(function(el){el.classList.add("selected");});
  document.querySelectorAll(".node").forEach(function(el){var nid=el.getAttribute("data-node"); if(nid!==e.a&&nid!==e.b)el.classList.add("dim");});
  document.querySelectorAll(".edge,.elabel").forEach(function(el){if(!el.classList.contains("selected"))el.classList.add("dim");});
  var kind=e.type==="solid"?"본문에 명시된 연결":(e.type==="weak"?"근거 약함 — 가설·분류 수준":"빈틈 후보 — 아직 브리핑에 없는 연결");
  setInfo(A.label+" —"+e.label+"→ "+B.label, kind+"입니다.", e.src);
}
function markChip(id){
  document.querySelectorAll(".chip").forEach(function(c){c.classList.toggle("on",c.getAttribute("data-t")===id||(!id&&c.getAttribute("data-t")===""));});
}
function buildChips(){
  var h='<button class="chip on" data-t="">전체 주제</button>';
  NODES.forEach(function(n){h+='<button class="chip" data-t="'+n.id+'">'+n.label+'</button>';});
  document.getElementById("chips").innerHTML=h;
  document.querySelectorAll(".chip").forEach(function(c){c.addEventListener("click",function(){var t=c.getAttribute("data-t"); if(!t){clearSel();renderLatest(null);markChip(null);setInfo("주제나 선을 눌러 보세요","용도 변경 약물이 가장 큰 허브입니다 — 26편 중 18편에 등장합니다.","");} else selectNode(t);});});
}
draw(); renderLatest(null); buildChips();
(function(){var b=document.getElementById("detailToggle"),box=document.getElementById("mapBox");if(!b||!box)return;b.addEventListener("click",function(){var simple=box.classList.toggle("map-simple");b.setAttribute("aria-expanded",String(!simple));b.textContent=simple?"자세히 보기 — 근거 약함·빈틈 후보 보기":"간단히 보기 — 실선만 보기";});})();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
