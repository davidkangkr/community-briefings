"""briefings/ 폴더의 HTML 파일을 읽어 index.html 목차를 다시 만듭니다.

파일명 규칙: YYYY-MM-DD_author_topic.html
  예) 2026-12-02_marik_endometrial-cancer.html
새 저자가 생기면 아래 AUTHORS에 한 줄만 추가하세요 (없으면 파일명의 slug가 그대로 표시됩니다).
각 HTML의 <head>에 아래 두 줄이 있으면 목차에 한 줄 요약과 키워드 태그가 표시됩니다:
  <meta name="description" content="한 줄 요약">
  <meta name="keywords" content="키워드1, 키워드2, 키워드3">

실행: python build_index.py
"""
import html
import re
from collections import defaultdict
from pathlib import Path

AUTHORS = {
    "marik": "Dr. Paul Marik",
    "ben-fen": "Ben Fen",
    "mclelland": "Jane McLelland",
    "hope": "Justus R. Hope",
}

ROOT = Path(__file__).parent
NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9-]+)_([a-z0-9-]+)\.html$")


def read_meta(path: Path) -> dict:
    t = path.read_text(encoding="utf-8")
    m = re.search(r"<title>(.*?)</title>", t, re.S)
    out = {"title": html.unescape(m.group(1).strip()) if m else path.stem}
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
        items.append({"date": date, "author": author, "href": f"briefings/{p.name}", **read_meta(p)})

    items.sort(key=lambda x: x["date"], reverse=True)
    by_author = defaultdict(list)
    for it in items:
        by_author[it["author"]].append(it)

    def li(it, show_author=True):
        who = f' <span class="who">{html.escape(AUTHORS.get(it["author"], it["author"]))}</span>' if show_author else ""
        desc = f'<p class="desc">{html.escape(it["description"])}</p>' if it["description"] else ""
        tags = "".join(f'<span class="tag">{html.escape(k.strip())}</span>'
                       for k in it["keywords"].split(",") if k.strip())
        tags = f'<div class="tags">{tags}</div>' if tags else ""
        return (f'<li><time>{it["date"]}</time> <a href="{it["href"]}">'
                f'{html.escape(it["title"])}</a>{who}{desc}{tags}</li>')

    latest = "\n".join(li(it) for it in items)
    authors = "\n".join(
        f'<section><h3>{html.escape(AUTHORS.get(a, a))} <small>({len(v)})</small></h3><ul>'
        + "\n".join(li(it, False) for it in v) + "</ul></section>"
        for a, v in sorted(by_author.items(), key=lambda kv: kv[1][0]["date"], reverse=True)
    )

    page = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>히포크라테스의 친구들 · 회원 브리핑</title>
<style>
body{{font-family:-apple-system,"Noto Sans KR","Malgun Gothic",sans-serif;max-width:820px;margin:0 auto;padding:32px 20px;line-height:1.6;color:#1f2933}}
h1{{margin-bottom:4px}} .sub{{color:#616e7c;margin-top:0}}
ul{{list-style:none;padding:0}} li{{padding:8px 0;border-bottom:1px solid #eef0f2}}
time{{font-variant-numeric:tabular-nums;color:#7b8794;margin-right:8px}}
a{{color:#1d4ed8;text-decoration:none}} a:hover{{text-decoration:underline}}
.who{{color:#7b8794;font-size:.9em;margin-left:6px}} small{{color:#7b8794;font-weight:normal}}
.desc{{margin:4px 0 0;color:#3e4c59;font-size:.95em}}
.tags{{margin-top:6px}} .tag{{display:inline-block;background:#eef2ff;color:#3730a3;border-radius:10px;padding:1px 9px;margin:0 4px 4px 0;font-size:.8em}}
.note{{background:#fff8e6;border-left:4px solid #f0b429;padding:10px 14px;font-size:.92em}}
</style></head><body>
<h1>회원 브리핑</h1>
<p class="sub">히포크라테스의 친구들 — 해외 소식을 3분 분량으로 정리합니다</p>
<p class="note">교육·정보 목적의 요약이며 의학적 조언이 아닙니다. 치료 결정은 반드시 담당 의료진과 상의하세요.</p>
<h2>최신순</h2><ul>
{latest}
</ul>
<h2>저자별</h2>
{authors}
</body></html>
"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print(f"index.html: {len(items)}개 브리핑")
    for s in skipped:
        print(f"  ! 파일명 규칙에 맞지 않아 제외: {s}")


if __name__ == "__main__":
    main()
