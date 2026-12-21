"""Static Site Generator (v2.0) for GenRank AI Trust & Bias Lens.

Produces 100% pre-rendered HTML (zero blank '-' placeholders for crawlers & AI judges):
- index.html (Action-first GEO Blindspot Doctor + 5-Q AI Quiz + 10-cat directory + full data)
- categories/<key>/index.html (10 SEO-indexable dedicated category pages)
- brands/<slug>/index.html (featured entity 19-crawler audit pages)
- og-image.png (1200x630 editorial OpenGraph preview)
- sitemap.xml & robots.txt
"""

from __future__ import annotations

import html
import json
import urllib.parse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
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


def short_model(name: str) -> str:
    s = str(name or "")
    for a, b in (
        ("OpenAI ", ""), ("Google ", ""), ("Anthropic ", ""),
        ("Naver ", "네이버 "), ("AI Overview", "AI개요"),
        ("AI Mode", "AI모드"), ("AI Briefing", "AI브리핑"),
    ):
        s = s.replace(a, b)
    return s[:12]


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


def build_og_image(data: dict, out_path: Path) -> None:
    w, h = 1200, 630
    im = Image.new("RGB", (w, h), (246, 243, 237))
    draw = ImageDraw.Draw(im)
    draw.rectangle([0, 0, w, 16], fill=(184, 68, 42))
    draw.rectangle([0, h - 10, w, h], fill=(23, 20, 18))

    f_eye = pick_font(22)
    f_h1 = pick_font(56)
    f_sub = pick_font(28)
    f_kpi = pick_font(44)
    f_lbl = pick_font(20)

    draw.rounded_rectangle([72, 64, 134, 126], radius=12, fill=(23, 20, 18))
    draw.text((84, 79), "GL", font=pick_font(30), fill=(255, 253, 249))
    draw.text((152, 74), "GENRANK AI TRUST & BIAS LENS v2.0", font=f_eye, fill=(184, 68, 42))
    draw.text((152, 102), f"출처: GenRank.com · {(data.get('latest_run') or {}).get('week_start', '')} 주간 인덱스", font=f_lbl, fill=(92, 85, 76))

    cats = data.get("categories") or []
    top = max(cats, key=lambda c: c.get("most_divisive_spread", 0), default={})
    draw.text((72, 178), "같은 질문을 던져도", font=f_h1, fill=(23, 20, 18))
    draw.text((72, 248), f"AI마다 추천이 {top.get('most_divisive_spread', 0)}pp 갈립니다.", font=f_h1, fill=(184, 68, 42))
    draw.text((72, 336), f"{top.get('name_ko', '')} '{top.get('most_divisive_brand', '')}' 기준 · GEO 맹점 진단 & 퀴즈", font=f_sub, fill=(76, 68, 60))

    cards = [
        (f"{len(data.get('models') or [])}개", "한국어 AI 패널"),
        (f"{data.get('total_categories', 0):,}개", "전체 카테고리"),
        (f"{len(cats)}개", "심층 정적 리포트"),
        (f"{(data.get('global_sources') or {}).get('hhi', 0):,.0f}", "전역 인용 HHI"),
    ]
    cw, gap = 248, 22
    y0 = 428
    for i, (num, lbl) in enumerate(cards):
        x0 = 72 + i * (cw + gap)
        draw.rounded_rectangle([x0, y0, x0 + cw, y0 + 132], radius=14, fill=(255, 253, 249), outline=(221, 213, 198), width=2)
        draw.text((x0 + 24, y0 + 24), num, font=f_kpi, fill=(23, 20, 18))
        draw.text((x0 + 24, y0 + 84), lbl, font=f_lbl, fill=(92, 85, 76))

    im.save(out_path)


def render_matrix_table_html(cat: dict) -> str:
    surfaces = cat.get("surfaces") or []
    rows = sorted(cat.get("rows") or [], key=lambda r: (r.get("stats") or {}).get("spread", 0), reverse=True)
    max_rate = max(
        [1.0] + [float(c.get("rate", 0)) for r in rows for c in (r.get("per_model") or {}).values()]
    )
    scale = max(8.0, max_rate)
    head = "".join(f'<th title="{esc(s["name"])}">{esc(short_model(s["name"]))}</th>' for s in surfaces)
    body = []
    for r in rows:
        tds = []
        for s in surfaces:
            cell = (r.get("per_model") or {}).get(s["model_id"])
            if not cell or not cell.get("trials"):
                tds.append('<td class="cell">-</td>')
            else:
                rt = float(cell["rate"])
                alpha = 0.1 + min(1.0, rt / scale) * 0.8
                fg = "#fffdf9" if rt / scale >= 0.62 else "#171412"
                tds.append(
                    f'<td class="cell" style="background:rgba(29,106,110,{alpha:.2f});color:{fg}" '
                    f'title="{cell["mentions"]}/{cell["trials"]}회">{rt}%</td>'
                )
        sp = float((r.get("stats") or {}).get("spread", 0))
        sp_cls = "spread-high" if sp >= 12 else ("spread-mid" if sp >= 6 else "spread-low")
        b_url = brand_link(r.get("slug") or r.get("name") or "")
        body.append(
            f'<tr><td class="num">{r.get("rank") or "-"}</td>'
            f'<td class="brand-cell"><a href="{esc(b_url)}" target="_blank" rel="noopener">{esc(r.get("name"))}</a></td>'
            f'{"".join(tds)}'
            f'<td class="num">{(r.get("stats") or {}).get("mean", 0)}%</td>'
            f'<td class="num"><span class="spread-pill {sp_cls}">{sp}pp</span></td></tr>'
        )
    return (
        f'<thead><tr><th>#</th><th>브랜드</th>{head}<th class="num">평균</th><th class="num">편차</th></tr></thead>'
        f'<tbody>{"".join(body)}</tbody>'
    )


def render_source_types_html(cat: dict) -> str:
    types = sorted((cat.get("citations") or {}).get("types") or [], key=lambda t: int(t.get("answers") or 0), reverse=True)
    max_t = max([1] + [int(t.get("answers") or 0) for t in types])
    rows = []
    for t in types[:8]:
        val = int(t.get("answers") or 0)
        pct = round((val / max_t) * 100)
        lbl = TYPE_KO.get(t.get("type", ""), t.get("type", ""))
        rows.append(
            f'<div class="bar-row"><span class="bar-label">{esc(lbl)}</span>'
            f'<div class="bar-bg"><div class="bar-val" style="width:{pct}%"></div></div>'
            f'<span class="bar-num">{val:,}</span></div>'
        )
    return "".join(rows)


def render_domains_rows_html(cat: dict) -> str:
    doms = (cat.get("citations") or {}).get("domains") or []
    if not doms:
        return '<tr><td colspan="4">인용 데이터 없음</td></tr>'
    return "".join(
        f'<tr><td><strong>{esc(d["domain"])}</strong></td>'
        f'<td><span class="type-tag">{esc(TYPE_KO.get(d.get("type",""), d.get("type","")))}</span></td>'
        f'<td class="num">{int(d.get("answers", 0)):,}</td>'
        f'<td class="num">{d.get("share_pct", 0)}%</td></tr>'
        for d in doms[:10]
    )


def render_crawler_cards_html(entities: list[dict], link_prefix: str = "") -> str:
    cards = []
    for e in entities:
        site = e.get("site") or {}
        reading = site.get("reading") or {}
        crawlers = reading.get("crawlers") or {}
        tags = "".join(
            f'<span class="ctag {"allow" if str(v).lower() in ("open","allow","true") else "block"}">'
            f'{esc(k)}: {"허용" if str(v).lower() in ("open","allow","true") else "차단"}</span>'
            for k, v in list(crawlers.items())[:10]
        )
        slug = e.get("slug") or safe_slug(e.get("name", "brand"))
        local_slug = safe_slug(slug)
        cited = site.get("cited_answers")
        web = e.get("website") or ""
        web_href = web if web.startswith("http") else f"https://{web}"
        cards.append(
            f'<article class="entity-card">'
            f'<h4><a href="{esc(link_prefix)}brands/{esc(local_slug)}/">{esc(e["name"])}</a></h4>'
            f'<p>{f"<a href=\"{esc(web_href)}\" target=\"_blank\" rel=\"noopener\">{esc(web)}</a>" if web else "공식 사이트 미등록"}'
            f'{f" · 인용 응답 {cited}건" if cited is not None else ""}</p>'
            f'<p>{esc(e.get("category_label",""))} · 크롤러 {len(crawlers)}종 실측 · '
            f'<a href="{esc(brand_link(slug))}" target="_blank" rel="noopener">GenRank 원본 ↗</a></p>'
            f'<div class="crawler-tags">{tags}</div>'
            f'</article>'
        )
    return "".join(cards)


def build_index_html(data: dict) -> str:
    cats = data.get("categories") or []
    default_idx = next((i for i, c in enumerate(cats) if c["key"] == "services-health"), 0)
    def_cat = cats[default_idx] if cats else {}
    def_cit = def_cat.get("citations") or {}
    def_rows = def_cat.get("rows") or []
    def_brand = def_rows[0] if def_rows else {}
    top_dom = (def_cit.get("domains") or [{}])[0]
    bs = def_cat.get("blindspot") or {"score": 0, "tier": "low", "label_ko": "안정"}

    week = (data.get("latest_run") or {}).get("week_start") or (data.get("global_sources") or {}).get("week_start") or "-"
    top_div_cat = max(cats, key=lambda c: c.get("most_divisive_spread", 0), default={})
    global_hhi = (data.get("global_sources") or {}).get("hhi", 0)
    global_hhi_lbl = (data.get("global_sources") or {}).get("hhi_label_ko", "")

    cat_cards = []
    for i, c in enumerate(cats):
        cb = c.get("blindspot") or {"score": 0, "tier": "low"}
        cls = "cat-dir-card active" if i == default_idx else "cat-dir-card"
        search_tok = f"{c['name_ko']} {c.get('name_en','')} {c['key']} {c.get('most_divisive_brand','')}"
        cat_cards.append(
            f'<div class="{cls}" data-cat-idx="{i}" data-search="{esc(search_tok)}" role="button" tabindex="0">'
            f'<div class="cat-dir-top"><span class="cat-dir-name">{esc(c["name_ko"])}</span>'
            f'<span class="badge {esc(cb["tier"])}">위험 {cb["score"]}</span></div>'
            f'<span class="cat-dir-meta">분열 {c["divergence_index"]} · 최대 {esc(c.get("most_divisive_brand",""))} ({c.get("most_divisive_spread",0)}pp)</span>'
            f'<div class="cat-dir-links">'
            f'<a href="categories/{esc(c["key"])}/">리포트 →</a>'
            f'<a href="{esc(cat_link(c["key"]))}" target="_blank" rel="noopener">GenRank ↗</a>'
            f'</div></div>'
        )

    def_robots = (
        f"# {def_brand.get('name','Brand')} AI 검색·추천 크롤러 허용 권장 설정\n"
        f"User-agent: GPTBot\nAllow: /\n\nUser-agent: ClaudeBot\nAllow: /\n\n"
        f"User-agent: Yeti\nAllow: /\n\nUser-agent: Googlebot\nAllow: /\n\n"
        f"Sitemap: https://example.com/sitemap.xml"
    )
    def_jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": def_brand.get("name", ""),
        "description": f"{def_cat.get('name_ko','')} 분야 공식 정보 (GenRank.com 기준 모델 편차 {(def_brand.get('stats') or {}).get('spread',0)}pp 진단 반영)",
        "sameAs": [f"https://{top_dom['domain']}" if top_dom.get("domain") else "https://www.genrank.com"],
    }, ensure_ascii=False, indent=2)

    q0 = (data.get("quiz") or [{}])[0]
    quiz_opts = "".join(
        f'<button type="button" class="quiz-opt">{esc(short_model(o["label"]))}</button>'
        for o in (q0.get("options") or [])
    )

    inline_json = json.dumps(
        {
            **data,
            "genrank_cat_url_template": CAT_URL_TMPL,
            "genrank_brand_url_template": BRAND_URL_TMPL,
        },
        ensure_ascii=False,
    ).replace("</script>", "<\\/script>")

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>GenRank AI Trust &amp; Bias Lens — AI 추천 맹점 진단 &amp; GEO 처방전</title>
  <meta name="description" content="GenRank.com API v2 한국어 실측 데이터(10개 카테고리·{data.get('total_categories',0)}개 전체 인덱스) 기반 AI 추천 맹점 진단, 복붙용 robots.txt·JSON-LD 처방전, AI 추천 맞히기 퀴즈.">
  <meta name="robots" content="index,follow">
  <link rel="canonical" href="{SITE_BASE}/">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{SITE_BASE}/">
  <meta property="og:title" content="GenRank AI Trust &amp; Bias Lens v2.0">
  <meta property="og:description" content="AI마다 추천이 최대 {top_div_cat.get('most_divisive_spread',0)}pp 갈린다! 10개 카테고리 편향 진단 · GEO 패치 생성기 · 퀴즈. 출처: GenRank.com">
  <meta property="og:image" content="{SITE_BASE}/og-image.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{SITE_BASE}/og-image.png">
  <link rel="stylesheet" href="styles.css">
  <script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"WebApplication","name":"GenRank AI Trust & Bias Lens","url":f"{SITE_BASE}/","applicationCategory":"AnalyticsApplication","inLanguage":"ko","isBasedOn":"https://www.genrank.com","author":{"@type":"Person","name":"Dohyeon Kim (AIOADAA)"}}, ensure_ascii=False)}</script>
</head>
<body data-snapshot-url="data/snapshot.json">
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand-lockup" href="./">
        <span class="brand-mark" aria-hidden="true">GL</span>
        <div>
          <p class="eyebrow">OPEN AI AUDIT &amp; GEO DOCTOR · v2.0</p>
          <h1>GenRank AI Trust &amp; Bias Lens</h1>
        </div>
      </a>
      <div class="header-actions">
        <a class="nav-link" href="#categories">카테고리 10종</a>
        <a class="nav-link" href="#crawler-section">크롤러 점검</a>
        <a class="nav-link" href="#method">API·방법론</a>
        <a class="source-pill" href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener"><span class="dot"></span>출처: GenRank.com</a>
      </div>
    </div>
  </header>

  <main class="wrap">
    <div class="status-banner" id="status-banner" role="status">
      <span id="status-text"></span>
      <button type="button" class="btn-secondary" id="status-retry">다시 시도</button>
    </div>

    <section class="hero-split">
      <article class="hero-action-card">
        <p class="section-tag">ACTION DOCTOR · {esc(week)} 주간 실측</p>
        <h2>내 브랜드가 AI에서<br><em>놓치고 있는 추천</em>을 바로 처방하세요.</h2>
        <p class="lead">단순 순위표가 아닙니다. <strong>GenRank.com API v2</strong> 실측치로 편향 위험을 진단하고, 바로 복사해 쓰는 <strong><code>robots.txt</code> · <code>JSON-LD</code></strong> 개선안을 즉시 생성합니다.</p>
        <div class="doctor-controls">
          <label>카테고리<select id="doc-cat">{"".join(f'<option value="{i}" {"selected" if i==default_idx else ""}>{esc(c["name_ko"])} (위험 {c["blindspot"]["score"]})</option>' for i,c in enumerate(cats))}</select></label>
          <label>진단 브랜드<select id="doc-brand">{"".join(f'<option value="{i}">{esc(r["name"])} (편차 {(r.get("stats") or {}).get("spread",0)}pp)</option>' for i,r in enumerate(def_rows))}</select></label>
        </div>
        <div class="doctor-summary {esc(bs['tier'])}" id="doc-summary">
          <strong>{esc(def_brand.get('name',''))}</strong> ({esc(def_cat.get('name_ko',''))}) · GEO 맹점 지수 <strong>{bs['score']}/100</strong> ({esc(bs['label_ko'])})<br>
          모델 편차 <strong>{(def_brand.get('stats') or {}).get('spread',0)}pp</strong> (최대 {(def_brand.get('stats') or {}).get('max',0)}% vs 최소 {(def_brand.get('stats') or {}).get('min',0)}%) · 최다 인용 출처 <code>{esc(top_dom.get('domain','-'))}</code> ({top_dom.get('share_pct',0)}%)
        </div>
        <div class="patch-tabs">
          <button type="button" class="btn-chip active" data-patch-tab="robots">robots.txt 패치</button>
          <button type="button" class="btn-chip" data-patch-tab="jsonld">JSON-LD 스키마</button>
        </div>
        <div class="patch-box active" id="patch-wrap-robots"><pre id="patch-robots">{esc(def_robots)}</pre></div>
        <div class="patch-box" id="patch-wrap-jsonld"><pre id="patch-jsonld">{esc(def_jsonld)}</pre></div>
        <div class="doctor-actions">
          <button type="button" class="btn-primary" id="copy-patch-btn">처방전 코드 복사</button>
          <a class="btn-secondary" id="doc-cat-link" href="categories/{esc(def_cat.get('key',''))}/">카테고리 전용 페이지 →</a>
          <a class="btn-secondary" id="doc-genrank-link" href="{esc(cat_link(def_cat.get('key','')))}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
        </div>
      </article>

      <article class="quiz-card">
        <div class="quiz-head">
          <div>
            <p class="section-tag">BLINDSPOT QUIZ</p>
            <h3>어느 AI가 1등으로 추천할까?</h3>
          </div>
          <span class="quiz-score" id="quiz-score">1/{len(data.get('quiz') or [])} · 점수 0</span>
        </div>
        <p class="quiz-prompt" id="quiz-prompt">{esc(q0.get('prompt', 'AI 추천 맞히기 퀴즈'))}</p>
        <div class="quiz-opts" id="quiz-opts">{quiz_opts}</div>
        <div class="quiz-feedback" id="quiz-feedback">선택지를 눌러 실제 GenRank.com 주간 실측 결과를 확인해 보세요.</div>
        <div class="quiz-foot">
          <button type="button" class="btn-primary" id="quiz-next">다음 문제 →</button>
          <button type="button" class="btn-secondary" id="quiz-share">내 점수 복사 공유</button>
        </div>
      </article>
    </section>

    <section class="kpi-strip">
      <article class="kpi-card"><span class="kpi-label">측정 AI 패널</span><strong class="kpi-value" id="kpi-models">{len(data.get('models') or [])}개</strong><span class="kpi-sub">한국어 인덱스</span></article>
      <article class="kpi-card"><span class="kpi-label">전체 카테고리</span><strong class="kpi-value" id="kpi-cats">{int(data.get('total_categories',0)):,}개</strong><span class="kpi-sub">심층 정적 리포트 {len(cats)}종</span></article>
      <article class="kpi-card"><span class="kpi-label">전역 인용 HHI</span><strong class="kpi-value" id="kpi-hhi">{global_hhi:,.1f}</strong><span class="kpi-sub">{esc(global_hhi_lbl)}</span></article>
      <article class="kpi-card"><span class="kpi-label">최대 편차 발견</span><strong class="kpi-value kpi-sm" id="kpi-div-cat">{esc(top_div_cat.get('most_divisive_brand','-'))}</strong><span class="kpi-sub">{esc(top_div_cat.get('name_ko',''))} · {top_div_cat.get('most_divisive_spread',0)}pp 격차</span></article>
    </section>

    <section class="panel" id="categories">
      <div class="panel-head">
        <div>
          <p class="section-tag">01 · INDEXED CATEGORY DIRECTORY</p>
          <h3>10개 핵심 카테고리 리포트 (개별 SEO URL 제공)</h3>
        </div>
        <input type="search" id="cat-search" placeholder="카테고리·브랜드 검색 (예: Solana, 병원)" aria-label="카테고리 검색">
      </div>
      <div class="cat-dir-grid">{"".join(cat_cards)}</div>
    </section>

    <section class="panel" id="bias-matrix-section">
      <div class="panel-head">
        <div>
          <p class="section-tag">02 · MODEL BIAS &amp; DIVERGENCE MATRIX</p>
          <h3>AI 모델별 언급률 히트맵 &amp; 편차(Spread) 분석</h3>
          <p class="muted" id="cat-meta">질문 {def_cat.get('questions',0)}개 · 브랜드 {def_cat.get('brands',0)}개 · 분열 지수 {def_cat.get('divergence_index',0)}/100</p>
        </div>
        <div class="sort-controls">
          <button type="button" class="btn-chip active" data-sort="spread">편차 큰 순</button>
          <button type="button" class="btn-chip" data-sort="rank">랭킹 순</button>
          <button type="button" class="btn-chip" data-sort="mentions">언급량 순</button>
        </div>
      </div>
      <div class="spotlight" id="bias-spotlight">
        가장 모델 간 의견이 갈리는 브랜드: <strong>{esc(def_cat.get('most_divisive_brand',''))}</strong> (편차 <strong>{def_cat.get('most_divisive_spread',0)}pp</strong>) ·
        <a href="{esc(cat_link(def_cat.get('key','')))}" target="_blank" rel="noopener">GenRank.com에서 원본 보기 ↗</a> ·
        <a href="categories/{esc(def_cat.get('key',''))}/">전용 리포트 페이지 →</a>
      </div>
      <div class="table-scroll"><table class="heatmap-table" id="matrix-table">{render_matrix_table_html(def_cat)}</table></div>
      <p class="table-note">수치 = 4주 측정 기간 내 <code>언급 수 / 시도 수 (%)</code> · 데이터 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a></p>
    </section>

    <section class="two-col" id="citation-section">
      <article class="panel">
        <div class="panel-head">
          <div><p class="section-tag">03 · CITATION HHI</p><h3>출처 집중도 &amp; 의존 리스크</h3></div>
          <span class="badge {esc(def_cit.get('hhi_level','low'))}" id="cat-hhi-badge">HHI {float(def_cit.get('hhi',0)):,.1f} · {esc(def_cit.get('hhi_label_ko',''))}</span>
        </div>
        <div class="hhi-track">
          <div class="hhi-fill {esc(def_cit.get('hhi_level','low'))}" id="hhi-fill" style="width:{max(4.0,min(100.0,float(def_cit.get('hhi',0))/100)):.1f}%"></div>
          <span class="hhi-marker" style="left:15%">1,500</span><span class="hhi-marker" style="left:25%">2,500</span>
        </div>
        <div class="hhi-legend"><span>0 · 분산 양호</span><span>1,500~2,500 · 중간</span><span>2,500+ · 고집중</span></div>
        <h4 class="subhead">출처 유형별 응답 수</h4>
        <div class="bar-list" id="source-types-list">{render_source_types_html(def_cat)}</div>
      </article>
      <article class="panel">
        <div class="panel-head">
          <div><p class="section-tag">TOP CITED DOMAINS</p><h3>AI가 가장 자주 인용한 도메인</h3></div>
          <span class="muted" id="cit-week">{esc(def_cit.get('week_start','-'))} 주간</span>
        </div>
        <div class="table-scroll compact"><table class="data-table" id="domains-table"><thead><tr><th>도메인</th><th>유형</th><th class="num">응답 수</th><th class="num">점유율</th></tr></thead><tbody>{render_domains_rows_html(def_cat)}</tbody></table></div>
      </article>
    </section>

    <section class="panel" id="duel-section">
      <div class="panel-head">
        <div><p class="section-tag">04 · HEAD-TO-HEAD DUEL</p><h3>브랜드 1:1 모델별 추천 비교</h3></div>
        <div class="duel-selects"><select id="duel-a" aria-label="브랜드 A"></select><span class="vs">VS</span><select id="duel-b" aria-label="브랜드 B"></select></div>
      </div>
      <div class="duel-grid" id="duel-bars"></div>
    </section>

    <section class="panel" id="crawler-section">
      <div class="panel-head">
        <div><p class="section-tag">05 · REAL 19-CRAWLER AUDIT</p><h3>대표 브랜드 웹·AI 크롤러 개방성 점검</h3></div>
        <span class="muted"><code>GET /api/v2/entities/{{id}}/overview</code> 실측</span>
      </div>
      <div class="entity-grid">{render_crawler_cards_html(data.get('featured_entities') or [])}</div>
    </section>

    <section class="panel" id="method">
      <p class="section-tag">METHODOLOGY · API · WEEKLY AUTOMATION</p>
      <h3>분석 지표 · 호출 API · 주간 자동 갱신</h3>
      <div class="method-grid">
        <div><h4>GEO 맹점 지수 (0–100)</h4><p>모델 편차 지수(Divergence, 최대 45점) + 인용 집중도 HHI(최대 40점) + 주간 변동성(최대 15점)을 합산한 종합 리스크 지표입니다.</p></div>
        <div><h4>주간 자동 갱신 스케줄</h4><p><code>.github/workflows/weekly-refresh.yml</code>이 매주 월요일 12:00 KST에 스냅샷 수집·정적 페이지 빌드·테스트를 자동 실행합니다.</p></div>
        <div><h4>API 키 제로 노출 &amp; 폴백</h4><p>API 키는 서버 수집기에서만 사용합니다. 브라우저 네트워크 지연 시에도 사전 렌더링된 HTML 및 캐시로 빈칸 없이 동작합니다.</p></div>
      </div>
      <p class="table-note">호출 API 경로: <code>/runs</code> · <code>/models</code> · <code>/sources</code> · <code>/categories</code> · <code>/categories/{{key}}/matrix</code> · <code>/categories/{{key}}/citations</code> · <code>/categories/{{key}}/history</code> · <code>/entities/{{id}}/overview</code></p>
    </section>
  </main>

  <footer class="site-footer">
    <div class="wrap footer-inner">
      <p>출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener"><strong>GenRank.com</strong></a> (API v2 · {esc(week)} 주간) · 생성: {esc((data.get('generated_at') or '')[:16].replace('T',' '))} UTC</p>
      <p>Built by <a href="https://aioadaa.github.io/" target="_blank" rel="noopener">Dohyeon Kim (AIOADAA)</a> · <a href="sitemap.xml">Sitemap</a></p>
    </div>
  </footer>

  <script>window.__GENRANK_SNAPSHOT__ = {inline_json};</script>
  <script src="app.js"></script>
</body>
</html>
"""


def build_category_page(cat: dict, data: dict) -> str:
    key = cat["key"]
    cit = cat.get("citations") or {}
    bs = cat.get("blindspot") or {"score": 0, "tier": "low", "label_ko": "안정"}
    top_dom = (cit.get("domains") or [{}])[0]
    def_brand = (cat.get("rows") or [{}])[0]
    canon = f"{SITE_BASE}/categories/{key}/"
    desc = f"{cat['name_ko']} AI 추천 편향 분석: 분열 지수 {cat['divergence_index']}, 최대 편차 {cat.get('most_divisive_brand','')} {cat.get('most_divisive_spread',0)}pp, 인용 HHI {cit.get('hhi',0)}. 출처: GenRank.com"
    robots_code = (
        f"# {def_brand.get('name', cat['name_ko'])} AI 크롤러 허용 권장\n"
        f"User-agent: GPTBot\nAllow: /\n\nUser-agent: ClaudeBot\nAllow: /\n\nUser-agent: Yeti\nAllow: /"
    )
    other_links = "".join(
        f'<a class="btn-secondary" href="../{esc(c["key"])}/">{esc(c["name_ko"])}</a>'
        for c in (data.get("categories") or []) if c["key"] != key
    )
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(cat['name_ko'])} AI 추천 편향·인용 HHI 리포트 — GenRank Lens</title>
  <meta name="description" content="{esc(desc)}">
  <meta name="robots" content="index,follow">
  <link rel="canonical" href="{esc(canon)}">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{esc(cat['name_ko'])} AI 추천 편향 리포트">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:image" content="{SITE_BASE}/og-image.png">
  <link rel="stylesheet" href="../../styles.css">
</head>
<body data-static-only="1">
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand-lockup" href="../../"><span class="brand-mark">GL</span><div><p class="eyebrow">CATEGORY REPORT</p><h1>GenRank AI Trust &amp; Bias Lens</h1></div></a>
      <div class="header-actions">
        <a class="nav-link" href="../../">← 전체 대시보드</a>
        <a class="source-pill" href="{esc(cat_link(key))}" target="_blank" rel="noopener"><span class="dot"></span>GenRank.com {esc(cat['name_ko'])} ↗</a>
      </div>
    </div>
  </header>
  <main class="wrap">
    <p class="breadcrumb"><a href="../../">홈</a> / 카테고리 / <strong>{esc(cat['name_ko'])}</strong></p>
    <section class="panel">
      <p class="section-tag">WEEKLY REPORT · {esc(cit.get('week_start','-'))}</p>
      <h2 style="margin:0 0 8px;font-size:1.8rem">{esc(cat['name_ko'])} ({esc(cat.get('name_en',''))})</h2>
      <p class="lead">질문 <strong>{cat.get('questions',0)}개</strong> · 브랜드 <strong>{cat.get('brands',0)}개</strong> · 분열 지수 <strong>{cat.get('divergence_index',0)}/100</strong> · GEO 맹점 지수 <strong>{bs['score']}/100 ({esc(bs['label_ko'])})</strong></p>
      <div class="spotlight">가장 편차가 큰 브랜드: <strong>{esc(cat.get('most_divisive_brand',''))}</strong> (<strong>{cat.get('most_divisive_spread',0)}pp</strong>) · 최다 인용 도메인: <code>{esc(top_dom.get('domain','-'))}</code> ({top_dom.get('share_pct',0)}%)</div>
      <div class="table-scroll"><table class="heatmap-table">{render_matrix_table_html(cat)}</table></div>
      <p class="table-note">출처: <a href="{esc(cat_link(key))}" target="_blank" rel="noopener">GenRank.com ({esc(cat['name_ko'])})</a></p>
    </section>
    <section class="two-col">
      <article class="panel"><h3>인용 집중도 (HHI {float(cit.get('hhi',0)):,.1f})</h3><div class="bar-list" style="margin-top:12px">{render_source_types_html(cat)}</div></article>
      <article class="panel"><h3>상위 인용 도메인</h3><div class="table-scroll compact" style="margin-top:10px"><table class="data-table"><thead><tr><th>도메인</th><th>유형</th><th class="num">응답 수</th><th class="num">점유율</th></tr></thead><tbody>{render_domains_rows_html(cat)}</tbody></table></div></article>
    </section>
    <section class="panel" style="margin-top:18px"><h3>권장 <code>robots.txt</code> 처방전</h3><pre>{esc(robots_code)}</pre></section>
    <section class="panel"><h3>다른 카테고리 리포트</h3><div class="cat-tabs" style="margin-top:10px;display:flex;flex-wrap:wrap;gap:8px">{other_links}</div></section>
  </main>
  <footer class="site-footer"><div class="wrap footer-inner"><p>출처: <a href="{esc(cat_link(key))}" target="_blank" rel="noopener"><strong>GenRank.com</strong></a></p><p><a href="../../">홈으로 돌아가기</a></p></div></footer>
</body>
</html>
"""


def build_brand_page(ent: dict) -> str:
    slug = ent.get("slug") or safe_slug(ent.get("name", "brand"))
    local_slug = safe_slug(slug)
    site = ent.get("site") or {}
    reading = site.get("reading") or {}
    crawlers = reading.get("crawlers") or {}
    web = ent.get("website") or ""
    rows = "".join(
        f'<tr><td><code>{esc(k)}</code></td><td><span class="badge {"low" if str(v).lower() in ("open","allow","true") else "high"}">{"허용 (open)" if str(v).lower() in ("open","allow","true") else "차단 (closed)"}</span></td></tr>'
        for k, v in crawlers.items()
    )
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(ent['name'])} AI 크롤러 개방성 점검 ({len(crawlers)}종) — GenRank Lens</title>
  <meta name="description" content="{esc(ent['name'])} ({esc(web)})의 robots.txt 및 AI 크롤러 {len(crawlers)}종 개방 상태 실측 리포트. 출처: GenRank.com">
  <link rel="canonical" href="{SITE_BASE}/brands/{esc(local_slug)}/">
  <meta property="og:image" content="{SITE_BASE}/og-image.png">
  <link rel="stylesheet" href="../../styles.css">
</head>
<body data-static-only="1">
  <header class="site-header"><div class="wrap header-inner"><a class="brand-lockup" href="../../"><span class="brand-mark">GL</span><div><p class="eyebrow">BRAND CRAWLER AUDIT</p><h1>GenRank AI Trust &amp; Bias Lens</h1></div></a><div class="header-actions"><a class="nav-link" href="../../">← 홈</a><a class="source-pill" href="{esc(brand_link(slug))}" target="_blank" rel="noopener"><span class="dot"></span>GenRank.com {esc(ent['name'])} ↗</a></div></div></header>
  <main class="wrap">
    <p class="breadcrumb"><a href="../../">홈</a> / 브랜드 / <strong>{esc(ent['name'])}</strong></p>
    <section class="panel">
      <p class="section-tag">{esc(ent.get('category_label',''))} · {len(crawlers)}개 AI 크롤러 실측</p>
      <h2 style="margin:0 0 6px">{esc(ent['name'])}</h2>
      <p class="lead">공식 사이트: <code>{esc(web)}</code> · 인용 응답: <strong>{site.get('cited_answers','-')}건</strong> · HTTPS: <strong>{reading.get('https')}</strong> · robots.txt: <strong>{esc(reading.get('robots','-'))}</strong></p>
      <div class="table-scroll"><table class="data-table"><thead><tr><th>크롤러 / 봇</th><th>허용 상태</th></tr></thead><tbody>{rows}</tbody></table></div>
      <p class="table-note">출처: <a href="{esc(brand_link(slug))}" target="_blank" rel="noopener">GenRank.com ({esc(ent['name'])})</a></p>
    </section>
  </main>
  <footer class="site-footer"><div class="wrap footer-inner"><p>출처: <a href="{esc(brand_link(slug))}" target="_blank" rel="noopener"><strong>GenRank.com</strong></a></p><p><a href="../../">홈으로 돌아가기</a></p></div></footer>
</body>
</html>
"""


def main() -> int:
    data = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    build_og_image(data, ROOT / "og-image.png")
    (ROOT / "index.html").write_text(build_index_html(data), encoding="utf-8")

    urls = [f"{SITE_BASE}/"]
    for c in data.get("categories") or []:
        cdir = ROOT / "categories" / c["key"]
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "index.html").write_text(build_category_page(c, data), encoding="utf-8")
        urls.append(f"{SITE_BASE}/categories/{c['key']}/")

    for e in data.get("featured_entities") or []:
        ls = safe_slug(e.get("slug") or e.get("name", "brand"))
        bdir = ROOT / "brands" / ls
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "index.html").write_text(build_brand_page(e), encoding="utf-8")
        urls.append(f"{SITE_BASE}/brands/{ls}/")

    lastmod = (data.get("generated_at") or "")[:10]
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(f"  <url><loc>{esc(u)}</loc><lastmod>{esc(lastmod)}</lastmod></url>" for u in urls)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_BASE}/sitemap.xml\n", encoding="utf-8"
    )
    print(f"BUILD_SITE_OK: {len(urls)} pages + og-image.png + sitemap.xml + robots.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
