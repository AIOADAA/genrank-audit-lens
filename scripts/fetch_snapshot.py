"""Fetch a clean, secret-free Korean GenRank API v2 snapshot for GenRank AI Trust & Bias Lens.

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
SPACING_SEC = 6.5  # stay comfortably under the default 10 req/min rate limit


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

    def get(self, path: str) -> dict:
        wait = self.spacing - (time.monotonic() - self._last)
        if self._last > 0 and wait > 0:
            time.sleep(wait)
        url = f"{BASE}{path}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.key}",
                "Accept": "application/json",
                "User-Agent": "GenRank-Audit-Lens/1.0",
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
            body = e.read().decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"HTTP {e.code} on {path}: {body}") from e


def pick_diverse_categories(cats: list[dict], target: int = 5) -> list[dict]:
    """Pick 5 rich, diverse Korean categories (distinct top-level branches when possible)."""
    rich = [
        c for c in cats
        if (c.get("questions") or 0) >= 8 and (c.get("brands") or 0) >= 12 and c.get("level", 1) >= 1
    ]
    rich.sort(key=lambda c: ((c.get("questions") or 0) * 2 + (c.get("brands") or 0)), reverse=True)
    # Prefer leaf/mid-level categories with clear Korean names and distinct parent_key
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
    """Convert raw GenRank matrix row (mentions/trials per surface) into share % per model."""
    entity = row.get("entity") or {}
    name = entity.get("name") or row.get("name") or row.get("slug") or "?"
    eid = entity.get("id") or row.get("id") or row.get("entity_id") or ""
    slug = entity.get("slug") or row.get("slug") or ""
    cells = row.get("cells") or row.get("surfaces") or row.get("by_model") or {}

    per_model: dict[str, dict] = {}
    scores: list[float] = []
    # Handle either dict keyed by model_id or list aligned with surfaces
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
    """Normalize category citations payload + compute HHI concentration."""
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
            "by_model": d.get("by_model") or {},
            "top_urls": [u.get("url") if isinstance(u, dict) else u for u in (d.get("urls") or [])[:2]],
        })

    clean_types = []
    for t in types:
        tname = t.get("type") or t.get("name") or "other"
        total_ans = t.get("answers")
        by_m = t.get("by_model") or []
        if not total_ans:
            if isinstance(by_m, list):
                total_ans = sum(int(v.get("responses", v.get("answers", 0)) or 0) for v in by_m if isinstance(v, dict))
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


def main() -> int:
    key = load_api_key()
    cli = Client(key)

    runs_raw = cli.get("/runs?language=ko&weeks=4")
    models_raw = cli.get("/models?language=ko")
    sources_raw = cli.get("/sources?language=ko&scope=all&limit=40")
    cats_raw = cli.get("/categories?language=ko&limit=250")

    all_cats = cats_raw.get("categories") or []
    picked = pick_diverse_categories(all_cats, target=5)
    print("PICKED:", [f"{c['key']} ({c.get('name_ko')}, q={c.get('questions')}, b={c.get('brands')})" for c in picked], flush=True)

    categories_out = []
    featured_entity_ids: list[str] = []
    for c in picked:
        ckey = c["key"]
        mat = cli.get(f"/categories/{ckey}/matrix?language=ko&limit=12")
        cit = cli.get(f"/categories/{ckey}/citations?language=ko&limit=20&urls=2")
        surfaces = mat.get("surfaces") or []
        norm_rows = [normalize_matrix_row(r, surfaces) for r in (mat.get("rows") or [])]
        # Compute category divergence index across brand mention-rate rows
        score_matrix = [[v["rate"] for v in r["per_model"].values() if v["trials"] > 0] for r in norm_rows]
        div_idx = analytics.compute_divergence_index(score_matrix)
        top_bias = max(norm_rows, key=lambda r: r["stats"]["spread"], default=None)
        if norm_rows and norm_rows[0]["id"] and len(featured_entity_ids) < 3:
            featured_entity_ids.append(norm_rows[0]["id"])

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
            "rows": norm_rows,
            "citations": normalize_citations(cit),
        })

    # Fetch up to 3 featured entity overviews (for AI crawler posture + 4w trend)
    featured_entities = []
    for eid in featured_entity_ids[:3]:
        try:
            ov = cli.get(f"/entities/{eid}/overview?language=ko")
            ent = ov.get("entity") or {}
            featured_entities.append({
                "id": eid,
                "name": ent.get("name") or ov.get("name") or eid,
                "slug": ent.get("slug") or "",
                "website": ent.get("website") or "",
                "site": ent.get("site") or None,
                "categories": (ov.get("categories") or [])[:4],
                "trend": (ov.get("trend") or ov.get("history") or [])[:6],
            })
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] overview {eid}: {e}", flush=True)

    # Index-wide HHI across top domains from /sources
    src_domains = sources_raw.get("domains") or []
    src_counts = [
        float(d.get("answers", d.get("responses", d.get("count", 0))) or 0)
        for d in src_domains
    ]
    global_hhi = analytics.compute_hhi(src_counts)
    global_hhi_lvl, global_hhi_label = analytics.hhi_level(global_hhi)

    snapshot = {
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
        "api_calls_used": cli.calls,
    }

    assert analytics.sanitize_no_key(snapshot), "SECURITY ERROR: key prefix detected in snapshot!"
    out_path = ROOT / "data" / "snapshot.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SNAPSHOT_OK: {out_path} ({out_path.stat().st_size} bytes, {cli.calls} calls)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
