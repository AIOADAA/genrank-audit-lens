"""Fetch 4 weeks of Korean appliance AI answers from GenRank API v2.

Reads GENRANK_API_KEY from environment or %LOCALAPPDATA%\\doflow-secrets\\genrank.env.
Never prints or persists the API key into stdout, logs, or JSON output.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "quiet_answers_4w.json"
BASE = "https://www.genrank.com/api/v2"
SPACING_SEC = 2.15  # safely under 30 req/min dev-track quota

WEEKS = ["2026-12-27", "2026-12-20", "2026-12-13", "2026-12-06"]

SLUGS = [
    ("home-air-best-humidity", "제습기·습도 관리"),
    ("home-air-best-portable", "창문형 에어컨"),
    ("air-purifiers-offer-value-money-ko", "가성비 공기청정기"),
    ("home-air-best-fan", "선풍기·서큘레이터"),
    ("home-appliances-major-best-dishwasher", "식기세척기"),
    ("home-appliances-major-transactional-air-conditioner", "원룸 벽걸이 에어컨"),
]

ENGINE_LABELS = {
    "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
    "google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "openai/gpt-6-luna": "GPT-6 Luna",
    "serpapi/google-ai-overview": "Google AI Overview",
    "serpapi/naver-ai-mode": "Naver AI Mode",
    "serpapi/naver-ai-overview": "Naver AI Overview",
}

QUIET_KEYWORDS = (
    "조용", "저소음", "무소음", "정숙", "소음", "취침", "야간", "수면",
    "밤", "시끄", "quiet", "silent", "low noise", "noise",
)
URL_RE = re.compile(r"https?://\S+", re.I)
DB_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9/._-])\d{1,3}(?:\.\d+)?\s*(?:dB\(A\)|dBA|dB|㏈|데시벨)(?![A-Za-z0-9])",
    re.I,
)
WARNING_MARKERS = (
    "소음이 큰", "소음 주의", "소음이 다소", "시끄", "소음 발생",
    "소음이 있을", "소음 우려", "다소 시끄", "소음이 크", "소음 문제",
    "취침 시 거슬", "소리 크", "진동이 크", "진동 소음", "noisy", "loud",
)
NEGATED_WARN_RE = re.compile(r"(크지 않|적은 편|걱정 없|거의 없|방지|줄여|저감)")


def has_db_number(text: str) -> bool:
    cleaned = URL_RE.sub(" ", text)
    return bool(DB_NUMBER_RE.search(cleaned))


def has_noise_warning(text: str) -> bool:
    for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
        if any(m.lower() in sentence.lower() for m in WARNING_MARKERS) and not NEGATED_WARN_RE.search(sentence):
            return True
    return False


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
    raise RuntimeError("GENRANK_API_KEY not found in environment or local secret file.")


class GenRankClient:
    def __init__(self, key: str, spacing: float = SPACING_SEC) -> None:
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
                "User-Agent": "Quiet11-GenRank/8.0",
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
            if optional and e.code in (400, 404, 422, 503):
                print(f"[SKIP] {path} -> HTTP {e.code}", flush=True)
                return None
            if e.code == 429:
                print(f"[BACKOFF] 429 on {path}; sleeping 16s...", flush=True)
                time.sleep(16.0)
                self.spacing = max(self.spacing, 6.5)
                try:
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        self._last = time.monotonic()
                        self.calls += 1
                        return json.loads(resp.read().decode("utf-8"))
                except urllib.error.HTTPError as e2:
                    if optional and e2.code in (404, 422, 503):
                        print(f"[SKIP-RETRY] {path} -> HTTP {e2.code}", flush=True)
                        return None
                    raise
            raise RuntimeError(f"HTTP {e.code} on {path}") from e


def contains_any(text: str, terms: tuple[str, ...]) -> bool:
    low = text.lower()
    return any(t.lower() in low for t in terms)


def sanitize_record(raw: dict, slug: str, label: str, week: str) -> dict:
    text = str(raw.get("response_text") or raw.get("answer_text") or raw.get("answer") or "")
    model_id = str(
        raw.get("model_id")
        or raw.get("ai_engine")
        or raw.get("engine")
        or raw.get("provider")
        or raw.get("model")
        or "unknown"
    )
    engine_label = ENGINE_LABELS.get(model_id, model_id.split("/")[-1])
    measured_at = str(raw.get("measured_at") or "")
    brands = raw.get("entities") or raw.get("brands") or raw.get("mentioned_brands") or []
    brand_names: list[str] = []
    if isinstance(brands, list):
        for b in brands:
            if isinstance(b, str):
                brand_names.append(b)
            elif isinstance(b, dict):
                nm = b.get("name") or b.get("brand") or b.get("display_name") or b.get("slug")
                if nm:
                    brand_names.append(str(nm))
    snippet = text[:1600]
    return {
        "slug": slug,
        "category_label": label,
        "week": str(raw.get("week_start") or week)[:10],
        "model_id": model_id,
        "engine": engine_label,
        "model": model_id,
        "measured_at": measured_at,
        "citation_count": len(raw.get("citations") or []),
        "brands": brand_names[:20],
        "response_text": snippet,
        "truncated": len(text) > 1600,
        "has_quiet_claim": contains_any(snippet, QUIET_KEYWORDS),
        "has_db_number": has_db_number(snippet),
        "has_noise_warning": has_noise_warning(snippet),
    }


def extract_responses(payload: dict) -> list[dict]:
    """Handle GenRank API v2 response envelopes flexibly."""
    for key in ("responses", "results", "items", "answers", "data"):
        val = payload.get(key)
        if isinstance(val, list):
            return [x for x in val if isinstance(x, dict)]
        if isinstance(val, dict):
            for sub in ("responses", "results", "items", "answers"):
                sv = val.get(sub)
                if isinstance(sv, list):
                    return [x for x in sv if isinstance(x, dict)]
    return []


def extract_question_meta(payload: dict, slug: str, fallback_label: str) -> dict:
    q = payload.get("question") if isinstance(payload.get("question"), dict) else {}
    return {
        "slug": slug,
        "label": fallback_label,
        "prompt": str(
            q.get("text")
            or q.get("prompt")
            or q.get("question")
            or payload.get("question_text")
            or payload.get("prompt")
            or fallback_label
        ),
        "category": str(q.get("category") or payload.get("category") or fallback_label),
    }


def main() -> int:
    key = load_api_key()
    client = GenRankClient(key)

    runs_payload = client.get("/runs?language=ko", optional=True) or {}
    available_weeks: list[str] = []
    runs_list = runs_payload.get("runs") or runs_payload.get("data") or []
    if isinstance(runs_list, list):
        for r in runs_list:
            if isinstance(r, dict):
                w = r.get("week") or r.get("run_week") or r.get("id")
                st = str(r.get("status") or "").lower()
                if w and (not st or st in ("completed", "done", "success", "published")):
                    available_weeks.append(str(w)[:10])
    dated = {w for w in available_weeks if len(w) == 10 and w[4] == w[7] == '-'}
    ordered_weeks = sorted(dated, reverse=True)[:4] if len(dated) >= 4 else WEEKS
    print(f"[INFO] target weeks: {ordered_weeks}", flush=True)

    questions_meta: dict[str, dict] = {}
    records: list[dict] = []
    skipped_calls: list[dict] = []

    for slug, label in SLUGS:
        questions_meta[slug] = {"slug": slug, "label": label, "prompt": label, "category": label, "weeks_fetched": []}
        for wk in ordered_weeks:
            qs = urllib.parse.urlencode({"language": "ko", "week": wk})
            payload = client.get(f"/questions/{slug}/results?{qs}", optional=True)
            if payload is None:
                skipped_calls.append({"slug": slug, "week": wk, "reason": "not_available_or_404"})
                continue
            meta = extract_question_meta(payload, slug, label)
            if meta["prompt"] and meta["prompt"] != label:
                questions_meta[slug]["prompt"] = meta["prompt"]
            if meta["category"]:
                questions_meta[slug]["category"] = meta["category"]
            resps = extract_responses(payload)
            questions_meta[slug]["weeks_fetched"].append(wk)
            for raw in resps:
                rec = sanitize_record(raw, slug, label, wk)
                if rec["response_text"].strip():
                    records.append(rec)

    quiet_count = sum(1 for r in records if r["has_quiet_claim"])
    db_count = sum(1 for r in records if r["has_db_number"])
    warn_count = sum(1 for r in records if r["has_noise_warning"])

    out = {
        "schema_version": "8.0",
        "source": "GenRank.com API v2",
        "language": "ko",
        "fetched_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "weeks": ordered_weeks,
        "api_calls": client.calls,
        "skipped": skipped_calls,
        "summary": {
            "total_responses": len(records),
            "quiet_claims": quiet_count,
            "with_db_number": db_count,
            "with_noise_warning": warn_count,
            "quiet_without_db": sum(1 for r in records if r["has_quiet_claim"] and not r["has_db_number"]),
        },
        "questions": list(questions_meta.values()),
        "responses": records,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(out, ensure_ascii=False, indent=2)
    if key in serialized or ("grk" + "_") in serialized:
        raise RuntimeError("Safety abort: detected key prefix in serialized output!")
    OUT_PATH.write_text(serialized, encoding="utf-8")
    print(f"[DONE] wrote {OUT_PATH} ({len(records)} responses, quiet={quiet_count}, db={db_count}, warn={warn_count}, calls={client.calls})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
