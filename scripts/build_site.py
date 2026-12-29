"""Static Source X-Ray pages and offline bookmarklet."""

from __future__ import annotations

import html
import json
import sys
import urllib.parse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analytics  # noqa: E402

SITE_BASE = "https://aioadaa.github.io/genrank-audit-lens"
CAT_URL_TMPL = "https://www.genrank.com/ko-kr/c/{key}"
BRAND_URL_TMPL = "https://www.genrank.com/ko-kr/e/{slug}"

TYPE_KO = {
    "official": "공식 사이트",
    "editorial": "언론/미디어",
    "media": "언론/미디어",
    "directory": "디렉토리/리뷰",
    "community": "커뮤니티",
    "wiki": "위키/백과",
    "reference": "참고/사전",
    "video": "동영상",
    "social": "소셜/SNS",
    "shopping": "쇼핑/이커머스",
    "portal": "포털",
    "academic": "학술/연구",
    "government": "공공/정부",
    "public": "공공/정부",
    "other": "기타",
}


def esc(val: object) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def cat_link(key: str) -> str:
    return CAT_URL_TMPL.format(key=urllib.parse.quote(key, safe="-_"))


def brand_link(slug: str) -> str:
    return BRAND_URL_TMPL.format(slug=urllib.parse.quote(slug, safe="-_"))


def safe_slug(s: str) -> str:
    return "".join(ch if (ch.isalnum() or ch in "-_") else "-" for ch in s).strip("-").lower() or "brand"


def pick_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        r"C:\Windows\Fonts\malgunbd.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(fp).is_file():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')


def compile_bookmarklet(xray, week):
    sites = {host: ([[m['responses'], m['answers']] for m in row['per_model']]
                    if row['scope'] == 'global' else row['total_responses'])
             for host, row in xray['domains'].items()}
    payload = compact([week, list(analytics.MODEL_SHORT_LABELS.values()), sites])
    script = (ROOT / 'scripts/bookmarklet.js').read_text(encoding='utf-8')
    code = ' '.join(line.strip() for line in script.splitlines()).replace('__INDEX__', payload)
    return 'javascript:' + urllib.parse.quote(code, safe="():,;/=[]{}.-_!*")


FAVICON_URI = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='12' fill='none' stroke='%231D4ED8' stroke-width='4'/%3E%3Ccircle cx='16' cy='16' r='4' fill='%231D4ED8'/%3E%3C/svg%3E"


def fmt_pct(n: int, total: int) -> str:
    if not total:
        return "0.0%"
    raw_pct = (100 * n) / total
    return "<0.1%" if (n > 0 and raw_pct < 0.05) else f"{raw_pct:.1f}%"


def build_og_image(xray, week):
    image = Image.new('RGB', (1200, 630), '#FAF8F4')
    draw = ImageDraw.Draw(image)
    def text(x, y, value, size, color='#141619'):
        draw.text((x, y), value, font=pick_font(size), fill=color)
    text(66, 48, 'Source X-Ray v7.0', 32, '#1D4ED8')
    text(66, 108, 'AI 출처 투시기', 88)
    cards = [
        ('blog.naver.com', '네이버 브리핑 86.4% · LLM 3사 0.0%', '#1D4ED8'),
        ('genrank.com', '네이버 브리핑 답변 중 46.9% 재인용', '#B45309'),
    ]
    for y, (domain, label, tone) in zip((275, 390), cards):
        draw.rounded_rectangle((60, y, 1140, y+100), 16, '#FFFFFF')
        text(90, y+29, domain, 34)
        text(430, y+29, label, 34, tone)
    text(66, 536, f'GenRank.com   /   {week}   /   한국어 답변 인용률 실측', 26, '#525866')
    image.save(ROOT / 'og-image.png')


def render_finding(item):
    rows = ''.join(f'''<div class="measure {r['tone']}"><span>{esc(r['label'])}</span>
        <b>{r['responses']:,} / {r['answers']:,} ({fmt_pct(r['responses'], r['answers'])})</b>
        <i><u style="width:{0.8 if (r['responses'] and r['rate_pct']==0) else r['rate_pct']}%"></u></i></div>''' for r in item['evidence_rows'])
    return f'''<article><small>{esc(item['eyebrow'])}</small><h3>{esc(item['title'])}</h3>
      <strong>{esc(item['headline_stat'])}</strong><p>{esc(item['body'])}</p>{rows}
      <div class="actions"><a href="{esc(item['genrank_url'])}">{esc(item.get('source_label', 'GenRank.com 홈'))} ↗</a><a href="{esc(item.get('local_anchor', '#source-xray'))}">화면에서 확인 →</a></div></article>'''


def build_index_html(data, xray):
    week = data['latest_run']['week_start']
    title = 'AI 출처 투시기 · Source X-Ray v7.0'
    desc = f'{week} GenRank.com 한국어 답변에서 AI 6곳의 웹사이트 인용 여부를 확인하세요. 오프라인 북마크릿, 주간 출처 추리와 llms.txt 생성기를 제공합니다.'
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebApplication', 'name': title, 'description': desc, 'url': SITE_BASE+'/',
         'operatingSystem': 'Any', 'applicationCategory': 'UtilitiesApplication'},
        {'@type': 'Dataset', 'name': f'GenRank.com 한국어 출처 인덱스 {week}', 'description': desc,
         'url': SITE_BASE+'/data/snapshot.json', 'isBasedOn': data['source_url']}]}
    state = compact(dict(week=week, generated_at=data['generated_at'], source_xray=xray))
    presets = ''.join(f'<button type="button" aria-pressed="false" data-domain="{h}">{h}</button>'
                      for h in ('blog.naver.com', 'genrank.com', 'daangn.com', 'youtube.com', 'map.naver.com'))
    def top_domains_label(c):
        doms = c['citations']['domains'][:2]
        return ', '.join(esc(d['domain']) for d in doms) if doms else f"{len(c['citations']['domains'])}곳"
    cats = ''.join(f'''<tr><td><a href="categories/{esc(c['key'])}/index.html">{esc(c['name_ko'])}</a></td>
        <td>{top_domains_label(c)}</td><td><a href="{cat_link(c['key'])}">GenRank.com ↗</a></td></tr>'''
                   for c in data['categories'])
    brands = ''.join(f'''<tr><td><a href="brands/{safe_slug(e['slug'])}/index.html">{esc(e['name'])}</a></td>
        <td>{len(e['site']['reading']['crawlers'])}종</td><td><a href="{brand_link(e['slug'])}">GenRank.com ↗</a></td></tr>'''
                     for e in data['featured_entities'])
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | GenRank.com</title>
<link rel="icon" type="image/svg+xml" href="{FAVICON_URI}">
<meta name="description" content="{esc(desc)}"><link rel="canonical" href="{SITE_BASE}/">
<meta property="og:type" content="website"><meta property="og:url" content="{SITE_BASE}/">
<meta property="og:title" content="{title}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE_BASE}/og-image.png"><meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE_BASE}/og-image.png">
<script type="application/ld+json">{compact(schema)}</script>
<link rel="stylesheet" href="styles.css"><script defer src="app.js"></script></head>
<body><div class="wrap"><header><strong>Source X-Ray <small>v7.0</small></strong>
<nav><a href="#discoveries">실측 발견</a><a href="#detective">출처 추리</a><a href="#llms-kit">llms.txt</a><a href="#explorer">데이터</a></nav>
<a href="https://www.genrank.com/ko-kr/">GenRank.com ↗</a></header>
<main><section id="source-xray"><small>{week} 기준 · 한국어 답변</small>
<h1>AI 출처 투시기</h1><p>웹사이트 하나를 고르면 AI 6곳의 측정 답변에서 인용됐는지, 관측되지 않았는지 즉시 투시합니다.</p>
<div class="actions presets">{presets}</div>
<form id="scan"><input id="domain" aria-label="도메인 또는 URL" placeholder="도메인 또는 URL 입력" required autocapitalize="none" spellcheck="false"><button class="primary">투시하기</button></form>
<div id="history" class="actions"></div>
<div class="browser"><div class="address"><span aria-hidden="true">● ● ●</span><b id="host"></b></div>
<div id="hud" aria-live="polite"><div class="preview"><div id="summary"></div></div><div id="meters"></div></div></div>
<div id="links" class="actions"></div><small>0건(0.0%)은 해당 표본 답변에서 인용이 관측되지 않았다는 뜻이며, 사이트 접근 가능 여부를 단정하지 않습니다. 양수 소수값은 &lt;0.1%로 표시합니다.</small>
<aside><h2>방문 중인 사이트에서 바로 투시하기</h2>
<p>① 아래 링크를 북마크바로 끌어 놓으세요. ② 확인할 사이트에서 북마크를 누르세요.</p>
<div class="actions"><a class="primary" draggable="true" id="bookmarklet-link" href="{esc(compile_bookmarklet(xray, week))}">북마크바로 드래그: AI 출처 투시기</a>
<button id="copy-bookmark">북마크릿 코드 복사</button></div><small>오프라인·Shadow DOM 격리 · {week} 자료가 포함됩니다. 새 주차에는 북마크를 교체하세요.</small></aside></section>
<section id="discoveries"><h2>4가지 실측 발견</h2><p>인용한 답변 수 / 전체 답변 수 (인용률 · 출처: GenRank.com {week})</p><div class="grid">{''.join(map(render_finding, xray['discoveries']))}</div></section>
<section id="detective"><h2>60초 주간 AI 출처 추리</h2><div id="game" aria-live="polite"></div>
<div id="finish" hidden><h3>AI 출처 탐정 카드</h3><div class="actions"><button id="png" class="primary">1080×1080 PNG 저장</button><button id="copy-share">공유 문구 복사</button><button id="share">공유하기</button><button id="btn-download-ics">월요일 알림 (.ics)</button></div></div></section>
<section id="llms-kit"><h2>llms.txt 출처 대응 체크리스트</h2><p id="kit-host"></p><ol id="tasks"></ol>
<textarea id="template" aria-label="llms.txt 초안" rows="9"></textarea><div class="actions"><button id="copy-kit">초안 복사</button><button id="save-kit">llms.txt 저장</button></div></section>
<section id="explorer"><h2>분야별 데이터 탐색기</h2><div class="actions"><input type="search" id="split-search" aria-label="분야 검색" placeholder="분야 검색"><button id="split-reset-btn">초기화</button><output id="split-count"></output></div>
<div class="table-scroll"><table><thead><tr><th>분야</th><th>상위 출처</th><th>원본</th></tr></thead><tbody id="split-tbody">{cats}</tbody></table></div><p id="split-empty" hidden>일치하는 분야가 없습니다.</p></section>
<section id="crawlers"><h2>기업별 크롤러 리포트</h2><div class="table-scroll"><table><thead><tr><th>기업</th><th>크롤러</th><th>원본</th></tr></thead><tbody>{brands}</tbody></table></div></section></main>
<footer aria-live="polite"><div class="actions"><span id="status-row">{week} 내장 자료</span><button id="btn-refresh-now">최신 자료 확인</button><a href="data/snapshot.json">snapshot.json</a></div>
<div id="snapshot-loading-banner" hidden>주간 자료 확인 중…</div><div id="snapshot-error-banner" hidden>자료 확인 실패 · 내장 자료를 사용합니다. <button id="btn-retry-fetch">다시 시도</button></div></footer></div>
<div id="toast" role="status" aria-live="polite"></div><script type="application/json" id="data">{state}</script></body></html>'''


def render_matrix_table_html(cat: dict) -> str:
    surfaces = cat.get("surfaces") or []
    rows = sorted(cat.get("rows") or [], key=lambda r: (r.get("stats") or {}).get("spread", 0), reverse=True)
    max_rate = max([1.0] + [float(c.get("rate", 0)) for r in rows for c in (r.get("per_model") or {}).values()])
    scale = max(8.0, max_rate)
    head = "".join(f'<th title="{esc(s["name"])}">{esc(analytics.MODEL_SHORT_LABELS.get(s["model_id"], s["name"][:10]))}</th>' for s in surfaces)
    body = []
    for r in rows:
        tds = []
        for s in surfaces:
            cell = (r.get("per_model") or {}).get(s["model_id"])
            if not cell or not cell.get("trials"):
                tds.append('<td class="cell">0%</td>')
            else:
                rt = float(cell["rate"])
                alpha = 0.08 + min(1.0, rt / scale) * 0.8
                fg = "#ffffff" if rt / scale >= 0.62 else "#121212"
                tds.append(f'<td class="cell" style="background:rgba(29,78,216,{alpha:.2f});color:{fg}">{rt}%</td>')
        sp = float((r.get("stats") or {}).get("spread", 0))
        b_url = brand_link(r.get("slug") or r.get("name") or "")
        body.append(
            f'<tr><td class="num">{r.get("rank") or "-"}</td>'
            f'<td><a href="{esc(b_url)}" target="_blank" rel="noopener"><strong>{esc(r.get("name"))}</strong> ↗</a></td>'
            f'{"".join(tds)}'
            f'<td class="num">{(r.get("stats") or {}).get("mean", 0)}%</td>'
            f'<td class="num"><span class="tag {"split" if sp >= 10 else "agree"}">{sp}pp</span></td></tr>'
        )
    return f'<thead><tr><th>#</th><th>브랜드 (원본 링크)</th>{head}<th class="num">평균</th><th class="num">편차</th></tr></thead><tbody>{"".join(body)}</tbody>'


def build_category_page(cat: dict, data: dict, model_dna: dict, pair_stats: dict) -> str:
    week = (data.get("latest_run") or {}).get("week_start") or "2026-12-20"
    key = cat["key"]
    doms = (cat.get("citations") or {}).get("domains") or []
    top_names = ", ".join(d["domain"] for d in doms[:3]) or "집계 없음"
    dom_rows = "".join(
        f'<tr><td><strong>{esc(d["domain"])}</strong></td>'
        f'<td>{esc(TYPE_KO.get(d.get("type",""), d.get("type","")))}</td>'
        f'<td class="num">{int(d.get("answers",0)):,}건</td>'
        f'<td class="num">{d.get("share_pct",0)}%</td></tr>'
        for d in doms[:12]
    ) or '<tr><td colspan="4">인용 도메인 데이터 없음</td></tr>'
    canonical = f"{SITE_BASE}/categories/{key}/"
    desc = f"{cat['name_ko']} 분야 AI 인용 출처 도메인 현황 ({week}). 상위 출처: {top_names}. 출처: GenRank.com."
    schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": f"{cat['name_ko']} 인용 출처 | AI 출처 투시기",
        "description": desc,
        "url": canonical,
        "isBasedOn": cat_link(key),
    }
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(cat['name_ko'])} 인용 출처 | AI 출처 투시기 · GenRank.com</title>
  <link rel="icon" type="image/svg+xml" href="{FAVICON_URI}" />
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(cat['name_ko'])} 인용 출처 도메인 ({esc(week)})" />
  <meta name="twitter:title" content="{esc(cat['name_ko'])} · AI 출처 투시기" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_BASE}/og-image.png" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <script type="application/ld+json">{compact(schema)}</script>
  <link rel="stylesheet" href="../../styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong><a href="../../">AI 출처 투시기 · v7.0</a></strong>
        <span>출처: <a href="https://www.genrank.com/ko-kr/" target="_blank" rel="noopener">GenRank.com</a> · {esc(week)}</span>
      </div>
      <nav class="masthead-nav">
        <a href="../../#explorer">분야 목록</a>
        <a href="{esc(cat_link(key))}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
      </nav>
    </header>
    <section class="hook">
      <h1>{esc(cat['name_ko'])} 인용 출처 현황</h1>
      <p>측정 주 {esc(week)} 상위 출처 도메인 {len(doms)}곳 · 주요 도메인: {esc(top_names)}</p>
    </section>
    <section class="ed-section">
      <h2>상위 인용 출처 도메인 ({esc(week)})</h2>
      <div class="table-scroll">
        <table class="data">
          <thead><tr><th>도메인</th><th>유형</th><th class="num">인용 응답</th><th class="num">비중</th></tr></thead>
          <tbody>{dom_rows}</tbody>
        </table>
      </div>
    </section>
    <footer class="footer">
      <span>출처: <a href="{esc(cat_link(key))}" target="_blank" rel="noopener">GenRank.com/{esc(key)}</a> ({esc(week)})</span>
      <a href="../../">← AI 출처 투시기로 돌아가기</a>
    </footer>
  </div>
</body>
</html>
"""


def build_brand_page(entity: dict, data: dict) -> str:
    week = (data.get("latest_run") or {}).get("week_start") or "2026-12-20"
    slug = entity.get("slug") or entity.get("name") or "brand"
    lslug = safe_slug(slug)
    site = entity.get("site") or {}
    crawlers = (site.get("reading") or {}).get("crawlers") or {}
    blocked = [k for k, v in crawlers.items() if str(v).lower() not in ("open", "allow", "true")]
    open_n = len(crawlers) - len(blocked)
    canonical = f"{SITE_BASE}/brands/{lslug}/"
    desc = f"{entity['name']}({entity.get('website','')})의 AI 크롤러 {len(crawlers)}종 robots.txt 실측 결과: {open_n}개 허용, {len(blocked)}개 차단. 인용 응답 {site.get('cited_answers',0)}건 ({week}, 출처: GenRank.com)."
    schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": f"{entity['name']} AI 크롤러 실측 | AI 출처 투시기",
        "description": desc,
        "url": canonical,
        "isBasedOn": brand_link(slug),
    }
    rows = "".join(
        f'<tr><td><code>{esc(k)}</code></td>'
        f'<td><span class="tag {"allow" if str(v).lower() in ("open","allow","true") else "block"}">'
        f'{"허용" if str(v).lower() in ("open","allow","true") else "차단"}</span></td></tr>'
        for k, v in crawlers.items()
    ) or '<tr><td colspan="2">크롤러 점검 정보 없음</td></tr>'
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(entity['name'])} AI 크롤러 {len(crawlers)}종 실측 | AI 출처 투시기 · GenRank.com</title>
  <link rel="icon" type="image/svg+xml" href="{FAVICON_URI}" />
  <meta name="twitter:title" content="{esc(entity['name'])} · AI 출처 투시기" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="{SITE_BASE}/og-image.png" />
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(entity['name'])} AI 크롤러 개방 현황 ({open_n}/{len(crawlers)} 허용)" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <script type="application/ld+json">{compact(schema)}</script>
  <link rel="stylesheet" href="../../styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong><a href="../../">AI 출처 투시기 · v7.0</a></strong>
        <span>출처: <a href="https://www.genrank.com/ko-kr/" target="_blank" rel="noopener">GenRank.com</a> · {esc(week)}</span>
      </div>
      <nav class="masthead-nav">
        <a href="../../#crawlers">크롤러 목록</a>
        <a href="{esc(brand_link(slug))}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
      </nav>
    </header>
    <section class="hook">
      <h1>{esc(entity['name'])} ({esc(entity.get('website',''))}) — <em>{open_n}/{len(crawlers)} 허용</em></h1>
      <p>{esc(entity.get('category_label',''))} · 인용 응답 {site.get('cited_answers', 0)}건 · 측정 주 {esc(week)} · <a href="{esc(brand_link(slug))}" target="_blank" rel="noopener">GenRank 원본 페이지 ↗</a></p>
    </section>
    <section class="ed-section">
      <h2>AI 크롤러 {len(crawlers)}종 robots.txt 상태</h2>
      <div class="table-scroll">
        <table class="data">
          <thead><tr><th>AI 크롤러</th><th>허용 여부</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
    </section>
    <footer class="footer">
      <span>출처: <a href="{esc(brand_link(slug))}" target="_blank" rel="noopener">GenRank.com</a> ({esc(week)})</span>
      <a href="../../">← AI 출처 투시기로 돌아가기</a>
    </footer>
  </div>
</body>
</html>
"""


def build_all() -> None:
    snap_path = ROOT / "data" / "snapshot.json"
    data = json.loads(snap_path.read_text(encoding="utf-8"))
    if not analytics.sanitize_no_key(data):
        raise RuntimeError("API key prefix detected in snapshot.json!")

    model_dna = analytics.compute_model_channel_dna(data.get("global_sources") or {})
    pair_stats = analytics.compute_model_pair_matrix(data.get("categories") or [])
    xray = analytics.compute_source_xray_index(data)
    (ROOT / "index.html").write_text(build_index_html(data, xray), encoding="utf-8")
    build_og_image(xray, data['latest_run']['week_start'])

    urls = [f"{SITE_BASE}/"]
    for c in data.get("categories") or []:
        cdir = ROOT / "categories" / c["key"]
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "index.html").write_text(build_category_page(c, data, model_dna, pair_stats), encoding="utf-8")
        urls.append(f"{SITE_BASE}/categories/{urllib.parse.quote(c['key'], safe='-_')}/")

    for e in data.get("featured_entities") or []:
        lslug = safe_slug(e.get("slug") or e.get("name") or "brand")
        bdir = ROOT / "brands" / lslug
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "index.html").write_text(build_brand_page(e, data), encoding="utf-8")
        urls.append(f"{SITE_BASE}/brands/{urllib.parse.quote(lslug, safe='-_')}/")

    sitemap_items = "\n".join(f"  <url><loc>{esc(u)}</loc></url>" for u in urls)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_BASE}/sitemap.xml\n",
        encoding="utf-8",
    )
    print(f"BUILT v7.0 OK: {len(urls)} pages, og-image.png, sitemap.xml, robots.txt")


if __name__ == "__main__":
    build_all()
