"""Pure analytical metrics for GenRank AI Spend Mixer v3.0 (zero external deps)."""

from __future__ import annotations

import json
import math
from collections import defaultdict


# 6 actionable Korean marketing budget buckets mapped from GenRank citation types
BUDGET_BUCKETS: list[tuple[str, str, str, list[str]]] = [
    ("portal", "네이버 블로그·포털 콘텐츠", "검색 유입·브랜드 블로그·질문형 정보글", ["portal"]),
    ("directory", "플레이스·지도·리뷰 디렉토리", "네이버 플레이스·지도·전문 리뷰 플랫폼 등록·관리", ["directory"]),
    ("social", "유튜브·SNS·카카오", "유튜브 리뷰·숏폼·인스타·카카오채널 콘텐츠", ["social", "video"]),
    ("media", "언론·PR·브리핑 기사", "보도자료·전문 매체 인터뷰·신뢰 기사 확보", ["media", "editorial"]),
    ("public_official", "공식 사이트·구조화 문서", "자사 공식 페이지·JSON-LD·AI 크롤러 개방·참고문서", ["public", "government", "reference", "academic", "other"]),
    ("community_commerce", "커뮤니티·카페·쇼핑몰", "네이버 카페·레딧·쇼핑몰 상세페이지·후기 관리", ["community", "shopping"]),
]

TYPE_TO_BUCKET: dict[str, str] = {}
for _bk, _lbl, _desc, _types in BUDGET_BUCKETS:
    for _t in _types:
        TYPE_TO_BUCKET[_t] = _bk

HABIT_PROFILES: dict[str, tuple[str, str, dict[str, float]]] = {
    "blog_heavy": (
        "블로그 몰빵 (80%)",
        "기존처럼 네이버 블로그에 80%를 쓰고 나머지에 20%를 나누는 습관",
        {"portal": 80.0, "directory": 5.0, "social": 5.0, "media": 4.0, "public_official": 3.0, "community_commerce": 3.0},
    ),
    "social_heavy": (
        "유튜브·SNS 몰빵 (70%)",
        "영상·SNS 바이럴에 70%를 집중하는 습관",
        {"portal": 8.0, "directory": 6.0, "social": 70.0, "media": 6.0, "public_official": 5.0, "community_commerce": 5.0},
    ),
    "pr_heavy": (
        "언론·PR 몰빵 (70%)",
        "보도자료·기사 배포에 70%를 집중하는 습관",
        {"portal": 8.0, "directory": 6.0, "social": 6.0, "media": 70.0, "public_official": 5.0, "community_commerce": 5.0},
    ),
    "even": (
        "6채널 균등 배분",
        "AI별 인용 비중을 보지 않고 6개 채널에 똑같이 나누는 습관",
        {"portal": 16.7, "directory": 16.7, "social": 16.7, "media": 16.7, "public_official": 16.6, "community_commerce": 16.6},
    ),
}

MODEL_SHORT_LABELS: dict[str, str] = {
    "openai/gpt-6-luna": "GPT-6 Luna",
    "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
    "google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "serpapi/google-ai-overview": "Google AI 개요",
    "serpapi/naver-ai-overview": "네이버 AI 브리핑",
    "serpapi/naver-ai-mode": "네이버 AI 탭",
}


def compute_hhi(shares: list[float]) -> float:
    """Herfindahl-Hirschman Index on a 0..10,000 scale."""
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
    """Compute mean, range spread, and std deviation across AI model scores for a brand."""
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
    """Compute a 0..100 category Model Divergence Index."""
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
    """Return True if serialized payload contains zero GenRank key prefixes."""
    text = json.dumps(obj, ensure_ascii=False)
    return "grk_" not in text


def compute_model_channel_dna(global_sources: dict) -> dict:
    """Aggregate global citation counts & channel mix percentages per AI engine."""
    raw_by_model: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    all_types: set[str] = set()
    for t in (global_sources or {}).get("types") or []:
        tname = t.get("type") or "other"
        all_types.add(tname)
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
            "total_responses": tot,
            "counts": dict(tmap),
            "pct": pct,
            "bucket_counts": dict(bucket_counts),
            "bucket_pct": bucket_pct,
            "top_type": top_t,
        }

    # Headline cross-model portal gap (Naver AI Briefing vs Claude Haiku 5.5)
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
    """Compute Top-1 agreement rate and all pairwise Pearson r / MAD across categories."""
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
    """Identify cross-category kingmaker domains across all tracked categories."""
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


def _round_to_exact_sum(raw_pcts: dict[str, float], total_krw: int) -> tuple[dict[str, float], dict[str, int]]:
    """Round percentages (sum=100.0) and KRW (sum=total_krw) with zero rounding drift."""
    keys = [bk for bk, _, _, _ in BUDGET_BUCKETS]
    s = sum(max(0.0, raw_pcts.get(k, 0.0)) for k in keys) or 1.0
    exact_p = {k: (max(0.0, raw_pcts.get(k, 0.0)) / s) * 100.0 for k in keys}
    # Largest remainder for tenths of a percent
    floors_p = {k: math.floor(exact_p[k] * 10) for k in keys}
    rem_p = 1000 - sum(floors_p.values())
    for k in sorted(keys, key=lambda x: (exact_p[x] * 10 - floors_p[x]), reverse=True)[:max(0, rem_p)]:
        floors_p[k] += 1
    pcts = {k: round(floors_p[k] / 10.0, 1) for k in keys}

    # Largest remainder for exact KRW (in 100 KRW or 1 KRW units — exact 1 KRW guarantees exact sum)
    exact_k = {k: (floors_p[k] / 1000.0) * total_krw for k in keys}
    floors_k = {k: math.floor(exact_k[k]) for k in keys}
    rem_k = total_krw - sum(floors_k.values())
    for k in sorted(keys, key=lambda x: (exact_k[x] - floors_k[x]), reverse=True)[:max(0, rem_k)]:
        floors_k[k] += 1
    return pcts, floors_k


def compute_budget_allocation(
    category: dict,
    model_dna: dict,
    selected_model_ids: list[str],
    budget_manwon: int,
    habit_key: str = "blog_heavy",
) -> dict:
    """Compute optimal 6-channel Korean AI marketing budget split + misallocated KRW vs habit."""
    budget_manwon = max(10, int(budget_manwon))
    total_krw = budget_manwon * 10_000
    models_map = (model_dna or {}).get("models") or {}
    valid_mids = [m for m in (selected_model_ids or []) if m in models_map]
    if not valid_mids:
        valid_mids = list(models_map.keys())

    # 60% selected-AI global channel DNA
    dna_mix: dict[str, float] = {bk: 0.0 for bk, _, _, _ in BUDGET_BUCKETS}
    for mid in valid_mids:
        bp = models_map[mid].get("bucket_pct") or {}
        for bk, _, _, _ in BUDGET_BUCKETS:
            dna_mix[bk] += float(bp.get(bk, 0.0))
    if valid_mids:
        for bk in dna_mix:
            dna_mix[bk] /= len(valid_mids)

    # 40% category-specific citation type mix
    cat_counts: dict[str, float] = {bk: 0.0 for bk, _, _, _ in BUDGET_BUCKETS}
    for t in ((category or {}).get("citations") or {}).get("types") or []:
        tname = t.get("type") or "other"
        cat_counts[TYPE_TO_BUCKET.get(tname, "public_official")] += float(t.get("answers") or 0)
    cat_tot = sum(cat_counts.values()) or 1.0
    cat_mix = {bk: (v / cat_tot) * 100.0 for bk, v in cat_counts.items()}

    blended = {
        bk: (0.60 * dna_mix[bk] + 0.40 * cat_mix[bk])
        for bk, _, _, _ in BUDGET_BUCKETS
    }
    pcts, krws = _round_to_exact_sum(blended, total_krw)

    # Habit waste via Total Variation Distance: 0.5 * sum(|habit_i - optimal_i|)
    if habit_key not in HABIT_PROFILES:
        habit_key = "blog_heavy"
    habit_label, habit_desc, habit_map = HABIT_PROFILES[habit_key]
    tvd_pct = round(0.5 * sum(abs(habit_map.get(bk, 0.0) - pcts[bk]) for bk, _, _, _ in BUDGET_BUCKETS), 1)
    wasted_krw = round((tvd_pct / 100.0) * total_krw)

    # Pair each bucket with top cited domains from the category
    bucket_domains: dict[str, list[str]] = defaultdict(list)
    for d in ((category or {}).get("citations") or {}).get("domains") or []:
        bk = TYPE_TO_BUCKET.get(d.get("type") or "other", "public_official")
        host = d.get("domain") or ""
        if host and len(bucket_domains[bk]) < 3:
            bucket_domains[bk].append(host)

    buckets = []
    for bk, label, desc, _ in BUDGET_BUCKETS:
        h_pct = habit_map.get(bk, 0.0)
        delta_pp = round(pcts[bk] - h_pct, 1)
        buckets.append({
            "key": bk,
            "label": label,
            "desc": desc,
            "pct": pcts[bk],
            "krw": krws[bk],
            "habit_pct": h_pct,
            "delta_pp": delta_pp,
            "domains": bucket_domains.get(bk, []),
        })
    buckets.sort(key=lambda x: x["krw"], reverse=True)
    return {
        "category_key": (category or {}).get("key", ""),
        "category_name_ko": (category or {}).get("name_ko", ""),
        "budget_manwon": budget_manwon,
        "total_krw": total_krw,
        "selected_models": valid_mids,
        "habit_key": habit_key,
        "habit_label": habit_label,
        "habit_desc": habit_desc,
        "wasted_pct": tvd_pct,
        "wasted_krw": wasted_krw,
        "buckets": buckets,
    }
