"""Unit & static-site integrity tests for AI Spend Mixer v3.0 (GenRank Audit Lens)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analytics  # noqa: E402


class TestGenRankSpendMixerV3(unittest.TestCase):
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

    def test_v3_channel_dna_pairs_and_budget_math(self):
        d = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
        dna = analytics.compute_model_channel_dna(d["global_sources"])
        self.assertEqual(dna["total_responses"], 70946)
        self.assertGreater(dna["portal_ratio"], 9.0)

        pairs = analytics.compute_model_pair_matrix(d["categories"])
        self.assertEqual(pairs["top1_total"], 150)
        self.assertEqual(pairs["top1_agree"], 90)
        self.assertEqual(pairs["top1_pct"], 60.0)
        self.assertEqual(len(pairs["pairs"]), 15)

        cat = d["categories"][0]
        alloc = analytics.compute_budget_allocation(cat, dna, list(dna["models"].keys()), 300, "blog_heavy")
        self.assertEqual(sum(b["krw"] for b in alloc["buckets"]), 3_000_000)
        self.assertAlmostEqual(sum(b["pct"] for b in alloc["buckets"]), 100.0, places=1)
        self.assertGreater(alloc["wasted_krw"], 0)
        self.assertLessEqual(alloc["wasted_pct"], 100.0)

    def test_v3_ssr_pages_zero_example_com_and_fallbacks(self):
        snap_raw = (ROOT / "data" / "snapshot.json").read_text(encoding="utf-8")
        self.assertNotIn("grk_", snap_raw)
        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        app_js = (ROOT / "app.js").read_text(encoding="utf-8")

        # Zero dummy domains anywhere
        self.assertNotIn("example.com", index_html.lower())
        self.assertNotIn("example.com", app_js.lower())

        # Stability / empty / slow / error banners present
        for marker in (
            "snapshot-error-banner",
            "snapshot-loading-banner",
            "btn-retry-fetch",
            "dir-empty",
            "dir-reset-btn",
            "btn-dl-md",
            "btn-dl-csv",
            "btn-copy-link",
            "btn-save-plan",
            "출처: GenRank.com",
            "og-image.png",
            "https://www.genrank.com/ko-kr/c/",
            "https://www.genrank.com/ko-kr/e/",
            "70,946",
        ):
            self.assertIn(marker, index_html)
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
            self.assertNotIn("example.com", txt.lower())
            self.assertIn("GenRank.com", txt)

        brand_pages = list((ROOT / "brands").glob("*/index.html"))
        self.assertGreaterEqual(len(brand_pages), 3)
        for bp in brand_pages:
            txt = bp.read_text(encoding="utf-8")
            self.assertNotIn("grk_", txt)
            self.assertNotIn("example.com", txt.lower())

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for ep in ("/api/v2/runs", "/api/v2/models", "/api/v2/sources", "/api/v2/categories", "/matrix", "/citations", "/history", "/overview"):
            self.assertIn(ep, readme)


if __name__ == "__main__":
    unittest.main()
