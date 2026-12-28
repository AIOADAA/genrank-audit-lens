"""Static Site Generator (v6.0) for 둘에게 물어봐 · Ask-Two-AIs (GenRank Audit Lens).

Zero-overlap consumer decision safeguard:
- index.html (blind test + bias receipt + second-opinion prescription and evidence)
- categories/<key>/index.html (10 SEO-indexable decision pages with full meta/OG + inline GenRank links)
- brands/<slug>/index.html (3 measured enterprise 19-crawler pages with FULL unique meta/canonical/OG tags)
- og-image.png (1200x630 crisp editorial graphic)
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


def build_og_image(data: dict, model_dna: dict, split_sum: dict, out_path: Path) -> None:
    w, h = 1200, 630
    im = Image.new("RGB", (w, h), (250, 248, 244))
    draw = ImageDraw.Draw(im)
    draw.rectangle([0, 0, w, 14], fill=(18, 18, 18))
    draw.rectangle([0, h - 10, w, h], fill=(190, 18, 60))

    f_eye = pick_font(20)
    f_h1 = pick_font(54)
    f_sub = pick_font(26)
    f_kpi = pick_font(42)
    f_lbl = pick_font(19)

    week = (data.get("latest_run") or {}).get("week_start") or "2026-12-20"
    draw.text((68, 56), "ASK-TWO-AIS v6.0  ·  10초 AI 편향 영수증", font=f_eye, fill=(190, 18, 60))
    draw.text((68, 86), f"출처: GenRank.com · {week} 한국어 주간 인덱스", font=f_lbl, fill=(86, 82, 75))

    draw.text((68, 160), "GPT는 일본, 네이버는 베트남", font=f_h1, fill=(18, 18, 18))
    draw.text((68, 232), "AI 하나만 믿고 결제하실 건가요?", font=f_h1, fill=(190, 18, 60))
    draw.text((68, 320), "방금 물어본 AI와 수학적으로 정반대인 짝꿍 AI를 즉시 매칭합니다.", font=f_sub, fill=(75, 70, 62))

    # Split visual comparison badges
    draw.rectangle([68, 386, 540, 444], fill=(18, 18, 18))
    draw.text((88, 398), "GPT · Claude · Google  →  일본", font=pick_font(24), fill=(255, 255, 255))
    draw.rectangle([564, 386, 1132, 444], fill=(29, 78, 216))
    draw.text((584, 398), "네이버 AI · Gemini  →  베트남  (3 : 3)", font=pick_font(24), fill=(255, 255, 255))

    items = [
        (f"{split_sum['split_count']}/{split_sum['total_categories']}", "1위 추천이 갈린 분야"),
        (f"{model_dna['portal_ratio']}배", "네이버 vs GPT 포털 격차"),
        (f"{model_dna['total_responses']:,}건", "실측 인용 출처 표본"),
        ("캘린더 .ics", "다음 주 재검증 알림"),
    ]
    cw = (w - 136) // 4
    for i, (num, lbl) in enumerate(items):
        x0 = 68 + i * cw
        if i > 0:
            draw.line([x0 - 12, 480, x0 - 12, 566], fill=(216, 210, 198), width=2)
        draw.text((x0, 480), num, font=f_kpi, fill=(18, 18, 18))
        draw.text((x0, 536), lbl, font=f_lbl, fill=(86, 82, 75))

    im.save(out_path)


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
    ids = [m for m in order if m in models_map] + [m for m in models_map if m not in order]
    rows = []
    for mid in ids:
        info = models_map[mid]
        pct = info.get("pct") or {}
        cnt = info.get("counts") or {}
        rows.append(
            f'<tr>'
            f'<td><strong>{esc(info["label"])}</strong></td>'
            f'<td class="num">{info["total_responses"]:,}건</td>'
            f'<td class="num">{pct.get("portal", 0.0):.1f}% ({cnt.get("portal", 0):,})</td>'
            f'<td class="num">{pct.get("directory", 0.0):.1f}% ({cnt.get("directory", 0):,})</td>'
            f'<td class="num">{pct.get("social", 0.0):.1f}% ({cnt.get("social", 0):,})</td>'
            f'<td class="num">{pct.get("media", 0.0):.1f}% ({cnt.get("media", 0):,})</td>'
            f'<td class="num">{pct.get("public", 0.0):.1f}% ({cnt.get("public", 0):,})</td>'
            f'<td class="num">{pct.get("shopping", 0.0):.1f}% ({cnt.get("shopping", 0):,})</td>'
            f'</tr>'
        )
    return "".join(rows)


def build_index_html(
    data: dict,
    model_dna: dict,
    pair_stats: dict,
    split_sum: dict,
    kingmakers: list[dict],
    echo_pairs: dict | None = None,
) -> str:
    cats = data.get("categories") or []
    week = (data.get("latest_run") or {}).get("week_start") or "2026-12-20"
    q_total = (data.get("latest_run") or {}).get("questions_total") or 0

    def_key = "places-travel"
    def_cat = next((c for c in cats if c["key"] == def_key), cats[0] if cats else {})
    def_ai = "openai/gpt-6-luna"
    rx = analytics.compute_second_opinion_prescription(def_cat, def_ai, model_dna, pair_stats)

    cat_opts = "".join(
        f'<option value="{esc(it["key"])}"{" selected" if it["key"] == def_cat.get("key") else ""}>'
        f'{esc(it["consumer_label"])}</option>'
        for it in split_sum["items"]
    )
    ai_order = [
        "openai/gpt-6-luna",
        "anthropic/claude-haiku-5.5",
        "google/gemini-3.5-flash-lite",
        "serpapi/google-ai-overview",
        "serpapi/naver-ai-overview",
        "serpapi/naver-ai-mode",
    ]
    models_map = model_dna.get("models") or {}
    ai_pills = "".join(
        f'<button type="button" class="ai-pill{" active" if mid == def_ai else ""}" data-ai="{esc(mid)}">'
        f'{esc(models_map[mid]["label"])}'
        f'<small>포털 {models_map[mid]["pct"].get("portal", 0.0):.1f}%</small></button>'
        for mid in ai_order if mid in models_map
    )

    scenarios = {
        'products-home': '집 꾸미기', 'services-health': '병원 예약',
        'content-books': '책 고르기', 'places-travel': '여행지 찾기',
        'content-music': '가수 찾기', 'software-ai': 'AI 도구 선택',
        'digital-crypto': '코인 비교', 'events': '축제 나들이',
        'organizations': '지원할 곳 찾기', 'animals': '반려견 입양',
    }
    scenario_buttons = ''.join(
        f'<button type="button" data-scenario="{esc(c["key"])}" aria-pressed="false">'
        f'{esc(scenarios.get(c["key"], c["name_ko"]))}</button>' for c in cats
    )
    trust_buttons = ''.join(
        f'<button type="button" data-trust="{esc(mid)}" aria-pressed="false" disabled>'
        f'{esc(models_map[mid]["label"])}</button>' for mid in ai_order if mid in models_map
    )

    # Editorial Split-Bar + Proportional Pick-Chip Bars
    faction_counts: dict[str, int] = {}
    for p in rx["picks"]:
        faction_counts[p["brand"]] = faction_counts.get(p["brand"], 0) + 1
    total_picks = max(1, len(rx["picks"]))
    bar_colors = ["seg-primary", "seg-partner", "seg-alt1", "seg-alt2"]
    split_bar_html = "".join(
        f'<span class="sb-seg {bar_colors[i % len(bar_colors)]}" style="flex:{cnt}" title="{esc(b)} {cnt}/{total_picks}">'
        f'{esc(b)} {cnt}</span>'
        for i, (b, cnt) in enumerate(faction_counts.items())
    )
    max_rate = max([float(p["rate"]) for p in rx["picks"]] + [1.0])

    pick_chips = "".join(
        f'<div class="pick-chip{" is-primary" if p["model_id"] == rx["primary"]["model_id"] else ""}{" is-partner" if p["model_id"] == rx["partner"]["model_id"] else ""}">'
        f'<span class="pc-model">{esc(p["label"])}'
        f'{" <em class=\"pc-role role-me\">1차</em>" if p["model_id"] == rx["primary"]["model_id"] else (" <em class=\"pc-role role-pair\">2차</em>" if p["model_id"] == rx["partner"]["model_id"] else "")}</span>'
        f'<span class="pc-brand"><a href="{esc(brand_link(p["slug"]))}" target="_blank" rel="noopener">{esc(p["brand"])} ↗</a></span>'
        f'<span class="pc-bar"><i style="width:{min(100, round(float(p["rate"]) / max_rate * 100, 1))}%"></i></span>'
        f'<span class="pc-meta">{p["rate"]}% · {p["mentions"]}/{p["trials"]}회</span></div>'
        for p in rx["picks"]
    )

    # Brand Bias Clash (default = top-2 divergent brands in active category)
    def_rows = list(def_cat.get("rows") or [])
    def_rows_div = sorted(def_rows, key=lambda r: (r.get("stats") or {}).get("spread", 0), reverse=True)
    clash_a = def_rows_div[0] if def_rows_div else (def_rows[0] if def_rows else {})
    clash_b = def_rows_div[1] if len(def_rows_div) > 1 else (def_rows[1] if len(def_rows) > 1 else clash_a)
    clash_a_id = str(clash_a.get("slug") or clash_a.get("name") or "")
    clash_b_id = str(clash_b.get("slug") or clash_b.get("name") or "")
    clash_opts = "".join(
        f'<option value="{esc(str(r.get("slug") or r.get("name") or ""))}"'
        f'{" selected" if str(r.get("slug") or r.get("name") or "") == clash_a_id else ""}'
        f'>{esc(r.get("name") or "-")}</option>'
        for r in def_rows
    )
    clash_opts_b = "".join(
        f'<option value="{esc(str(r.get("slug") or r.get("name") or ""))}"'
        f'{" selected" if str(r.get("slug") or r.get("name") or "") == clash_b_id else ""}'
        f'>{esc(r.get("name") or "-")}</option>'
        for r in def_rows
    )

    split_rows = []
    for it in split_sum["items"]:
        badge = f'<span class="tag split">{it["unique_top1"]}파전 분열</span>' if it["is_split"] else '<span class="tag agree">만장일치</span>'
        grp_str = " · ".join(f'{esc(name)}({cnt})' for name, cnt in it["summary_groups"])
        search_tok = f'{it["name_ko"]} {it["consumer_label"]} {it["key"]} {it["most_divisive_brand"]} {" ".join(n for n, _ in it["summary_groups"])}'
        split_rows.append(
            f'<tr data-search="{esc(search_tok)}">'
            f'<td><a href="categories/{esc(it["key"])}/"><strong>{esc(it["name_ko"])}</strong></a><br /><small style="color:var(--muted)">{esc(it["moment"])} · {esc(week)}</small></td>'
            f'<td>{badge}</td>'
            f'<td>{grp_str}</td>'
            f'<td class="num"><a href="{esc(brand_link(it["most_divisive_brand"]))}" target="_blank" rel="noopener">{esc(it["most_divisive_brand"])} ↗</a> ({it["most_divisive_spread"]}pp)</td>'
            f'<td class="num"><a href="{esc(cat_link(it["key"]))}" target="_blank" rel="noopener">GenRank ↗</a></td>'
            f'</tr>'
        )

    entity_rows = []
    for e in data.get("featured_entities") or []:
        site = e.get("site") or {}
        crawlers = (site.get("reading") or {}).get("crawlers") or {}
        blocked = [k for k, v in crawlers.items() if str(v).lower() not in ("open", "allow", "true")]
        open_n = len(crawlers) - len(blocked)
        lslug = safe_slug(e.get("slug") or e.get("name") or "brand")
        blk_html = f' <span class="tag block">차단: {esc(", ".join(blocked))}</span>' if blocked else ' <span class="tag agree">전면 허용</span>'
        entity_rows.append(
            f'<tr>'
            f'<td><a href="brands/{esc(lslug)}/"><strong>{esc(e["name"])}</strong></a> ({esc(e.get("website",""))})</td>'
            f'<td class="num">{open_n}/{len(crawlers)} 허용</td>'
            f'<td>{blk_html}</td>'
            f'<td class="num">{site.get("cited_answers", 0)}건</td>'
            f'<td class="num"><a href="{esc(brand_link(e.get("slug") or e["name"]))}" target="_blank" rel="noopener">GenRank ↗</a></td>'
            f'</tr>'
        )

    km_rows = "".join(
        f'<tr><td><strong>{esc(d["domain"])}</strong>{" (피드백 루프)" if d["domain"] == "genrank.com" else ""}</td>'
        f'<td>{esc(TYPE_KO.get(d["type"], d["type"]))}</td>'
        f'<td class="num">{d["cat_count"]}/10</td>'
        f'<td class="num">{d["global_responses"]:,}건</td></tr>'
        for d in kingmakers[:8]
    )

    p_opp = pair_stats.get("most_opposite") or {"label1": "-", "label2": "-", "r": 0, "mad_pp": 0}
    p_sim = pair_stats.get("most_similar") or {"label1": "-", "label2": "-", "r": 0, "mad_pp": 0}

    payload = dict(data)
    payload["model_dna"] = model_dna
    payload["pair_stats"] = pair_stats
    inline_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    other_brands_str = " · ".join(sorted({d["brand"] for d in rx["dissenting"]}))

    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>둘에게 물어봐 · Ask-Two-AIs — 결제 1분 전 AI 편향 교차검증기 | GenRank.com</title>
  <meta name="description" content="병원·여행·가전 결제 1분 전, 방금 물어본 AI 하나만 믿어도 될까? 한국어 AI 6종 실측 70,946건(출처: GenRank.com)으로 1위가 갈린 6개 분야를 밝히고 정반대 짝꿍 AI 교차질문과 캘린더(.ics) 알림을 제공합니다." />
  <link rel="canonical" href="{SITE_BASE}/" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="둘에게 물어봐 · Ask-Two-AIs (결제 1분 전 AI 편향 교차검증기)" />
  <meta property="og:description" content="GPT는 일본, 네이버는 베트남 (3:3 분열)! 내 AI와 수학적으로 정반대인 짝꿍 AI를 즉시 매칭하고 교차질문까지 연결합니다." />
  <meta property="og:url" content="{SITE_BASE}/" />
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="둘에게 물어봐 · Ask-Two-AIs" />
  <meta name="twitter:description" content="한국어 AI 6종 중 6/10 분야에서 1위가 갈립니다. 출처: GenRank.com ({esc(week)})." />
  <meta name="twitter:image" content="{SITE_BASE}/og-image.png" />
  <link rel="stylesheet" href="styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong>둘에게 물어봐</strong>
        <span>Ask-Two-AIs v6.0 · 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a></span>
      </div>
      <nav class="masthead-nav" aria-label="주요 메뉴">
        <a href="#rx">처방기</a>
        <a href="#brand-clash">브랜드 대결</a>
        <a href="#diff-workbench">답변 비교</a>
        <a href="#splits">6/10 분열표</a>
        <a href="#dna">70,946건 DNA</a>
        <a href="#crawlers">크롤러 실측</a>
      </nav>
    </header>

    <section id="bias-receipt-section" aria-labelledby="receipt-title">
      <div class="blind-test">
        <h1 id="receipt-title">10초 AI 편향 영수증</h1>
        <p>내가 믿는 AI의 1위, 다른 AI도 같을까?</p>
        <h2 id="scenario-label"><span>01</span> 지금 뭘 고르세요?</h2>
        <div class="receipt-options" role="group" aria-labelledby="scenario-label">{scenario_buttons}</div>
        <h2 id="trust-label"><span>02</span> 평소 가장 믿는 AI는?</h2>
        <div class="receipt-options trust-options" role="group" aria-labelledby="trust-label">{trust_buttons}</div>
      </div>
      <div class="receipt-output">
        <article id="bias-receipt" aria-live="polite" aria-atomic="true">
          <h2 id="paper-title">AI 편향 영수증 · GenRank.com 실측</h2>
          <div id="paper-meta">{esc(week)} 주간</div>
          <dl id="paper-lines"></dl>
          <div id="paper-note">같은 분야에서 AI 6곳의 언급률 1위를 비교합니다.</div>
          <div class="paper-code" aria-hidden="true"></div>
        </article>
        <div class="receipt-actions">
          <button type="button" class="btn-primary" id="btn-receipt-png" disabled>영수증 PNG 저장</button>
          <button type="button" class="btn-ghost" id="btn-receipt-copy" disabled>정반대 AI 질문 복사</button>
        </div>
        <div id="receipt-status" role="status"></div>
      </div>
    </section>

    <div class="status-row">
      <span>측정 주: <strong>{esc(week)}</strong> · 전국 한국어 질문 <strong>{q_total:,}개</strong> · API 키 비노출</span>
      <button type="button" id="btn-refresh-now" class="inline-btn">최신 데이터 다시 확인</button>
    </div>

    <div id="snapshot-loading-banner" class="banner loading" role="status" hidden>
      <span>최신 주간 인덱스를 확인하는 중입니다. 화면의 처방기는 검증된 {esc(week)} 데이터로 즉시 사용 가능합니다.</span>
    </div>
    <div id="snapshot-error-banner" class="banner" role="alert" hidden>
      <span>실시간 데이터 갱신에 실패했습니다. 사전 검증된 <strong>{esc(week)} 오프라인 인덱스</strong>로 안전하게 작동 중입니다.</span>
      <button type="button" id="btn-retry-fetch" class="btn-ghost" style="min-height:32px;padding:4px 10px">다시 시도</button>
    </div>

    <section class="hook">
      <h2>병원·여행·가전 결제 1분 전, <em>AI 하나만 믿어도 될까?</em></h2>
      <p>고르는 결정과 방금 쓴 AI를 누르면 정반대 짝꿍 AI·교차질문·재검증 캘린더(.ics)가 바로 나옵니다.</p>
    </section>

    <section id="rx" class="rx-box" aria-label="2탭 AI 교차검증 처방기">
      <div class="rx-left">
        <p class="kicker">1단계 · 지금 고르는 결정</p>
        <div class="field">
          <label for="rx-category">예약·결제 직전 분야</label>
          <select id="rx-category">{cat_opts}</select>
        </div>

        <p class="kicker" style="margin-top:16px">2단계 · 방금 물어본 AI</p>
        <div class="ai-pills" role="group" aria-label="1차 AI 선택">{ai_pills}</div>
      </div>

      <div class="rx-right">
        <div id="rx-verdict" class="verdict">
          <span id="rx-risk-tag" class="v-tag">{esc(rx['risk_label'])} · {esc(week)} 측정</span>
          <h2 id="rx-headline">{esc(rx['primary']['label'])}는 '{esc(rx['primary']['brand'])}', 다른 AI는 '{esc(other_brands_str)}'</h2>
          <p id="rx-sub">
            6개 AI 중 <strong>{len(rx['agreeing'])}곳</strong>만 {esc(rx['primary']['brand'])}를 1위로 꼽았습니다 ({rx['unique_top1']}파전).
            <a href="{esc(cat_link(def_cat['key']))}" target="_blank" rel="noopener">GenRank 원본 카테고리 ↗</a> ·
            <a href="categories/{esc(def_cat['key'])}/">업종 상세 표 →</a>
          </p>
          <div id="rx-split-bar" class="split-bar" aria-label="6개 AI 1위 추천 분열 비율">{split_bar_html}</div>
        </div>

        <div id="rx-pick-grid" class="pick-grid">{pick_chips}</div>

        <div class="partner-card">
          <div class="partner-head">
            <h3 id="rx-partner-title">짝꿍 교차검증 AI: {esc(rx['partner']['label'])}</h3>
            <span id="rx-partner-stat" class="p-stat">상관계수 r={rx['pair']['r']:.3f} · 평균 편차 {rx['pair']['mad_pp']}pp · n={rx['pair']['n']}</span>
          </div>
          <p id="rx-partner-why" style="margin:0;font-size:12px;color:var(--muted)">
            {esc(rx['primary']['label'])}(포털 의존 {rx['primary_portal_pct']:.1f}%, 표본 {rx['primary_total_refs']:,}건)과
            {esc(rx['partner']['label'])}(포털 의존 {rx['partner_portal_pct']:.1f}%, 표본 {rx['partner_total_refs']:,}건)의 시각 차이를 이용합니다.
          </p>
          <div id="rx-prompt-text" class="prompt-box">{esc(rx['crosscheck_prompt'])}</div>
          <div class="btn-row">
            <button type="button" id="btn-open-partner" class="btn-primary">{esc(rx['partner']['label'])} 교차질문 ↗</button>
            <button type="button" id="btn-copy-prompt" class="btn-ghost">질문 복사</button>
            <button type="button" id="btn-download-ics" class="btn-ghost">재검증 (.ics)</button>
            <button type="button" id="btn-export-card" class="btn-ghost">카드 PNG</button>
            <button type="button" id="btn-share-decision" class="btn-ghost">공유</button>
            <span id="action-toast" class="toast" aria-live="polite"></span>
          </div>

          <div class="checklist-wrap">
            <span class="kicker" style="margin:0">결제 전 4단계 교차검증 체크 (브라우저 자동 저장)</span>
            <div class="chk-list">
              <label class="chk-item"><input type="checkbox" class="chk-step" data-step="s1" /> 1차 AI 답변 확인</label>
              <label class="chk-item"><input type="checkbox" class="chk-step" data-step="s2" /> 정반대 짝꿍 AI 교차질문 완료</label>
              <label class="chk-item"><input type="checkbox" class="chk-step" data-step="s3" /> 공식 사이트·인용 출처 직접 확인</label>
              <label class="chk-item"><input type="checkbox" class="chk-step" data-step="s4" /> 예약·결제 최종 확정</label>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="brand-clash" class="ed-section clash-section">
      <h2>Brand Bias Clash Simulator · 6개 AI 1:1 브랜드 편향 대결</h2>
      <p id="clash-sub" class="sub">현재 분야(<strong>{esc(def_cat.get('name_ko', '-'))}</strong>)의 실측 브랜드만 비교합니다. 모든 수치는 GenRank 카테고리 행 데이터(mentions/trials/rate) 그대로 반영됩니다.</p>
      <div class="clash-controls">
        <div class="field">
          <label for="clash-a">후보 A</label>
          <select id="clash-a">{clash_opts}</select>
        </div>
        <div class="field">
          <label for="clash-b">후보 B</label>
          <select id="clash-b">{clash_opts_b}</select>
        </div>
      </div>
      <div id="clash-split" class="clash-split" aria-live="polite">실측 비교 결과를 계산 중입니다.</div>
      <div id="clash-ecosystem" class="clash-pill">네이버 생태계 vs 글로벌 생태계 편향 이동을 계산 중입니다.</div>
      <div id="clash-grid" class="clash-grid" aria-live="polite"></div>
      <div class="clash-prompt-wrap">
        <div id="clash-prompt" class="prompt-box">비교 프롬프트를 생성 중입니다.</div>
        <div class="btn-row">
          <button type="button" id="btn-copy-clash-prompt" class="btn-ghost">A vs B 프롬프트 복사</button>
          <span id="clash-toast" class="toast" aria-live="polite"></span>
        </div>
      </div>
    </section>

    <div class="kpi-strip">
      <div class="kpi-item"><strong class="red">{split_sum['split_count']}/{split_sum['total_categories']}</strong><span>1위 추천이 갈린 분야 ({esc(week)})</span></div>
      <div class="kpi-item"><strong class="blue">{pair_stats['top1_pct']}%</strong><span>150쌍 중 1위 합의율 ({pair_stats['top1_agree']}/{pair_stats['top1_total']})</span></div>
      <div class="kpi-item"><strong>{model_dna['portal_ratio']}배</strong><span>네이버(43.2%) vs GPT(1.3%) 포털 격차</span></div>
      <div class="kpi-item"><strong>{model_dna['total_responses']:,}건</strong><span>분석한 AI 인용 출처 응답 수</span></div>
    </div>

    <section id="diff-workbench" class="ed-section">
      <h2>두 AI 답변 차이 비교 워크벤치 (브라우저 로컬 · 서버 전송 0)</h2>
      <p class="sub">방금 받은 두 AI의 답변을 붙여넣으면 공통 키워드, 서로 다른 숫자/금액, 겹치는 인용 도메인을 즉시 뽑아 보여줍니다. <em>※ 문자열 기반 비교 도구이며 사실 검증이나 정답 판정이 아닙니다.</em></p>
      <div class="diff-grid">
        <div>
          <label class="field-label" for="diff-a">1차 AI 답변 붙여넣기</label>
          <textarea id="diff-a" rows="5" placeholder="예: 일본 도쿄 3박 4일 항공권 평균 38만원, trip.com과 blog.naver.com 참고 추천"></textarea>
        </div>
        <div>
          <label class="field-label" for="diff-b">2차 짝꿍 AI 답변 붙여넣기</label>
          <textarea id="diff-b" rows="5" placeholder="예: 베트남 다낭 3박 4일 항공권 평균 29만원, naver.com과 youtube.com 후기 추천"></textarea>
        </div>
      </div>
      <div class="btn-row" style="margin-top:10px">
        <button type="button" id="btn-run-diff" class="btn-primary">답변 차이 즉시 비교</button>
        <button type="button" id="btn-sample-diff" class="btn-ghost">예시 넣기</button>
        <button type="button" id="btn-clear-diff" class="btn-ghost">비우기</button>
      </div>
      <div id="diff-output" class="diff-output" aria-live="polite" hidden></div>
    </section>

    <section id="splits" class="ed-section">
      <h2>1위 추천이 갈린 {split_sum['split_count']}개 분야 실측 증거 ({esc(week)})</h2>
      <p class="sub">각 행의 브랜드·카테고리 링크를 누르면 해당 <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> 원본 페이지로 바로 이동합니다.</p>
      <div class="filter-row">
        <input type="search" id="split-search" placeholder="분야·브랜드 검색 (예: 일본, 병원, 이케아, 푸들)" aria-label="분열 표 검색" />
        <span id="split-count" style="font-size:12px;color:var(--muted)">{len(split_sum['items'])} / {len(split_sum['items'])}개 분야</span>
      </div>
      <div class="table-scroll">
        <table class="data">
          <thead>
            <tr>
              <th>분야 · 결제 시점</th>
              <th>상태</th>
              <th>AI 6종 1위 분포</th>
              <th class="num">최대 편차 브랜드</th>
              <th class="num">원본</th>
            </tr>
          </thead>
          <tbody id="split-tbody">{''.join(split_rows)}</tbody>
        </table>
      </div>
      <div id="split-empty" class="empty-state" hidden>
        <p>검색어와 일치하는 분야나 브랜드가 없습니다.</p>
        <button type="button" id="split-reset-btn" class="btn-ghost">검색 초기화</button>
      </div>
    </section>

    <section id="dna" class="ed-section">
      <h2>왜 서로 다른 1위를 찍을까? 출처 식단 {model_dna['total_responses']:,}건 실측</h2>
      <p class="sub">
        가장 다른 쌍: <strong>{esc(p_opp['label1'])} ↔ {esc(p_opp['label2'])}</strong> (<code>r={p_opp['r']:+.3f}</code>, 평균 {p_opp['mad_pp']}pp) ·
        가장 비슷한 쌍: <strong>{esc(p_sim['label1'])} ↔ {esc(p_sim['label2'])}</strong> (<code>r={p_sim['r']:+.3f}</code>, 평균 {p_sim['mad_pp']}pp) · 측정 주 {esc(week)}.
      </p>
      <div class="table-scroll">
        <table class="data">
          <thead>
            <tr>
              <th>AI 엔진</th>
              <th class="num">총 인용 수</th>
              <th class="num">포털 (건)</th>
              <th class="num">디렉토리 (건)</th>
              <th class="num">소셜 (건)</th>
              <th class="num">미디어 (건)</th>
              <th class="num">공공 (건)</th>
              <th class="num">쇼핑 (건)</th>
            </tr>
          </thead>
          <tbody>{render_dna_table_html(model_dna)}</tbody>
        </table>
      </div>

      <h3 style="margin:22px 0 8px;font-size:16px">여러 분야를 동시에 좌우하는 상위 출처 (피드백 루프 포함)</h3>
      <div class="table-scroll">
        <table class="data">
          <thead><tr><th>도메인</th><th>유형</th><th class="num">등장 분야</th><th class="num">전역 인용</th></tr></thead>
          <tbody>{km_rows}</tbody>
        </table>
      </div>

      {render_echo_table_html(echo_pairs)}
    </section>

    <section id="crawlers" class="ed-section">
      <h2>대표 기업 19종 AI 크롤러 개방 실측 ({esc(week)})</h2>
      <p class="sub">특정 기업 페이지를 열면 AI 크롤러 19종별 <code>robots.txt</code> 허용/차단 여부를 확인할 수 있습니다.</p>
      <div class="table-scroll">
        <table class="data">
          <thead><tr><th>기업 (상세 리포트)</th><th class="num">허용 수</th><th>특이사항</th><th class="num">인용 응답</th><th class="num">원본</th></tr></thead>
          <tbody>{''.join(entity_rows)}</tbody>
        </table>
      </div>
    </section>

    <footer class="footer">
      <span>데이터 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> API v2 ({esc(week)} 주간 한국어 인덱스) · 모든 페이지는 정적 SSR HTML입니다.</span>
      <span>제작: Dohyeon Kim (<a href="https://aioadaa.github.io/" target="_blank" rel="noopener">AIOADAA</a>) · <a href="https://github.com/AIOADAA/genrank-audit-lens" target="_blank" rel="noopener">GitHub</a></span>
    </footer>
  </div>

  <script>window.__GENRANK_SNAPSHOT__ = {inline_json};</script>
  <script src="app.js"></script>
</body>
</html>
"""


def build_category_page(cat: dict, data: dict, model_dna: dict, pair_stats: dict) -> str:
    week = (data.get("latest_run") or {}).get("week_start") or "2026-12-20"
    key = cat["key"]
    rx = analytics.compute_second_opinion_prescription(cat, "openai/gpt-6-luna", model_dna, pair_stats)
    doms = (cat.get("citations") or {}).get("domains") or []
    dom_rows = "".join(
        f'<tr><td><strong>{esc(d["domain"])}</strong></td>'
        f'<td>{esc(TYPE_KO.get(d.get("type",""), d.get("type","")))}</td>'
        f'<td class="num">{int(d.get("answers",0)):,}건</td>'
        f'<td class="num">{d.get("share_pct",0)}%</td></tr>'
        for d in doms[:12]
    ) or '<tr><td colspan="4">인용 도메인 데이터 없음</td></tr>'
    desc = f"{cat['name_ko']} 분야에서 AI 6종 추천 결과 비교 ({week}). {rx['primary']['label']} 1위 {rx['primary']['brand']} vs {rx['partner']['label']} 1위 {rx['partner']['brand']}. 출처: GenRank.com."
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(cat['name_ko'])} AI 교차검증 표 | 둘에게 물어봐 · GenRank.com</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{SITE_BASE}/categories/{esc(key)}/" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(cat['name_ko'])} — AI 6종 1위 추천 비교 ({esc(week)})" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{SITE_BASE}/categories/{esc(key)}/" />
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="stylesheet" href="../../styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong><a href="../../" style="color:var(--ink)">둘에게 물어봐</a></strong>
        <span>출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · {esc(week)}</span>
      </div>
      <nav class="masthead-nav">
        <a href="../../?cat={esc(key)}">교차검증 처방기 열기 →</a>
        <a href="{esc(cat_link(key))}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
      </nav>
    </header>
    <section class="hook">
      <h1>{esc(cat['name_ko'])} — <em>{esc(rx['primary']['brand'])}</em> vs {esc(rx['partner']['brand'])}</h1>
      <p>{esc(rx['risk_label'])} · 최대 편차 브랜드 <a href="{esc(brand_link(cat.get('most_divisive_brand','')))}" target="_blank" rel="noopener">{esc(cat.get('most_divisive_brand',''))} ↗</a> ({cat.get('most_divisive_spread',0)}pp) · 측정 주 {esc(week)}</p>
    </section>
    <section class="ed-section">
      <h2>AI 6종 브랜드 언급률 매트릭스 ({esc(week)})</h2>
      <div class="table-scroll"><table class="data">{render_matrix_table_html(cat)}</table></div>
    </section>
    <section class="ed-section">
      <h2>이 분야 상위 인용 출처 도메인</h2>
      <div class="table-scroll">
        <table class="data">
          <thead><tr><th>도메인</th><th>유형</th><th class="num">인용 응답</th><th class="num">비중</th></tr></thead>
          <tbody>{dom_rows}</tbody>
        </table>
      </div>
    </section>
    <footer class="footer">
      <span>출처: <a href="{esc(cat_link(key))}" target="_blank" rel="noopener">GenRank.com/{esc(key)}</a> ({esc(week)})</span>
      <a href="../../">← 전체 교차검증기로 돌아가기</a>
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
    desc = f"{entity['name']}({entity.get('website','')})의 AI 크롤러 {len(crawlers)}종 robots.txt 실측 결과: {open_n}개 허용, {len(blocked)}개 차단. 인용 응답 {site.get('cited_answers',0)}건 ({week}, 출처: GenRank.com)."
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
  <title>{esc(entity['name'])} AI 크롤러 {len(crawlers)}종 실측 | 둘에게 물어봐 · GenRank.com</title>
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{SITE_BASE}/brands/{esc(lslug)}/" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(entity['name'])} AI 크롤러 개방 현황 ({open_n}/{len(crawlers)} 허용)" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{SITE_BASE}/brands/{esc(lslug)}/" />
  <meta property="og:image" content="{SITE_BASE}/og-image.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="stylesheet" href="../../styles.css" />
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="brand-mark">
        <strong><a href="../../" style="color:var(--ink)">둘에게 물어봐</a></strong>
        <span>출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · {esc(week)}</span>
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
      <a href="../../">← 전체 교차검증기로 돌아가기</a>
    </footer>
  </div>
</body>
</html>
"""


def render_echo_table_html(echo_pairs: dict | None) -> str:
    if not echo_pairs or not echo_pairs.get("pairs"):
        return ""
    rows = "".join(
        f'<tr><td><strong>{esc(p["label1"])} ↔ {esc(p["label2"])}</strong></td>'
        f'<td class="num"><code>{p["cosine"]:.3f}</code></td>'
        f'<td class="num">{p["shared_domains"]}개</td>'
        f'<td>{esc(", ".join(p["top_shared"]) or "공유 도메인 없음 (독립 출처)")}</td></tr>'
        for p in echo_pairs["pairs"][:6] + echo_pairs["pairs"][-3:]
    )
    hi = echo_pairs.get("highest_echo") or {}
    lo = echo_pairs.get("lowest_echo") or {}
    summary = (
        f'같은 상위 도메인 {echo_pairs.get("domain_count", 0)}곳을 얼마나 겹쳐 인용하는지 코사인 유사도로 계산한 '
        f'에코체임버 지표입니다. 최고 중복: <strong>{esc(hi.get("label1",""))} ↔ {esc(hi.get("label2",""))} '
        f'({hi.get("cosine",0):.3f})</strong> · 최저 중복: <strong>{esc(lo.get("label1",""))} ↔ '
        f'{esc(lo.get("label2",""))} ({lo.get("cosine",0):.3f})</strong>.'
    )
    return (
        '<h3 style="margin:22px 0 8px;font-size:16px">도메인 인용 에코체임버 지수 (파생 분석 · 코사인 유사도)</h3>'
        f'<p class="sub">{summary}</p>'
        '<div class="table-scroll"><table class="data">'
        '<thead><tr><th>AI 쌍</th><th class="num">인용 중복도</th><th class="num">공유 도메인</th><th>대표 공유 출처</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></div>'
    )


def build_all() -> None:
    snap_path = ROOT / "data" / "snapshot.json"
    data = json.loads(snap_path.read_text(encoding="utf-8"))
    if not analytics.sanitize_no_key(data):
        raise RuntimeError("API key prefix detected in snapshot.json!")

    model_dna = analytics.compute_model_channel_dna(data.get("global_sources") or {})
    pair_stats = analytics.compute_model_pair_matrix(data.get("categories") or [])
    split_sum = analytics.compute_split_summary(data.get("categories") or [])
    kingmakers = analytics.compute_cross_category_domains(data.get("categories") or [], data.get("global_sources") or {})
    echo_pairs = analytics.compute_echo_chamber_pairs(data.get("global_sources") or {})

    (ROOT / "index.html").write_text(build_index_html(data, model_dna, pair_stats, split_sum, kingmakers, echo_pairs), encoding="utf-8")
    build_og_image(data, model_dna, split_sum, ROOT / "og-image.png")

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
    print(f"BUILT v6.0 OK: {len(urls)} pages, og-image.png, sitemap.xml, robots.txt")


if __name__ == "__main__":
    build_all()
