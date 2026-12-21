"""Static Site Generator (v3.0) for AI 마케팅 예산 계산기 · AI Spend Mixer.

Zero blank placeholders, zero dummy domains (no example.com), 100% SSR HTML:
- index.html (Above-the-fold KRW budget calculator + 4 cross-model discoveries + 6x6 DNA + directory + crawler helper)
- categories/<key>/index.html (10 SEO-indexable category budget & matrix pages)
- brands/<slug>/index.html (3 measured enterprise 19-crawler audit pages)
- og-image.png (1200x630 editorial OpenGraph graphic)
- sitemap.xml & robots.txt
"""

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


def fmt_krw(n: int | float) -> str:
    return f"{round(float(n)):,}원"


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


def build_og_image(data: dict, model_dna: dict, pair_stats: dict, def_alloc: dict, out_path: Path) -> None:
    w, h = 1200, 630
    im = Image.new("RGB", (w, h), (247, 244, 238))
    draw = ImageDraw.Draw(im)
    draw.rectangle([0, 0, w, 14], fill=(20, 18, 16))
    draw.rectangle([0, h - 10, w, h], fill=(184, 58, 36))

    f_eye = pick_font(20)
    f_h1 = pick_font(54)
    f_sub = pick_font(26)
    f_kpi = pick_font(40)
    f_lbl = pick_font(19)

    week = (data.get("latest_run") or {}).get("week_start") or "-"
    draw.text((68, 56), "AI SPEND MIXER v3.0  ·  GENRANK.COM API v2", font=f_eye, fill=(184, 58, 36))
    draw.text((68, 86), f"출처: GenRank.com · {week} 주간 한국어 인덱스", font=f_lbl, fill=(90, 83, 74))

    draw.text((68, 152), "블로그에 몰빵한 마케팅 예산,", font=f_h1, fill=(20, 18, 16))
    draw.text((68, 222), f"매달 {round(def_alloc['wasted_krw'] / 10000):,}만 원 새고 있습니다.", font=f_h1, fill=(184, 58, 36))
    draw.text((68, 306), f"한국어 AI 6종 인용 {model_dna['total_responses']:,}건 DNA 분석 기반 6채널 원 단위 배분기", font=f_sub, fill=(75, 68, 60))

    # Stacked bar preview
    colors = {
        "portal": (184, 58, 36),
        "directory": (15, 92, 99),
        "social": (156, 101, 20),
        "media": (68, 83, 106),
        "public_official": (76, 100, 56),
        "community_commerce": (109, 61, 100),
    }
    x = 68
    bar_w = w - 136
    for b in def_alloc["buckets"]:
        bw = max(6, round((b["pct"] / 100.0) * bar_w))
        draw.rectangle([x, 376, min(68 + bar_w, x + bw), 416], fill=colors.get(b["key"], (100, 100, 100)))
        x += bw
    draw.rectangle([68, 376, 68 + bar_w, 416], outline=(20, 18, 16), width=2)

    items = [
        (f"{model_dna['portal_ratio']}배", "네이버 vs 클로드 포털 격차"),
        (f"{pair_stats['top1_pct']}%", "6개 AI 1위 추천 합의율"),
        (f"{model_dna['total_responses']:,}건", "모델별 실측 인용 표본"),
        ("10개 업종", "원 단위 즉시 계산기"),
    ]
    cw = bar_w // 4
    for i, (num, lbl) in enumerate(items):
        x0 = 68 + i * cw
        if i > 0:
            draw.line([x0 - 12, 468, x0 - 12, 558], fill=(207, 199, 184), width=2)
        draw.text((x0, 468), num, font=f_kpi, fill=(20, 18, 16))
        draw.text((x0, 524), lbl, font=f_lbl, fill=(90, 83, 74))

    im.save(out_path)


def render_alloc_table_html(alloc: dict) -> str:
    rows = []
    for b in alloc["buckets"]:
        dom_str = " · ".join(esc(x) for x in b["domains"]) if b["domains"] else "업종 상위 인용 출처 연계"
        d_cls = "delta-up" if b["delta_pp"] > 0.4 else ("delta-down" if b["delta_pp"] < -0.4 else "")
        d_str = f"+{b['delta_pp']}pp" if b["delta_pp"] > 0 else f"{b['delta_pp']}pp"
        rows.append(
            f'<tr>'
            f'<td><span class="swatch c-{esc(b["key"])}"></span><strong>{esc(b["label"])}</strong>'
            f'<span class="dom-hint">핵심 출처: {dom_str}</span></td>'
            f'<td class="num">{b["pct"]:.1f}%</td>'
            f'<td class="num"><strong>{fmt_krw(b["krw"])}</strong></td>'
            f'<td class="num {d_cls}">{d_str}</td>'
            f'</tr>'
        )
    rows.append(
        f'<tr class="total-row"><td>합계 (정확히 일치)</td><td class="num">100.0%</td>'
        f'<td class="num">{fmt_krw(alloc["total_krw"])}</td><td class="num">TVD {alloc["wasted_pct"]}%</td></tr>'
    )
    return "".join(rows)


def render_alloc_bar_html(alloc: dict) -> str:
    segs = []
    for b in alloc["buckets"]:
        lbl = f'<span>{b["pct"]}%</span>' if b["pct"] >= 12 else ""
        segs.append(
            f'<div class="seg c-{esc(b["key"])}" style="width:{b["pct"]}%" '
            f'title="{esc(b["label"])} {b["pct"]}% ({fmt_krw(b["krw"])})">{lbl}</div>'
        )
    return "".join(segs)


def render_dna_table_html(model_dna: dict) -> str:
    order = [
        "serpapi/naver-ai-overview",
        "serpapi/naver-ai-mode",
        "serpapi/google-ai-overview",
        "google/gemini-3.5-flash-lite",
        "anthropic/claude-haiku-5.5",
        "openai/gpt-6-luna",
    ]
    models_map = model_dna.get("models") or {}
    ordered_ids = [m for m in order if m in models_map] + [m for m in models_map if m not in order]
    rows = []
    for mid in ordered_ids:
        info = models_map[mid]
        pct = info.get("pct") or {}
        rows.append(
            f'<tr>'
            f'<td><strong>{esc(info["label"])}</strong></td>'
            f'<td class="num">{info["total_responses"]:,}</td>'
            f'<td class="num">{pct.get("portal", 0.0):.1f}%</td>'
            f'<td class="num">{pct.get("directory", 0.0):.1f}%</td>'
            f'<td class="num">{pct.get("social", 0.0):.1f}%</td>'
            f'<td class="num">{pct.get("media", 0.0):.1f}%</td>'
            f'<td class="num">{pct.get("public", 0.0):.1f}%</td>'
            f'<td class="num">{pct.get("shopping", 0.0):.1f}%</td>'
            f'</tr>'
        )
    return "".join(rows)


def render_kingmaker_rows_html(domains: list[dict]) -> str:
    rows = []
    for d in domains[:10]:
        cats_short = ", ".join(d["cats"][:4]) + (" 외" if len(d["cats"]) > 4 else "")
        note = " (AI 인용 피드백 루프)" if d["domain"] == "genrank.com" else ""
        rows.append(
            f'<tr>'
            f'<td><strong>{esc(d["domain"])}</strong>{esc(note)}</td>'
            f'<td>{esc(TYPE_KO.get(d["type"], d["type"]))}</td>'
            f'<td class="num"><strong>{d["cat_count"]}/10</strong></td>'
            f'<td class="num">{d["global_responses"]:,}</td>'
            f'<td>{esc(cats_short)}</td>'
            f'</tr>'
        )
    return "".join(rows)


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
                fg = "#fffdfa" if rt / scale >= 0.62 else "#141210"
                tds.append(f'<td class="cell" style="background:rgba(15,92,99,{alpha:.2f});color:{fg}">{rt}%</td>')
        sp = float((r.get("stats") or {}).get("spread", 0))
        sp_cls = "spread-high" if sp >= 12 else ("spread-mid" if sp >= 6 else "spread-low")
        b_url = brand_link(r.get("slug") or r.get("name") or "")
        body.append(
            f'<tr><td class="num">{r.get("rank") or "-"}</td>'
            f'<td><a href="{esc(b_url)}" target="_blank" rel="noopener"><strong>{esc(r.get("name"))}</strong></a></td>'
            f'{"".join(tds)}'
            f'<td class="num">{(r.get("stats") or {}).get("mean", 0)}%</td>'
            f'<td class="num"><span class="spread-pill {sp_cls}">{sp}pp</span></td></tr>'
        )
    return f'<thead><tr><th>#</th><th>브랜드</th>{head}<th class="num">평균</th><th class="num">편차</th></tr></thead><tbody>{"".join(body)}</tbody>'


def build_index_html(data: dict, model_dna: dict, pair_stats: dict, kingmakers: list[dict]) -> str:
    cats = data.get("categories") or []
    week = (data.get("latest_run") or {}).get("week_start") or "-"
    questions_tot = (data.get("latest_run") or {}).get("questions_total") or 0
    default_key = "services-health"
    def_cat = next((c for c in cats if c["key"] == default_key), cats[0] if cats else {})
    all_mids = list((model_dna.get("models") or {}).keys())
    def_alloc = analytics.compute_budget_allocation(def_cat, model_dna, all_mids, 300, "blog_heavy")

    cat_options = "".join(
        f'<option value="{esc(c["key"])}"{" selected" if c["key"] == def_cat.get("key") else ""}>{esc(c["name_ko"])} (최대 편차 {c.get("most_divisive_spread", 0)}pp)</option>'
        for c in cats
    )
    habit_options = "".join(
        f'<option value="{esc(k)}"{" selected" if k == "blog_heavy" else ""}>{esc(v[0])}</option>'
        for k, v in analytics.HABIT_PROFILES.items()
    )
    model_checks = "".join(
        f'<label class="mchk"><span class="mchk-left">'
        f'<input type="checkbox" name="ai-model" value="{esc(mid)}" checked />'
        f'<span>{esc(info["label"])}</span></span>'
        f'<small>포털 {info["pct"].get("portal", 0.0):.1f}%</small></label>'
        for mid, info in (model_dna.get("models") or {}).items()
    )

    dir_rows = []
    for c in cats:
        doms = ((c.get("citations") or {}).get("domains") or [])
        top_dom = doms[0]["domain"] if doms else "-"
        alloc_300 = analytics.compute_budget_allocation(c, model_dna, all_mids, 300, "blog_heavy")
        search_tok = f"{c['name_ko']} {c.get('name_en','')} {c['key']} {c.get('most_divisive_brand','')} {top_dom}"
        dir_rows.append(
            f'<tr data-search="{esc(search_tok)}">'
            f'<td><a href="categories/{esc(c["key"])}/"><strong>{esc(c["name_ko"])}</strong></a></td>'
            f'<td class="num">{c.get("most_divisive_brand","")} ({c.get("most_divisive_spread",0)}pp)</td>'
            f'<td class="num">{fmt_krw(alloc_300["wasted_krw"])}</td>'
            f'<td>{esc(top_dom)}</td>'
            f'<td class="num"><a href="categories/{esc(c["key"])}/">업종 계산표 →</a> · '
            f'<a href="{esc(cat_link(c["key"]))}" target="_blank" rel="noopener">GenRank ↗</a></td>'
            f'</tr>'
        )

    entities = data.get("featured_entities") or []
    entity_rows = []
    sample_btns = []
    for e in entities:
        site = e.get("site") or {}
        crawlers = (site.get("reading") or {}).get("crawlers") or {}
        blocked = [k for k, v in crawlers.items() if str(v).lower() not in ("open", "allow", "true")]
        open_n = len(crawlers) - len(blocked)
        web = e.get("website") or ""
        local_slug = safe_slug(e.get("slug") or e.get("name") or "brand")
        badge = f'<span class="ctag allow">허용 {open_n}/{len(crawlers)}</span>'
        if blocked:
            badge += f'<span class="ctag block">차단: {esc(", ".join(blocked))}</span>'
        entity_rows.append(
            f'<div class="entity-row"><div>'
            f'<strong><a href="brands/{esc(local_slug)}/">{esc(e["name"])}</a></strong> '
            f'<span class="mono">({esc(web)})</span> · '
            f'<a href="{esc(brand_link(e.get("slug") or e["name"]))}" target="_blank" rel="noopener">GenRank 원본 ↗</a>'
            f'</div><div>{badge}</div></div>'
        )
        if web:
            sample_btns.append(f'<button type="button" class="ghost-btn sample-dom-btn" data-domain="{esc(web)}">{esc(web)}</button>')

    p_opp = pair_stats.get("most_opposite") or {"label1": "-", "label2": "-", "r": 0, "mad_pp": 0}
    p_sim = pair_stats.get("most_similar") or {"label1": "-", "label2": "-", "r": 0, "mad_pp": 0}

    payload = dict(data)
    payload["model_dna"] = model_dna
    inline_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>AI 마케팅 예산 계산기 · AI Spend Mixer | 출처: GenRank.com</title>
  <meta name="description" content="한국어 AI 6종 인용 {model_dna['total_responses']:,}건(출처: GenRank.com)을 분석해 블로그 몰빵 시 매달 새는 광고비를 원 단위로 계산하고 6채널 예산표를 만들어 주는 실무 시뮬레이터." />
  <link rel="canonical" href="{SITE_BASE}/" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="AI 마케팅 예산 계산기 · AI Spend Mixer (GenRank v3.0)" />
  <meta property="og:description" content="네이버 블로그에 80% 몰빵하면 매달 얼마를 허공에 쓸까? AI 6종 인용 {model_dna['total_responses']:,}건 기반 원 단위 배분기." />
  <meta property="og:url" content="{SITE_BASE}/" />
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="{SITE_BASE}/og-image.png" />
  <link rel="stylesheet" href="styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong>AI SPEND MIXER</strong>
        <span>출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> API v2 · v3.0</span>
      </div>
      <nav class="masthead-nav" aria-label="주요 섹션">
        <a href="#calculator">예산 계산기</a>
        <a href="#findings">4대 실측 발견</a>
        <a href="#dna">AI 채널 DNA</a>
        <a href="#directory">10개 업종표</a>
        <a href="#crawler">robots.txt</a>
      </nav>
    </header>

    <div class="status-strip">
      <span>최신 측정 주: <strong>{esc(week)}</strong> · 전국 한국어 질문 <strong>{questions_tot:,}개</strong> · API 키 비노출 정적 구조</span>
      <span>소상공인·병원·브랜드 마케터가 <strong>월 예산 집행 직전</strong> 30초 만에 점검</span>
    </div>

    <div id="snapshot-loading-banner" class="banner loading" role="status" hidden>
      <span>최신 주간 인덱스를 확인하는 중입니다. 아래 계산기는 사전 검증된 {esc(week)} 데이터로 즉시 사용 가능합니다.</span>
    </div>
    <div id="snapshot-error-banner" class="banner" role="alert" hidden>
      <span>실시간 스냅샷 갱신에 실패했습니다. 사전 검증된 <strong>{esc(week)} 오프라인 인덱스</strong>로 정상 계산 중입니다.</span>
      <button type="button" id="btn-retry-fetch" class="ghost-btn">다시 시도</button>
    </div>

    <section class="hero">
      <p class="eyebrow">소상공인 · 병원 · 브랜드 마케터용 AI 예산 점검표</p>
      <h1>블로그에 몰빵한 월 예산,<br /><em>매달 얼마가 허공에 새고 있을까?</em></h1>
      <p class="hero-lead">
        한국어 AI 6종이 실제로 인용한 <strong>{model_dna['total_responses']:,}건의 출처 데이터</strong>(출처: GenRank.com)로 계산합니다.
        업종과 월 예산을 고르면 채널별 권장 금액(1원 오차 없음)과 기획서·CSV가 바로 나옵니다.
      </p>
      <div class="hero-meta-row">
        <div class="stat-line"><span class="val">{model_dna['portal_ratio']}배</span><span class="lbl">네이버 vs 클로드 포털 의존 격차</span></div>
        <div class="stat-line"><span class="val">{pair_stats['top1_pct']}%</span><span class="lbl">10개 업종 AI 1위 추천 합의율</span></div>
        <div class="stat-line"><span class="val">{model_dna['total_responses']:,}건</span><span class="lbl">분석된 AI 인용 응답 표본</span></div>
        <div class="stat-line"><span class="val">{esc(week)}</span><span class="lbl">최신 GenRank.com 측정 주</span></div>
      </div>
    </section>

    <section id="calculator" class="workbench" aria-label="AI 마케팅 예산 배분 계산기">
      <div class="wb-controls">
        <p class="section-kicker">01 · 내 상황 입력</p>
        <div class="field">
          <label for="calc-category">내 업종 / 카테고리</label>
          <select id="calc-category">{cat_options}</select>
        </div>

        <div class="field">
          <div class="budget-head">
            <label for="calc-budget" style="margin:0">월 마케팅 예산</label>
            <strong id="budget-display">300만 원</strong>
          </div>
          <input type="range" id="calc-budget" min="50" max="3000" step="10" value="300" />
          <div class="preset-row">
            <button type="button" class="preset-btn" data-budget="100">100만</button>
            <button type="button" class="preset-btn active" data-budget="300">300만</button>
            <button type="button" class="preset-btn" data-budget="1000">1,000만</button>
            <button type="button" class="preset-btn" data-budget="3000">3,000만</button>
          </div>
        </div>

        <div class="field">
          <label for="calc-habit">현재 예산 쓰는 습관 (비교 기준)</label>
          <select id="calc-habit">{habit_options}</select>
        </div>

        <div class="field">
          <span class="field-label">노출을 노릴 AI 엔진 (복수 선택)</span>
          <div class="model-checks">{model_checks}</div>
          <p id="model-empty-warn" style="margin:6px 0 0;font-size:12px;color:#9d2b18" hidden>최소 1개 이상의 AI 엔진을 선택하세요.</p>
        </div>
      </div>

      <div class="wb-output">
        <p class="section-kicker">02 · 실시간 6채널 배분 영수증 (출처: GenRank.com)</p>
        <div class="verdict-row">
          <div class="verdict-main">
            <h2 id="verdict-title">{esc(def_cat.get('name_ko',''))} · 월 300만 원 AI 맞춤 배분</h2>
            <p id="verdict-sub">선택 AI 6종(60%) + 업종 실측 인용(40%) · 비교 기준: 블로그 몰빵 (80%)</p>
          </div>
          <div class="waste-box">
            <span class="w-lbl">현재 습관 기준 월 낭비 추정액</span>
            <span class="w-num" id="waste-krw">{fmt_krw(def_alloc['wasted_krw'])}</span>
            <span class="w-sub" id="waste-sub">월 예산의 {def_alloc['wasted_pct']}%가 AI 실측 인용 비중과 어긋납니다</span>
          </div>
        </div>

        <div id="alloc-bar" class="stack-bar" role="img" aria-label="6채널 예산 비중 막대">{render_alloc_bar_html(def_alloc)}</div>

        <div class="table-scroll">
          <table class="ledger">
            <thead>
              <tr>
                <th>채널 · 핵심 인용 출처</th>
                <th class="num">비중</th>
                <th class="num">월 권장 예산</th>
                <th class="num">습관 대비</th>
              </tr>
            </thead>
            <tbody id="alloc-tbody">{render_alloc_table_html(def_alloc)}</tbody>
          </table>
        </div>

        <div class="action-bar">
          <button type="button" id="btn-dl-md" class="primary-btn">기획서 다운로드 (.md)</button>
          <button type="button" id="btn-dl-csv" class="ghost-btn">예산표 저장 (.csv)</button>
          <button type="button" id="btn-copy-link" class="ghost-btn">시뮬레이션 링크 복사</button>
          <button type="button" id="btn-save-plan" class="ghost-btn">이번 주 기준안 저장</button>
          <span id="action-toast" class="toast" aria-live="polite"></span>
        </div>
        <div id="saved-diff-note" class="diff-note" hidden></div>
      </div>
    </section>

    <section id="findings" class="ed-section">
      <h2>단순 순위표에서는 안 보이던 4가지 실측 발견</h2>
      <p class="sub">전역 인용 {model_dna['total_responses']:,}건과 10개 업종 120개 브랜드-행 교차 분석 결과입니다. 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a></p>
      <div class="findings-grid">
        <article class="finding">
          <div class="f-num">{model_dna['portal_ratio']}배</div>
          <h3>네이버 AI vs 클로드 포털 의존 격차</h3>
          <p><code>{esc((model_dna.get('portal_max') or {}).get('label',''))}</code>의 포털 출처 비중은 <strong>{(model_dna.get('portal_max') or {}).get('pct',0):.1f}%</strong>인데 <code>{esc((model_dna.get('portal_min') or {}).get('label',''))}</code>는 <strong>{(model_dna.get('portal_min') or {}).get('pct',0):.1f}%</strong>뿐입니다. 같은 예산 전략으로는 둘 다 잡을 수 없습니다.</p>
        </article>
        <article class="finding">
          <div class="f-num teal">43.2% vs 43.5%</div>
          <h3>같은 네이버 안에서도 정반대 출처 소비</h3>
          <p><code>네이버 AI 브리핑</code>은 포털(<strong>43.2%</strong>) 위주지만, <code>네이버 AI 탭</code>은 디렉토리(<strong>43.5%</strong>)와 쇼핑(<strong>11.8%</strong>)을 주로 읽습니다. 블로그와 플레이스 예산을 분리해야 합니다.</p>
        </article>
        <article class="finding">
          <div class="f-num">{pair_stats['top1_pct']}%</div>
          <h3>10개 업종 AI 1위 추천 합의율 ({pair_stats['top1_agree']}/{pair_stats['top1_total']}쌍)</h3>
          <p>40%는 1위가 갈립니다. 가장 다른 쌍은 <strong>{esc(p_opp['label1'])} ↔ {esc(p_opp['label2'])}</strong> (<code>r={p_opp['r']:+.3f}</code>, 평균 {p_opp['mad_pp']}pp), 가장 비슷한 쌍은 <strong>{esc(p_sim['label1'])} ↔ {esc(p_sim['label2'])}</strong> (<code>r={p_sim['r']:+.3f}</code>)입니다.</p>
        </article>
        <article class="finding">
          <div class="f-num teal">전역 4위</div>
          <h3>AI 인용 피드백 루프: genrank.com 자체 인용</h3>
          <p><code>blog.naver.com</code>(11,010건, 10/10 업종) 다음으로 <code>genrank.com</code>이 <strong>3,379건(10/10 업종)</strong> 인용되며 전역 4위에 올랐습니다. 측정 인덱스가 다시 AI 추천의 근거가 됩니다.</p>
        </article>
      </div>
    </section>

    <section id="dna" class="ed-section">
      <h2>AI 6종 출처 채널 DNA ({model_dna['total_responses']:,}건 실측)</h2>
      <p class="sub">각 AI가 답변 근거로 실제로 끌어온 도메인 유형 비율입니다. 위 계산기의 AI 체크박스를 껐다 켜면 이 비중이 즉시 반영됩니다.</p>
      <div class="table-scroll">
        <table class="ledger">
          <thead>
            <tr>
              <th>AI 엔진</th>
              <th class="num">인용 응답 수</th>
              <th class="num">포털</th>
              <th class="num">디렉토리</th>
              <th class="num">소셜</th>
              <th class="num">미디어</th>
              <th class="num">공공</th>
              <th class="num">쇼핑</th>
            </tr>
          </thead>
          <tbody>{render_dna_table_html(model_dna)}</tbody>
        </table>
      </div>

      <h3 style="margin:26px 0 8px;font-size:17px">여러 업종을 동시에 좌우하는 킹메이커 도메인</h3>
      <div class="table-scroll">
        <table class="ledger">
          <thead>
            <tr>
              <th>도메인</th>
              <th>유형</th>
              <th class="num">등장 업종</th>
              <th class="num">전역 인용</th>
              <th>주요 영향 업종</th>
            </tr>
          </thead>
          <tbody>{render_kingmaker_rows_html(kingmakers)}</tbody>
        </table>
      </div>
    </section>

    <section id="directory" class="ed-section">
      <h2>10개 업종별 300만 원 기본 배분표 & 리포트</h2>
      <p class="sub">각 업종 링크는 검색엔진이 바로 읽는 정적 HTML 페이지이며, GenRank.com 원본 카테고리로 직접 연결됩니다.</p>
      <div class="filter-row">
        <input type="search" id="dir-search" placeholder="업종·브랜드·도메인 검색 (예: 의료, 이케아, youtube)" aria-label="업종 검색" />
        <span id="dir-count" style="font-size:12px;color:var(--muted)">{len(cats)} / {len(cats)}개 업종 표시</span>
      </div>
      <div class="table-scroll">
        <table class="ledger">
          <thead>
            <tr>
              <th>업종</th>
              <th class="num">최대 편차 브랜드</th>
              <th class="num">300만 몰빵 낭비</th>
              <th>1위 인용 출처</th>
              <th class="num">바로가기</th>
            </tr>
          </thead>
          <tbody id="dir-tbody">{''.join(dir_rows)}</tbody>
        </table>
      </div>
      <div id="dir-empty" class="empty-state" hidden>
        <p>일치하는 업종이나 도메인이 없습니다. 다른 키워드로 다시 찾아보세요.</p>
        <button type="button" id="dir-reset-btn" class="ghost-btn">검색 초기화</button>
      </div>
    </section>

    <section id="crawler" class="ed-section">
      <h2>내 도메인 AI 크롤러 허용 `robots.txt` 도우미</h2>
      <p class="sub">임시 주소 없이 실제 운영 도메인을 직접 넣거나, GenRank.com이 19종 크롤러를 실측한 대표 기업 버튼을 눌러 확인하세요.</p>
      <div class="crawler-bench">
        <div>
          <div class="field">
            <label for="domain-input">운영 중인 도메인 입력</label>
            <input type="text" id="domain-input" placeholder="실제 도메인 입력 (예: mycompany.co.kr 형태)" autocomplete="off" />
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px">{''.join(sample_btns)}</div>
          <div class="entity-list">{''.join(entity_rows)}</div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
            <span class="field-label" style="margin:0">생성된 robots.txt 초안</span>
            <button type="button" id="btn-copy-robots" class="ghost-btn" disabled>복사</button>
          </div>
          <pre id="robots-output" class="code-out"></pre>
        </div>
      </div>
    </section>

    <footer class="footer">
      <span>데이터 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> API v2 ({esc(week)} 주간 인덱스) · 모든 수치는 정적 사전 렌더링되어 장애 시에도 표시됩니다.</span>
      <span>제작: Dohyeon Kim (<a href="https://aioadaa.github.io/" target="_blank" rel="noopener">AIOADAA</a>) · <a href="https://github.com/AIOADAA/genrank-audit-lens" target="_blank" rel="noopener">GitHub</a></span>
    </footer>
  </div>

  <script>window.__GENRANK_SNAPSHOT__ = {inline_json};</script>
  <script src="app.js"></script>
</body>
</html>
"""


def build_category_page(cat: dict, data: dict, model_dna: dict) -> str:
    week = (data.get("latest_run") or {}).get("week_start") or "-"
    all_mids = list((model_dna.get("models") or {}).keys())
    alloc = analytics.compute_budget_allocation(cat, model_dna, all_mids, 300, "blog_heavy")
    key = cat["key"]
    doms = (cat.get("citations") or {}).get("domains") or []
    dom_rows = "".join(
        f'<tr><td><strong>{esc(d["domain"])}</strong></td>'
        f'<td>{esc(TYPE_KO.get(d.get("type",""), d.get("type","")))}</td>'
        f'<td class="num">{int(d.get("answers",0)):,}</td>'
        f'<td class="num">{d.get("share_pct",0)}%</td></tr>'
        for d in doms[:12]
    ) or '<tr><td colspan="4">인용 도메인 데이터 없음</td></tr>'
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(cat['name_ko'])} AI 마케팅 예산표 · AI Spend Mixer | 출처: GenRank.com</title>
  <meta name="description" content="{esc(cat['name_ko'])} 업종에서 월 300만 원을 블로그 몰빵 시 낭비 추정액 {fmt_krw(alloc['wasted_krw'])}. AI 6종 추천 편차와 상위 인용 도메인 실측 리포트." />
  <link rel="canonical" href="{SITE_BASE}/categories/{esc(key)}/" />
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <link rel="stylesheet" href="../../styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong><a href="../../" style="color:var(--ink)">AI SPEND MIXER</a></strong>
        <span>출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · {esc(week)}</span>
      </div>
      <nav class="masthead-nav">
        <a href="../../?cat={esc(key)}">이 업종으로 계산기 열기 →</a>
        <a href="{esc(cat_link(key))}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
      </nav>
    </header>
    <section class="hero">
      <p class="eyebrow">업종별 AI 예산 리포트 · {esc(cat.get('name_en',''))}</p>
      <h1>{esc(cat['name_ko'])} — 300만 원 몰빵 시<br /><em>매달 {fmt_krw(alloc['wasted_krw'])}</em> 낭비 추정</h1>
      <p class="hero-lead">최대 편차 브랜드 <strong>{esc(cat.get('most_divisive_brand',''))} ({cat.get('most_divisive_spread',0)}pp)</strong> · 모델 분열 지수 {cat.get('divergence_index',0)} · 인용 HHI {(cat.get('citations') or {}).get('hhi',0)}</p>
    </section>
    <section class="ed-section">
      <h2>월 300만 원 권장 6채널 예산 배분</h2>
      <div class="stack-bar">{render_alloc_bar_html(alloc)}</div>
      <div class="table-scroll">
        <table class="ledger">
          <thead><tr><th>채널 · 핵심 인용 출처</th><th class="num">비중</th><th class="num">월 권장 예산</th><th class="num">습관 대비</th></tr></thead>
          <tbody>{render_alloc_table_html(alloc)}</tbody>
        </table>
      </div>
    </section>
    <section class="ed-section">
      <h2>AI 6종 브랜드 추천율 매트릭스</h2>
      <div class="table-scroll"><table class="ledger">{render_matrix_table_html(cat)}</table></div>
    </section>
    <section class="ed-section">
      <h2>이 업종 상위 인용 출처 도메인</h2>
      <div class="table-scroll">
        <table class="ledger">
          <thead><tr><th>도메인</th><th>유형</th><th class="num">인용 응답</th><th class="num">비중</th></tr></thead>
          <tbody>{dom_rows}</tbody>
        </table>
      </div>
    </section>
    <footer class="footer">
      <span>출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> ({esc(week)})</span>
      <a href="../../">← 전체 계산기로 돌아가기</a>
    </footer>
  </div>
</body>
</html>
"""


def build_brand_page(entity: dict, data: dict) -> str:
    week = (data.get("latest_run") or {}).get("week_start") or "-"
    slug = entity.get("slug") or entity.get("name") or "brand"
    site = entity.get("site") or {}
    crawlers = (site.get("reading") or {}).get("crawlers") or {}
    rows = "".join(
        f'<tr><td><code>{esc(k)}</code></td>'
        f'<td><span class="ctag {"allow" if str(v).lower() in ("open","allow","true") else "block"}">'
        f'{"허용" if str(v).lower() in ("open","allow","true") else "차단"}</span></td></tr>'
        for k, v in crawlers.items()
    ) or '<tr><td colspan="2">크롤러 점검 정보 없음</td></tr>'
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(entity['name'])} AI 크롤러 실측 ({len(crawlers)}종) | 출처: GenRank.com</title>
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <link rel="stylesheet" href="../../styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong><a href="../../" style="color:var(--ink)">AI SPEND MIXER</a></strong>
        <span>출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · {esc(week)}</span>
      </div>
      <nav class="masthead-nav">
        <a href="../../#crawler">robots.txt 도우미</a>
        <a href="{esc(brand_link(slug))}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
      </nav>
    </header>
    <section class="hero">
      <p class="eyebrow">19종 AI 크롤러 실측 점검</p>
      <h1>{esc(entity['name'])} ({esc(entity.get('website',''))})</h1>
      <p class="hero-lead">{esc(entity.get('category_label',''))} · 인용 응답 {site.get('cited_answers', 0)}건 · 측정 기준 주 {esc(week)}</p>
    </section>
    <section class="ed-section">
      <div class="table-scroll">
        <table class="ledger">
          <thead><tr><th>AI 크롤러</th><th>robots.txt 상태</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
    </section>
    <footer class="footer">
      <span>출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a></span>
      <a href="../../">← 전체 계산기로 돌아가기</a>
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
    kingmakers = analytics.compute_cross_category_domains(data.get("categories") or [], data.get("global_sources") or {})

    cats = data.get("categories") or []
    def_cat = next((c for c in cats if c["key"] == "services-health"), cats[0] if cats else {})
    def_alloc = analytics.compute_budget_allocation(def_cat, model_dna, list(model_dna["models"].keys()), 300, "blog_heavy")

    (ROOT / "index.html").write_text(build_index_html(data, model_dna, pair_stats, kingmakers), encoding="utf-8")
    build_og_image(data, model_dna, pair_stats, def_alloc, ROOT / "og-image.png")

    urls = [f"{SITE_BASE}/"]
    for c in cats:
        cdir = ROOT / "categories" / c["key"]
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "index.html").write_text(build_category_page(c, data, model_dna), encoding="utf-8")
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
    print(f"BUILT v3.0 OK: {len(urls)} pages, og-image.png, sitemap.xml, robots.txt")


if __name__ == "__main__":
    build_all()
