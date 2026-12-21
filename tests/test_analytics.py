"""Unit tests for GenRank AI Trust & Bias Lens analytics & snapshot hygiene."""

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

    def test_snapshot_and_html_attribution_clean(self):
        snap_path = ROOT / "data" / "snapshot.json"
        if snap_path.is_file():
            raw = snap_path.read_text(encoding="utf-8")
            self.assertNotIn("grk_", raw)
            d = json.loads(raw)
            self.assertEqual(d.get("attribution"), "GenRank.com")
            self.assertGreaterEqual(len(d.get("categories") or []), 3)
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("출처: GenRank.com", html)
        self.assertNotIn("grk_", html)


if __name__ == "__main__":
    unittest.main()
