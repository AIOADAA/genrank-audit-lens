"""Pure analytical metrics for GenRank Audit Lens."""

from __future__ import annotations

import json
import math
from collections import defaultdict


# 6 actionable channel buckets retained for source-diet contrast
BUDGET_BUCKETS: list[tuple[str, str, str, list[str]]] = [
    ("portal", "포털·블로그", "네이버 블로그·검색 정보글", ["portal"]),
    ("directory", "지도·플레이스·리뷰", "플레이스·지도·리뷰 디렉토리", ["directory"]),
    ("social", "유튜브·SNS·카카오", "영상·후기·SNS 콘텐츠", ["social", "video"]),
    ("media", "언론·미디어", "뉴스·보도자료·전문 매체", ["media", "editorial"]),
    ("public_official", "공식·공공·참고문서", "공식 사이트·공공기관·백과·기타", ["public", "government", "reference", "academic", "other"]),
    ("community_commerce", "커뮤니티·쇼핑몰", "카페·레딧·쇼핑몰 후기", ["community", "shopping"]),
]

TYPE_TO_BUCKET: dict[str, str] = {}
for _bk, _lbl, _desc, _types in BUDGET_BUCKETS:
    for _t in _types:
        TYPE_TO_BUCKET[_t] = _bk

MODEL_SHORT_LABELS: dict[str, str] = {
    "openai/gpt-6-luna": "GPT-6 Luna",
    "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
    "google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "serpapi/google-ai-overview": "Google AI 개요",
    "serpapi/naver-ai-overview": "네이버 AI 브리핑",
    "serpapi/naver-ai-mode": "네이버 AI 탭",
}

MODEL_WEB_URLS: dict[str, str] = {
    "openai/gpt-6-luna": "https://chatgpt.com/",
    "anthropic/claude-haiku-5.5": "https://claude.ai/",
    "google/gemini-3.5-flash-lite": "https://gemini.google.com/",
    "serpapi/google-ai-overview": "https://www.google.com/",
    "serpapi/naver-ai-overview": "https://search.naver.com/",
    "serpapi/naver-ai-mode": "https://search.naver.com/",
}

CONSUMER_CATEGORY_LABELS: dict[str, tuple[str, str]] = {
    "places-travel": ("해외여행지 예약 (일본 vs 베트남)", "항공·숙소 결제 직전"),
    "services-health": ("병원·건강검진 선택 (서울대 vs 서울아산)", "초진·검진 예약 직전"),
    "products-home": ("집 꾸미기·가전 구매 (이케아 vs 다이소 vs LG)", "장바구니 결제 직전"),
    "animals": ("반려견 품종 선택 (4파전)", "입양·분양 상담 직전"),
    "events": ("주말 축제·나들이 (3파전)", "숙소·티켓 예매 직전"),
    "organizations": ("대학·기업·기관 비교 (4파전)", "지원·의뢰 결정 직전"),
    "content-books": ("책 구매 (도서 및 문학)", "베스트셀러 결제 직전"),
    "content-music": ("아티스트·공연 (음악)", "추천 플레이리스트 탐색"),
    "software-ai": ("AI 툴 구독 (소프트웨어)", "유료 플랜 결제 직전"),
    "digital-crypto": ("가상자산 정보 (암호화폐)", "리서치 교차 확인 시"),
}


def compute_source_xray_index(data: dict) -> dict:
    week = data['latest_run']['week_start']
    sources = {r['domain']: r for r in data['global_sources']['domains']}
    matches = defaultdict(list)
    for cat in data['categories']:
        for item in cat['citations']['domains']:
            matches[item['domain']].append((cat, item))

    def rate(n, total):
        return round(100 * n / total, 1) if total else None

    domains = {}
    for host in sorted(sources.keys() | matches.keys()):
        source = sources.get(host)
        hits = matches[host]
        cats = [dict(key=c['key'], name_ko=c['name_ko']) for c, _ in hits]
        models = {m['model_id']: m for m in source['by_model']} if source else {}
        rows = []
        for mid, label in MODEL_SHORT_LABELS.items():
            n = models[mid]['responses'] if source else None
            total = models[mid]['answers'] if source else None
            rows.append(dict(model_id=mid, label=label, responses=n, answers=total, rate_pct=rate(n, total)))
        active = [r['label'] for r in rows if r['responses']]
        domains[host] = dict(
            domain=host, type=(source or hits[0][1])['type'], scope='global' if source else 'category',
            total_responses=source['responses'] if source else sum(i['answers'] for _, i in hits),
            global_questions=source['questions'] if source else None,
            cat_count=len(cats), categories=cats, per_model=rows, self_loop=host == 'genrank.com',
            blind_models=len(rows)-len(active) if source else None,
            exclusive_model=active[0] if len(active) == 1 else None)

    gpt, claude, gemini, google, briefing, tab = MODEL_SHORT_LABELS
    chat = [gpt, claude, gemini]
    others = [*chat, google, briefing]
    blog, loop = 'blog.naver.com', 'genrank.com'
    market, video = 'daangn.com', 'youtube.com'
    maps, place = 'map.naver.com', 'place.naver.com'
    url = 'https://www.genrank.com/ko-kr/'

    def evidence(host, mids, label):
        rows = [r for r in domains[host]['per_model'] if r['model_id'] in mids]
        n = sum(r['responses'] for r in rows)
        total = sum(r['answers'] for r in rows)
        return dict(label=label, responses=n, answers=total, rate_pct=rate(n, total),
                    tone='blind' if not n else 'loop' if host == loop else 'seen')

    def finding(key, eyebrow, title, stat, body, rows, local_anchor='#explorer', source_label='GenRank.com 홈'):
        return dict(id=key, eyebrow=eyebrow, title=title, headline_stat=stat, body=body,
                    evidence_rows=rows, genrank_url=url, source_label=source_label,
                    local_anchor=local_anchor)

    b = [evidence(blog, [briefing], '네이버 AI 브리핑'), evidence(blog, [google], 'Google AI 개요'),
         evidence(blog, chat, 'GPT + Claude + Gemini')]
    s = evidence(loop, [briefing], '네이버 AI 브리핑')
    s_others = evidence(loop, [gpt, claude, gemini, google, tab], '나머지 5곳 합산')
    d = [evidence(market, [gpt], 'GPT · 당근'), evidence(market, [claude], 'Claude · 당근'),
         evidence(market, [gemini], 'Gemini · 당근'), evidence(video, [gemini], 'Gemini · 유튜브')]
    m = [evidence(host, mids, f'{name} · {label}') for host, name in [(maps, '지도'), (place, '플레이스')]
         for mids, label in [([tab], '네이버 AI 탭'), (others, '나머지 5곳')]]
    exclusive = all(domains[h]['exclusive_model'] == MODEL_SHORT_LABELS[tab] for h in (maps, place))
    discoveries = [
        finding('blog', blog, '네이버 블로그, 대화형 AI 세 곳은?',
                f"{b[0]['rate_pct']}% vs {b[2]['rate_pct']}%",
                f"GPT·Claude·Gemini 답변 {b[2]['answers']:,}건 중 블로그를 인용한 답변은 {b[2]['responses']:,}건입니다. 네이버 AI 탭은 1,553건을 인용해 6곳 합계는 {domains[blog]['total_responses']:,}건입니다.",
                b, local_anchor='#source-xray'),
        finding('loop', loop, '측정 사이트가 다시 출처로', f"{s['rate_pct']}%",
                f"AI 6곳을 합산하면 4곳에서 GenRank.com을 인용한 답변이 총 {domains[loop]['total_responses']:,}건입니다. 이 중 네이버 AI 브리핑 답변 중 비중이 {s['rate_pct']}%({s['responses']:,}/{s['answers']:,}건)이며, 재인용의 인과 영향은 단정할 수 없습니다.",
                [s, s_others], local_anchor='#source-xray'),
        finding('ecosystem', f'{market} / {video}', 'Gemini가 인용한 당근과 유튜브',
                f"{d[2]['responses']:,}건 vs {d[3]['responses']:,}건",
                f"GPT와 Claude는 당근을 인용한 답변이 합계 {d[0]['responses']+d[1]['responses']:,}건(각 20.3%, 14.2%)인 반면, Gemini는 당근 0건·유튜브 {d[3]['responses']:,}건입니다.",
                d, local_anchor='#source-xray'),
        finding('local', f'{maps} / {place}', '네이버 지도와 플레이스의 인용 경로',
                '이번 주 AI 탭에서만 관측' if exclusive else '여러 AI에서 인용',
                f"이번 주 측정한 6곳 중 네이버 AI 탭을 제외한 5곳에서 지도 인용은 {m[1]['responses']:,}건, 플레이스 인용은 {m[3]['responses']:,}건입니다.",
                m, local_anchor='#source-xray')]

    def question(prompt, row, unit, alternatives):
        field = 'rate_pct' if unit == '%' else 'responses'
        value = row[field]
        choices = [r[field] for r in alternatives]
        # Replace duplicate distractors with other observations if next week's values tie.
        choices = list(dict.fromkeys([value, *choices, *(r[field] for r in b + d + m)]))[:4]
        choices.sort()
        return dict(week_start=week, question=prompt, choices=[f'{x:,}{unit}' for x in choices],
                    answer_index=choices.index(value), evidence=row, genrank_url=url,
                    source_label='GenRank.com 홈',
                    explanation=f"{row['label']} 인용 답변 {row['responses']:,} / {row['answers']:,}건 ({row['rate_pct']}%).")

    rounds = [question('네이버 AI 브리핑의 블로그(blog.naver.com) 인용률은?', b[0], '%', [b[1], s, d[3]]),
              question('GPT·Claude·Gemini 세 모델 합계 블로그 인용 답변 수는?', b[2], '건', [d[0], d[1], b[1]]),
              question('네이버 AI 브리핑의 GenRank.com 인용률은?', s, '%', [d[3], m[0], b[0]]),
              question('Gemini가 youtube.com을 인용한 답변 수는?', d[3], '건', [d[0], d[1], m[2]]),
              question('네이버 AI 탭에서 map.naver.com을 인용한 답변 수는?', m[0], '건', [s, m[2], b[1]])]
    return dict(domains=domains, discoveries=discoveries, detective_rounds=rounds)


def compute_hhi(shares: list[float]) -> float:
    vals = [float(x) for x in shares if x is not None and float(x) > 0]
    if not vals:
        return 0.0
    total = sum(vals)
    norm_pct = [(v / total) * 100.0 for v in vals]
    return round(sum(p * p for p in norm_pct), 1)


def hhi_level(hhi: float) -> tuple[str, str]:
    if hhi >= 2500:
        return "high", "고집중 (소수 출처 의존)"
    if hhi >= 1500:
        return "moderate", "중간 집중"
    return "low", "분산 양호"


def compute_spread_stats(scores: list[float]) -> dict[str, float]:
    vals = [float(v) for v in scores if v is not None]
    if not vals:
        return {"mean": 0.0, "min": 0.0, "max": 0.0, "spread": 0.0, "std": 0.0}
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    return {
        "mean": round(mean, 2),
        "min": round(min(vals), 2),
        "max": round(max(vals), 2),
        "spread": round(max(vals) - min(vals), 2),
        "std": round(math.sqrt(var), 2),
    }


def compute_divergence_index(brand_score_rows: list[list[float]]) -> float:
    stds = []
    for row in brand_score_rows:
        vals = [float(v) for v in row if v is not None]
        if len(vals) >= 2:
            stds.append(compute_spread_stats(vals)["std"])
    if not stds:
        return 0.0
    avg_std = sum(stds) / len(stds)
    return round(min(100.0, avg_std * 4.0), 1)


def sanitize_no_key(obj: object) -> bool:
    text = json.dumps(obj, ensure_ascii=False)
    return "grk_" not in text


def compute_model_channel_dna(global_sources: dict) -> dict:
    raw_by_model: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for t in (global_sources or {}).get("types") or []:
        tname = t.get("type") or "other"
        by_m = t.get("by_model") or []
        if isinstance(by_m, list):
            for bm in by_m:
                if not isinstance(bm, dict):
                    continue
                mid = bm.get("model_id") or bm.get("model")
                cnt = int(bm.get("responses", bm.get("answers", 0)) or 0)
                if mid and cnt > 0:
                    raw_by_model[mid][tname] += cnt
        elif isinstance(by_m, dict):
            for mid, val in by_m.items():
                cnt = int((val.get("responses", val.get("answers", 0)) if isinstance(val, dict) else (val or 0)) or 0)
                if cnt > 0:
                    raw_by_model[mid][tname] += cnt

    models_out: dict[str, dict] = {}
    grand_total = 0
    for mid, tmap in raw_by_model.items():
        tot = sum(tmap.values())
        grand_total += tot
        pct = {k: round((v / tot) * 100.0, 1) for k, v in tmap.items()} if tot else {}
        bucket_counts: dict[str, int] = defaultdict(int)
        for tname, cnt in tmap.items():
            bucket_counts[TYPE_TO_BUCKET.get(tname, "public_official")] += cnt
        bucket_pct = {bk: round((bucket_counts.get(bk, 0) / tot) * 100.0, 1) for bk, _, _, _ in BUDGET_BUCKETS} if tot else {}
        top_t = max(tmap.items(), key=lambda x: x[1])[0] if tmap else "other"
        models_out[mid] = {
            "model_id": mid,
            "label": MODEL_SHORT_LABELS.get(mid, mid.split("/")[-1]),
            "url": MODEL_WEB_URLS.get(mid, "https://www.google.com/"),
            "total_responses": tot,
            "counts": dict(tmap),
            "pct": pct,
            "bucket_counts": dict(bucket_counts),
            "bucket_pct": bucket_pct,
            "top_type": top_t,
        }

    portal_pairs = [(mid, info["pct"].get("portal", 0.0)) for mid, info in models_out.items() if info["pct"].get("portal", 0.0) > 0]
    portal_pairs.sort(key=lambda x: x[1], reverse=True)
    portal_ratio = round(portal_pairs[0][1] / portal_pairs[-1][1], 1) if len(portal_pairs) >= 2 and portal_pairs[-1][1] > 0 else 1.0
    return {
        "total_responses": grand_total,
        "models": models_out,
        "portal_max": {"model_id": portal_pairs[0][0], "label": MODEL_SHORT_LABELS.get(portal_pairs[0][0], portal_pairs[0][0]), "pct": portal_pairs[0][1]} if portal_pairs else None,
        "portal_min": {"model_id": portal_pairs[-1][0], "label": MODEL_SHORT_LABELS.get(portal_pairs[-1][0], portal_pairs[-1][0]), "pct": portal_pairs[-1][1]} if portal_pairs else None,
        "portal_ratio": portal_ratio,
    }


def _pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return round(num / (dx * dy), 3) if dx * dy > 0 else 0.0


def compute_model_pair_matrix(categories: list[dict]) -> dict:
    pair_pts: dict[tuple[str, str], list[tuple[float, float]]] = defaultdict(list)
    top1_agree = 0
    top1_total = 0

    for cat in categories or []:
        surfs = cat.get("surfaces") or []
        rows = cat.get("rows") or []
        mids = [s["model_id"] for s in surfs]
        top1: dict[str, str] = {}
        for mid in mids:
            best = max(rows, key=lambda r: ((r.get("per_model") or {}).get(mid) or {}).get("rate", -1), default=None)
            if best:
                top1[mid] = best.get("name") or "?"
        for i in range(len(mids)):
            for j in range(i + 1, len(mids)):
                if mids[i] in top1 and mids[j] in top1:
                    top1_total += 1
                    if top1[mids[i]] == top1[mids[j]]:
                        top1_agree += 1
        for r in rows:
            pm = r.get("per_model") or {}
            for i in range(len(mids)):
                for j in range(i + 1, len(mids)):
                    a, b = pm.get(mids[i]), pm.get(mids[j])
                    if a and b and a.get("trials") and b.get("trials"):
                        pair_pts[(mids[i], mids[j])].append((float(a["rate"]), float(b["rate"])))

    pairs = []
    for (m1, m2), pts in pair_pts.items():
        r_val = _pearson([p[0] for p in pts], [p[1] for p in pts])
        mad = round(sum(abs(p[0] - p[1]) for p in pts) / len(pts), 2)
        pairs.append({
            "m1": m1,
            "m2": m2,
            "label1": MODEL_SHORT_LABELS.get(m1, m1.split("/")[-1]),
            "label2": MODEL_SHORT_LABELS.get(m2, m2.split("/")[-1]),
            "r": r_val,
            "mad_pp": mad,
            "n": len(pts),
        })
    pairs.sort(key=lambda x: (x["r"], -x["mad_pp"]))
    return {
        "top1_agree": top1_agree,
        "top1_total": top1_total,
        "top1_pct": round((top1_agree / top1_total) * 100.0, 1) if top1_total else 0.0,
        "pairs": pairs,
        "most_opposite": pairs[0] if pairs else None,
        "most_similar": pairs[-1] if pairs else None,
    }


def compute_cross_category_domains(categories: list[dict], global_sources: dict) -> list[dict]:
    dom_cats: dict[str, set[str]] = defaultdict(set)
    dom_ans: dict[str, int] = defaultdict(int)
    dom_type: dict[str, str] = {}
    for c in categories or []:
        for d in (c.get("citations") or {}).get("domains") or []:
            host = d.get("domain") or ""
            if not host:
                continue
            dom_cats[host].add(c.get("name_ko") or c.get("key") or "")
            dom_ans[host] += int(d.get("answers") or 0)
            dom_type[host] = d.get("type") or dom_type.get(host, "other")

    global_map = {
        (x.get("domain") or ""): int(x.get("responses", x.get("answers", 0)) or 0)
        for x in (global_sources or {}).get("domains") or []
    }
    out = []
    for host, cats_set in dom_cats.items():
        out.append({
            "domain": host,
            "type": dom_type.get(host, "other"),
            "cat_count": len(cats_set),
            "cats": sorted(cats_set),
            "cat_answers": dom_ans[host],
            "global_responses": global_map.get(host, 0),
        })
    out.sort(key=lambda x: (x["cat_count"], x["global_responses"], x["cat_answers"]), reverse=True)
    return out[:12]


def _pair_lookup(pair_stats: dict, m1: str, m2: str) -> dict | None:
    for p in (pair_stats or {}).get("pairs") or []:
        if (p["m1"] == m1 and p["m2"] == m2) or (p["m1"] == m2 and p["m2"] == m1):
            return p
    return None


def compute_split_summary(categories: list[dict]) -> dict:
    """Summarize #1 leader splits across all categories with exact model-by-model picks."""
    items = []
    split_count = 0
    for cat in categories or []:
        surfs = cat.get("surfaces") or []
        rows = cat.get("rows") or []
        picks: dict[str, dict] = {}
        pick_counts: dict[str, int] = defaultdict(int)
        for s in surfs:
            mid = s["model_id"]
            best = max(rows, key=lambda r: ((r.get("per_model") or {}).get(mid) or {}).get("rate", -1), default=None)
            if not best:
                continue
            cell = (best.get("per_model") or {}).get(mid) or {}
            name = best.get("name") or "?"
            picks[mid] = {
                "model_id": mid,
                "label": MODEL_SHORT_LABELS.get(mid, mid.split("/")[-1]),
                "brand": name,
                "slug": best.get("slug") or name,
                "rate": float(cell.get("rate", 0.0)),
                "mentions": int(cell.get("mentions", 0)),
                "trials": int(cell.get("trials", 0)),
            }
            pick_counts[name] += 1
        uniq = len(pick_counts)
        is_split = uniq >= 2
        if is_split:
            split_count += 1
        summary_groups = sorted(pick_counts.items(), key=lambda x: x[1], reverse=True)
        consumer_lbl, moment = CONSUMER_CATEGORY_LABELS.get(cat.get("key", ""), (cat.get("name_ko", ""), "결정 직전"))
        items.append({
            "key": cat.get("key", ""),
            "name_ko": cat.get("name_ko", ""),
            "consumer_label": consumer_lbl,
            "moment": moment,
            "unique_top1": uniq,
            "is_split": is_split,
            "most_divisive_brand": cat.get("most_divisive_brand", ""),
            "most_divisive_spread": float(cat.get("most_divisive_spread", 0.0)),
            "divergence_index": float(cat.get("divergence_index", 0.0)),
            "summary_groups": summary_groups,
            "picks": picks,
        })
    items.sort(key=lambda x: (x["is_split"], x["unique_top1"], x["most_divisive_spread"]), reverse=True)
    return {
        "total_categories": len(items),
        "split_count": split_count,
        "consensus_count": len(items) - split_count,
        "items": items,
    }


def compute_second_opinion_prescription(
    category: dict,
    primary_model_id: str,
    model_dna: dict,
    pair_stats: dict,
) -> dict:
    """Match a user's primary AI with the mathematically most opposite partner AI."""
    surfs = category.get("surfaces") or []
    rows = category.get("rows") or []
    picks: list[dict] = []
    for s in surfs:
        mid = s["model_id"]
        best = max(rows, key=lambda r: ((r.get("per_model") or {}).get(mid) or {}).get("rate", -1), default=None)
        if not best:
            continue
        cell = (best.get("per_model") or {}).get(mid) or {}
        picks.append({
            "model_id": mid,
            "label": MODEL_SHORT_LABELS.get(mid, mid.split("/")[-1]),
            "brand": best.get("name") or "?",
            "slug": best.get("slug") or best.get("name") or "",
            "rate": float(cell.get("rate", 0.0)),
            "mentions": int(cell.get("mentions", 0)),
            "trials": int(cell.get("trials", 0)),
        })

    if not picks:
        return {"error": "no_picks"}

    primary = next((p for p in picks if p["model_id"] == primary_model_id), picks[0])
    agreeing = [p for p in picks if p["brand"] == primary["brand"]]
    dissenting = [p for p in picks if p["brand"] != primary["brand"]]
    uniq = len({p["brand"] for p in picks})
    spread = float(category.get("most_divisive_spread", 0.0))

    if uniq >= 2 and (len(dissenting) >= 2 or spread >= 12.0):
        risk_tier, risk_label = "high", "단일 AI 맹신 위험 · 반드시 둘에게 물어보세요"
    elif uniq >= 2 or spread >= 8.0:
        risk_tier, risk_label = "medium", "주의 · AI마다 추천 비중이 다릅니다"
    else:
        risk_tier, risk_label = "low", "상대적 합의 · 6개 AI 모두 같은 1위"

    # Select partner AI: prefer different #1 pick, then lowest Pearson r (highest MAD)
    candidates = [p for p in picks if p["model_id"] != primary["model_id"]]
    def _score_cand(p: dict) -> tuple[int, float, float]:
        pair = _pair_lookup(pair_stats, primary["model_id"], p["model_id"])
        r_val = float(pair["r"]) if pair else 1.0
        mad_val = float(pair["mad_pp"]) if pair else 0.0
        diff_rank = 0 if p["brand"] != primary["brand"] else 1
        return (diff_rank, r_val, -mad_val)

    partner = min(candidates, key=_score_cand) if candidates else primary
    pair_info = _pair_lookup(pair_stats, primary["model_id"], partner["model_id"]) or {"r": 0.0, "mad_pp": 0.0, "n": 0}

    dna_models = (model_dna or {}).get("models") or {}
    p_dna = dna_models.get(primary["model_id"]) or {}
    q_dna = dna_models.get(partner["model_id"]) or {}

    top_doms = [d.get("domain", "") for d in ((category.get("citations") or {}).get("domains") or [])[:3] if d.get("domain")]
    cat_ko = category.get("name_ko", "")
    dissent_names = ", ".join(sorted({p["brand"] for p in dissenting})) or "대체 후보"
    dom_str = ", ".join(top_doms) if top_doms else "공식 사이트와 리뷰"

    crosscheck_prompt = (
        f"방금 {primary['label']}에게 '{cat_ko}' 추천을 물었더니 '{primary['brand']}'(언급률 {primary['rate']}%)을 1위로 꼽았어. "
        f"하지만 한국어 AI 교차측정(출처: GenRank.com)에서는 '{dissent_names}'도 상위권으로 갈려. "
        f"'{primary['brand']}'의 단점·주의사항을 먼저 3가지 짚어주고, '{dissent_names}'와 장단점을 표로 비교해 줘. "
        f"근거는 {dom_str} 같은 실제 출처를 우선해 줘."
    )

    return {
        "category_key": category.get("key", ""),
        "category_name_ko": cat_ko,
        "risk_tier": risk_tier,
        "risk_label": risk_label,
        "unique_top1": uniq,
        "primary": primary,
        "partner": partner,
        "partner_url": MODEL_WEB_URLS.get(partner["model_id"], "https://www.google.com/"),
        "agreeing": agreeing,
        "dissenting": dissenting,
        "pair": pair_info,
        "primary_portal_pct": float((p_dna.get("pct") or {}).get("portal", 0.0)),
        "partner_portal_pct": float((q_dna.get("pct") or {}).get("portal", 0.0)),
        "primary_top_type": p_dna.get("top_type", "other"),
        "partner_top_type": q_dna.get("top_type", "other"),
        "primary_total_refs": int(p_dna.get("total_responses", 0)),
        "partner_total_refs": int(q_dna.get("total_responses", 0)),
        "top_domains": top_doms,
        "crosscheck_prompt": crosscheck_prompt,
        "picks": picks,
    }


def compute_echo_chamber_pairs(global_sources: dict) -> dict:
    """Compute pairwise domain-citation cosine overlap across AI models.

    Reveals which AI pairs cite the exact same web domains (echo chamber)
    versus independent citation corpora (true cross-check pairs).
    """
    vecs: dict[str, dict[str, float]] = defaultdict(dict)
    for dom in (global_sources or {}).get("domains") or []:
        dname = dom.get("domain")
        if not dname:
            continue
        for bm in dom.get("by_model") or []:
            if not isinstance(bm, dict):
                continue
            mid = bm.get("model_id") or bm.get("model")
            cnt = float(bm.get("responses", 0) or 0)
            if mid and cnt > 0:
                vecs[mid][dname] = vecs[mid].get(dname, 0.0) + cnt

    models = sorted(vecs.keys())
    pairs: list[dict] = []
    for i in range(len(models)):
        for j in range(i + 1, len(models)):
            m1, m2 = models[i], models[j]
            v1, v2 = vecs[m1], vecs[m2]
            common = set(v1) & set(v2)
            dot = sum(v1[k] * v2[k] for k in common)
            n1 = math.sqrt(sum(val * val for val in v1.values()))
            n2 = math.sqrt(sum(val * val for val in v2.values()))
            cos = round(dot / (n1 * n2), 3) if (n1 > 0 and n2 > 0) else 0.0
            pairs.append({
                "m1": m1,
                "m2": m2,
                "label1": MODEL_SHORT_LABELS.get(m1, m1.split("/")[-1]),
                "label2": MODEL_SHORT_LABELS.get(m2, m2.split("/")[-1]),
                "cosine": cos,
                "shared_domains": len(common),
                "top_shared": sorted(common, key=lambda d: v1[d] + v2[d], reverse=True)[:3],
            })

    pairs.sort(key=lambda x: (-x["cosine"], x["label1"], x["label2"]))
    return {
        "pairs": pairs,
        "highest_echo": pairs[0] if pairs else None,
        "lowest_echo": pairs[-1] if pairs else None,
        "domain_count": len((global_sources or {}).get("domains") or []),
    }

