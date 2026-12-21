"""Unit tests for GenRank AI Trust & Bias Lens v2.0 (analytics, SSR pages, SEO, secret hygiene)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analytics  # noqa: E402


class TestGenRankAnalytics(unittest.TestCase):
    def test_hhi_monopoly_and_uniform(self):
        self.assertEqual(analytics.compute_hhi([100]), 10000.0)
        self.assertEqual(analytics.compute_hhi([25, 25, 25, 25]), 2500.0)
        self.assertEqual(analytics.compute_hhi([10] * 10), 1000.0)
        self.assertEqual(analytics.hhi_level(3000)[0], "high")
        self.assertEqual(analytics.hhi_level(1800)[0], "moderate")
        self.assertEqual(analytics.hhi_level(900)[0], "low")

    def test_spread_and_divergence(self):
        st = analytics.compute_spread_stats([0.0, 50.0, 100.0])
        self.assertEqual(st["spread"], 100.0)
        self.assertEqual(st["mean"], 50.0)
        self.assertEqual(analytics.compute_divergence_index([[50, 50, 50]]), 0.0)
        self.assertGreater(analytics.compute_divergence_index([[0, 100]]), 80.0)

    def test_sanitize_no_key_blocks_prefix(self):
        self.assertTrue(analytics.sanitize_no_key({"ok": True}))
        self.assertFalse(analytics.sanitize_no_key({"bad": "grk_secret"}))

    def test_v2_ssr_pages_seo_and_zero_secrets(self):
        snap_path = ROOT / "data" / "snapshot.json"
        raw_snap = snap_path.read_text(encoding="utf-8")
        self.assertNotIn("grk_", raw_snap)
        d = json.loads(raw_snap)
        self.assertEqual(d.get("attribution"), "GenRank.com")
        self.assertGreaterEqual(len(d.get("categories") or []), 10)
        self.assertGreaterEqual(len(d.get("quiz") or []), 5)

        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("출처: GenRank.com", index_html)
        self.assertIn("og-image.png", index_html)
        self.assertIn("https://www.genrank.com/ko-kr/c/", index_html)
        self.assertIn("https://www.genrank.com/ko-kr/e/", index_html)
        self.assertNotIn('id="kpi-models">-<', index_html)
        self.assertNotIn("grk_", index_html)

        self.assertTrue((ROOT / "og-image.png").is_file())
        self.assertTrue((ROOT / "sitemap.xml").is_file())
        self.assertTrue((ROOT / "robots.txt").is_file())
        self.assertTrue((ROOT / ".github" / "workflows" / "weekly-refresh.yml").is_file())

        cat_pages = list((ROOT / "categories").glob("*/index.html"))
        self.assertGreaterEqual(len(cat_pages), 10)
        for cp in cat_pages:
            txt = cp.read_text(encoding="utf-8")
            self.assertNotIn("grk_", txt)
            self.assertIn("GenRank.com", txt)

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for ep in ("/api/v2/runs", "/api/v2/models", "/api/v2/sources", "/api/v2/categories", "/matrix", "/citations", "/history", "/overview"):
            self.assertIn(ep, readme)


if __name__ == "__main__":
    unittest.main()
