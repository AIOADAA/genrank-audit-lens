"""Fetch a clean, secret-free Korean GenRank API v2 snapshot (v2.0: 10 categories + history + crawler audit).

Reads GENRANK_API_KEY from environment or %LOCALAPPDATA%\\doflow-secrets\\genrank.env.
Never prints or writes the API key into stdout, logs, or output JSON.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import analytics  # noqa: E402

BASE = "https://www.genrank.com/api/v2"
SPACING_SEC = 2.6  # comfortably inside contest-upgraded 30 req/min rate limit


def load_api_key() -> str:
    env_key = os.environ.get("GENRANK_API_KEY", "").strip()
    if env_key:
        return env_key
    local_app = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(local_app) / "doflow-secrets" / "genrank.env" if local_app else None,
        ROOT / ".env",
    ]
    for p in candidates:
        if p and p.is_file():
            for line in p.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line.startswith("GENRANK_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    raise RuntimeError("GENRANK_API_KEY not found in env or local secret file.")


class Client:
    def __init__(self, key: str, spacing: float = SPACING_SEC):
        self.key = key
        self.spacing = spacing
        self._last = 0.0
        self.calls = 0

    def get(self, path: str, optional: bool = False) -> dict | None:
        wait = self.spacing - (time.monotonic() - self._last)
        if self._last > 0 and wait > 0:
            time.sleep(wait)
        url = f"{BASE}{path}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.key}",
                "Accept": "application/json",
                "User-Agent": "GenRank-Audit-Lens/2.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                self._last = time.monotonic()
                self.calls += 1
                data = json.loads(resp.read().decode("utf-8"))
                rem = resp.headers.get("X-Quota-Day-Remaining", "?")
                print(f"[GET {self.calls}] {path} -> 200 (day_rem={rem})", flush=True)
                return data
        except urllib.error.HTTPError as e:
            self._last = time.monotonic()
            body = e.read().decode("utf-8", errors="replace")[:200]
            if optional and e.code in (400, 404, 422, 503):
                print(f"[SKIP] {path} -> HTTP {e.code}", flush=True)
                return None
            if e.code == 429:
                print(f"[BACKOFF] 429 on {path}; sleeping 15s and retrying once...", flush=True)
                time.sleep(15.0)
                self.spacing = max(self.spacing, 6.5)
                with urllib.request.urlopen(req, timeout=30) as resp:
                    self._last = time.monotonic()
                    self.calls += 1
                    return json.loads(resp.read().decode("utf-8"))
            raise RuntimeError(f"HTTP {e.code} on {path}: {body}") from e


def pick_diverse_categories(cats: list[dict], target: int = 10) -> list[dict]:
    """Pick 10 diverse, rich Korean categories across distinct branches."""
    rich = [
        c for c in cats
        if (c.get("questions") or 0) >= 8 and (c.get("brands") or 0) >= 12 and c.get("level", 1) >= 1
    ]
    rich.sort(key=lambda c: ((c.get("questions") or 0) * 2 + (c.get("brands") or 0)), reverse=True)
    chosen: list[dict] = []
    seen_parents: set[str] = set()
    for prefer_level in (2, 1, 3):
        for c in rich:
            if len(chosen) >= target:
                break
            if c.get("level") != prefer_level:
                continue
            pk = c.get("parent_key") or c.get("key")
            if pk in seen_parents or c["key"] in {x["key"] for x in chosen}:
                continue
            chosen.append(c)
            seen_parents.add(pk)
    if len(chosen) < target:
        for c in rich:
            if len(chosen) >= target:
                break
            if c["key"] not in {x["key"] for x in chosen}:
                chosen.append(c)
    return chosen


def normalize_matrix_row(row: dict, surfaces: list[dict]) -> dict:
    entity = row.get("entity") or {}
    name = entity.get("name") or row.get("name") or row.get("slug") or "?"
    eid = entity.get("id") or row.get("id") or row.get("entity_id") or ""
    slug = entity.get("slug") or row.get("slug") or ""
    cells = row.get("cells") or row.get("surfaces") or row.get("by_model") or {}

    per_model: dict[str, dict] = {}
    scores: list[float] = []
    if isinstance(cells, list):
        for idx, cell in enumerate(cells):
            if not isinstance(cell, dict):
                continue
            mid = cell.get("model_id") or (surfaces[idx]["model_id"] if idx < len(surfaces) else f"m{idx}")
            mentions = cell.get("mentions", cell.get("count", 0)) or 0
            trials = cell.get("trials", cell.get("asked", cell.get("answers", 0))) or 0
            rate = round((mentions / trials) * 100.0, 1) if trials > 0 else 0.0
            per_model[mid] = {"mentions": mentions, "trials": trials, "rate": rate}
            if trials > 0:
                scores.append(rate)
    elif isinstance(cells, dict):
        for mid, cell in cells.items():
            if not isinstance(cell, dict):
                continue
            mentions = cell.get("mentions", cell.get("count", 0)) or 0
            trials = cell.get("trials", cell.get("asked", cell.get("answers", 0))) or 0
            rate = round((mentions / trials) * 100.0, 1) if trials > 0 else 0.0
            per_model[mid] = {"mentions": mentions, "trials": trials, "rate": rate}
            if trials > 0:
                scores.append(rate)

    stats = analytics.compute_spread_stats(scores)
    return {
        "id": eid,
        "slug": slug,
        "name": name,
        "rank": row.get("rank"),
        "score": row.get("score"),
        "total_mentions": sum(v["mentions"] for v in per_model.values()),
        "total_trials": sum(v["trials"] for v in per_model.values()),
        "per_model": per_model,
        "stats": stats,
    }


def normalize_citations(cit: dict) -> dict:
    domains = cit.get("domains") or []
    types = cit.get("types") or []
    answers = cit.get("answers") or []

    domain_counts = [
        float(d.get("answers", d.get("responses", d.get("count", 0))) or 0)
        for d in domains
    ]
    hhi = analytics.compute_hhi(domain_counts)
    level_key, level_ko = analytics.hhi_level(hhi)

    clean_domains = []
    tot_d = sum(domain_counts) or 1.0
    for d, cnt in zip(domains[:15], domain_counts[:15], strict=True):
        clean_domains.append({
            "domain": d.get("domain") or d.get("host") or "?",
            "type": d.get("type") or "other",
            "answers": int(cnt),
            "share_pct": round((cnt / tot_d) * 100.0, 1),
            "questions": d.get("questions", 0),
            "models": d.get("models", 0),
            "top_urls": [u.get("url") if isinstance(u, dict) else u for u in (d.get("urls") or [])[:2]],
        })

    clean_types = []
    for t in types:
        tname = t.get("type") or t.get("name") or "other"
        total_ans = t.get("answers")
        by_m = t.get("by_model") or []
        if not total_ans:
            if isinstance(by_m, list):
                total_ans = sum(int(m.get("responses", m.get("answers", 0)) or 0) for m in by_m if isinstance(m, dict))
            elif isinstance(by_m, dict):
                total_ans = sum(int((v.get("responses", v.get("answers", 0)) if isinstance(v, dict) else (v or 0)) or 0) for v in by_m.values())
        clean_types.append({
            "type": tname,
            "answers": int(total_ans or 0),
            "by_model": by_m,
        })

    return {
        "week_start": cit.get("week_start"),
        "hhi": hhi,
        "hhi_level": level_key,
        "hhi_label_ko": level_ko,
        "answers_by_model": answers,
        "types": clean_types,
        "domains": clean_domains,
    }


def extract_history_summary(hist: dict | None) -> dict:
    """Summarize weekly rank volatility & top-3 weekly trend from /categories/{key}/history."""
    if not hist:
        return {"weeks": [], "series": [], "volatility": 0.0}
    weeks = hist.get("weeks") or hist.get("editions") or []
    entries = hist.get("series") or hist.get("entities") or hist.get("rows") or []
    clean_series = []
    rank_swings = []
    for e in entries[:5]:
        ent = e.get("entity") or e
        name = ent.get("name") or e.get("name") or "?"
        pts = e.get("points") or e.get("history") or e.get("ranks") or []
        norm_pts = []
        ranks_only = []
        for p in pts:
            if isinstance(p, dict):
                wk = p.get("week_start") or p.get("week") or ""
                rk = p.get("rank")
                sc = p.get("score")
                norm_pts.append({"week": wk, "rank": rk, "score": sc})
                if isinstance(rk, (int, float)):
                    ranks_only.append(float(rk))
            elif isinstance(p, (int, float)):
                norm_pts.append({"week": "", "rank": p, "score": None})
                ranks_only.append(float(p))
        if len(ranks_only) >= 2:
            rank_swings.append(max(ranks_only) - min(ranks_only))
        clean_series.append({"name": name, "points": norm_pts})
    volatility = round(sum(rank_swings) / len(rank_swings), 2) if rank_swings else 0.0
    return {
        "weeks": [w if isinstance(w, str) else (w.get("week_start") or "") for w in weeks[:8]],
        "series": clean_series,
        "volatility": volatility,
    }


def compute_blindspot_score(div_idx: float, hhi: float, volatility: float) -> dict:
    """Composite 0..100 GEO Blindspot Risk Score combining divergence, citation concentration & volatility."""
    div_part = min(45.0, div_idx * 2.5)
    hhi_part = min(40.0, (hhi / 3000.0) * 40.0)
    vol_part = min(15.0, volatility * 3.0)
    score = round(min(100.0, div_part + hhi_part + vol_part), 1)
    if score >= 55:
        tier, label = "high", "위험 (편향·집중 주의)"
    elif score >= 35:
        tier, label = "moderate", "주의 (모니터링 권장)"
    else:
        tier, label = "low", "안정 (분산 양호)"
    return {"score": score, "tier": tier, "label_ko": label}


def build_quiz_items(categories: list[dict]) -> list[dict]:
    """Generate 5 deterministic interactive 'Which AI favors this brand?' quiz questions from real data."""
    candidates = []
    for c in categories:
        surfaces = {s["model_id"]: s["name"] for s in (c.get("surfaces") or [])}
        for r in (c.get("rows") or [])[:4]:
            pm = [(mid, v["rate"]) for mid, v in (r.get("per_model") or {}).items() if v.get("trials", 0) > 0]
            if len(pm) < 4:
                continue
            pm.sort(key=lambda x: x[1], reverse=True)
            best_mid, best_rate = pm[0]
            worst_mid, worst_rate = pm[-1]
            spread = round(best_rate - worst_rate, 1)
            if spread < 4.0:
                continue
            # Pick 4 distinct model choices (best + 3 others including worst)
            picks = [pm[0], pm[1], pm[len(pm) // 2], pm[-1]]
            seen = set()
            options = []
            for mid, rt in picks:
                if mid in seen:
                    continue
                seen.add(mid)
                options.append({"model_id": mid, "label": surfaces.get(mid, mid), "rate": rt})
            candidates.append({
                "spread": spread,
                "cat_key": c["key"],
                "cat_name": c["name_ko"],
                "brand": r["name"],
                "prompt": f"[{c['name_ko']}] '{r['name']}'을(를) 가장 높은 비율로 추천한 AI 모델은?",
                "answer_id": best_mid,
                "answer_label": surfaces.get(best_mid, best_mid),
                "best_rate": best_rate,
                "worst_label": surfaces.get(worst_mid, worst_mid),
                "worst_rate": worst_rate,
                "options": options,
            })
    candidates.sort(key=lambda x: x["spread"], reverse=True)
    quiz = []
    used_cats = set()
    for q in candidates:
        if q["cat_key"] in used_cats:
            continue
        quiz.append(q)
        used_cats.add(q["cat_key"])
        if len(quiz) >= 5:
            break
    if len(quiz) < 5:
        for q in candidates:
            if q not in quiz:
                quiz.append(q)
                if len(quiz) >= 5:
                    break
    return quiz


def main() -> int:
    key = load_api_key()
    cli = Client(key)

    runs_raw = cli.get("/runs?language=ko&weeks=4")
    models_raw = cli.get("/models?language=ko")
    sources_raw = cli.get("/sources?language=ko&scope=all&limit=40")
    cats_raw = cli.get("/categories?language=ko&limit=250")

    all_cats = cats_raw.get("categories") or []
    picked = pick_diverse_categories(all_cats, target=10)
    print("PICKED:", [f"{c['key']} ({c.get('name_ko')})" for c in picked], flush=True)

    categories_out = []
    candidate_entity_ids: list[tuple[str, str]] = []
    for c in picked:
        ckey = c["key"]
        mat = cli.get(f"/categories/{ckey}/matrix?language=ko&limit=12")
        cit = cli.get(f"/categories/{ckey}/citations?language=ko&limit=20&urls=2")
        hist = cli.get(f"/categories/{ckey}/history?language=ko", optional=True)
        surfaces = mat.get("surfaces") or []
        norm_rows = [normalize_matrix_row(r, surfaces) for r in (mat.get("rows") or [])]
        score_matrix = [[v["rate"] for v in r["per_model"].values() if v["trials"] > 0] for r in norm_rows]
        div_idx = analytics.compute_divergence_index(score_matrix)
        top_bias = max(norm_rows, key=lambda r: r["stats"]["spread"], default=None)
        norm_cit = normalize_citations(cit)
        hist_sum = extract_history_summary(hist)
        blindspot = compute_blindspot_score(div_idx, norm_cit["hhi"], hist_sum["volatility"])

        for r in norm_rows[:2]:
            if r["id"] and r["id"] not in {x[0] for x in candidate_entity_ids}:
                candidate_entity_ids.append((r["id"], c["name_ko"]))

        categories_out.append({
            "key": ckey,
            "name_ko": c.get("name_ko") or ckey,
            "name_en": c.get("name_en") or ckey,
            "level": c.get("level"),
            "questions": c.get("questions", 0),
            "brands": c.get("brands", 0),
            "window": mat.get("window") or {},
            "surfaces": surfaces,
            "divergence_index": div_idx,
            "most_divisive_brand": top_bias["name"] if top_bias else "",
            "most_divisive_spread": top_bias["stats"]["spread"] if top_bias else 0.0,
            "blindspot": blindspot,
            "history": hist_sum,
            "rows": norm_rows,
            "citations": norm_cit,
        })

    # Collect up to 6 entities that actually have website / AI crawler data!
    featured_entities = []
    for eid, cat_label in candidate_entity_ids[:14]:
        if len(featured_entities) >= 6:
            break
        ov = cli.get(f"/entities/{eid}/overview?language=ko", optional=True)
        if not ov:
            continue
        ent = ov.get("entity") or {}
        site = ent.get("site")
        if not site and len(featured_entities) >= 2:
            continue
        if site and ((site.get("reading") or {}).get("crawlers") or ent.get("website")):
            featured_entities.append({
                "id": eid,
                "name": ent.get("name") or ov.get("name") or eid,
                "slug": ent.get("slug") or "",
                "category_label": cat_label,
                "website": ent.get("website") or "",
                "site": site,
                "categories": (ov.get("categories") or [])[:4],
                "trend": (ov.get("trend") or ov.get("history") or [])[:6],
            })

    src_domains = sources_raw.get("domains") or []
    src_counts = [
        float(d.get("answers", d.get("responses", d.get("count", 0))) or 0)
        for d in src_domains
    ]
    global_hhi = analytics.compute_hhi(src_counts)
    global_hhi_lvl, global_hhi_label = analytics.hhi_level(global_hhi)

    quiz_items = build_quiz_items(categories_out)

    snapshot = {
        "schema_version": "2.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "attribution": "GenRank.com",
        "source_url": "https://www.genrank.com",
        "language": "ko",
        "latest_run": (runs_raw.get("runs") or [{}])[0],
        "runs": (runs_raw.get("runs") or [])[:4],
        "models": models_raw.get("models") or [],
        "total_categories": cats_raw.get("total", len(all_cats)),
        "global_sources": {
            "week_start": sources_raw.get("week_start"),
            "hhi": global_hhi,
            "hhi_level": global_hhi_lvl,
            "hhi_label_ko": global_hhi_label,
            "surfaces": sources_raw.get("surfaces") or [],
            "types": sources_raw.get("types") or [],
            "domains": src_domains[:15],
        },
        "categories": categories_out,
        "featured_entities": featured_entities,
        "quiz": quiz_items,
        "api_calls_used": cli.calls,
    }

    assert analytics.sanitize_no_key(snapshot), "SECURITY ERROR: key prefix detected in snapshot!"
    out_path = ROOT / "data" / "snapshot.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"SNAPSHOT_V2_OK: {len(categories_out)} cats, {len(featured_entities)} crawler entities, "
        f"{len(quiz_items)} quiz Qs, {cli.calls} calls, {out_path.stat().st_size} bytes",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
