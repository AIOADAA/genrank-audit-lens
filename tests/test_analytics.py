"""Unit & SSR/SEO integrity tests for Ask-Two-AIs v6.0 (GenRank Audit Lens)."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analytics  # noqa: E402


class TestAskTwoAIsV4(unittest.TestCase):
    def test_hhi_spread_and_key_guard(self):
        self.assertEqual(analytics.compute_hhi([100]), 10000.0)
        self.assertEqual(analytics.compute_hhi([25, 25, 25, 25]), 2500.0)
        self.assertEqual(analytics.hhi_level(3000)[0], "high")
        self.assertEqual(analytics.compute_spread_stats([0.0, 100.0])["spread"], 100.0)
        self.assertTrue(analytics.sanitize_no_key({"ok": True}))
        self.assertFalse(analytics.sanitize_no_key({"bad": "grk_secret"}))

    def test_v4_split_summary_dna_and_prescription(self):
        d = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
        dna = analytics.compute_model_channel_dna(d["global_sources"])
        self.assertEqual(dna["total_responses"], 70946)
        self.assertGreater(dna["portal_ratio"], 9.0)

        pairs = analytics.compute_model_pair_matrix(d["categories"])
        self.assertEqual(pairs["top1_total"], 150)
        self.assertEqual(pairs["top1_agree"], 90)
        self.assertEqual(pairs["top1_pct"], 60.0)

        splits = analytics.compute_split_summary(d["categories"])
        self.assertEqual(splits["total_categories"], 10)
        self.assertEqual(splits["split_count"], 6)

        travel = next(c for c in d["categories"] if c["key"] == "places-travel")
        rx = analytics.compute_second_opinion_prescription(travel, "openai/gpt-6-luna", dna, pairs)
        self.assertEqual(rx["primary"]["brand"], "일본")
        self.assertEqual(rx["partner"]["brand"], "베트남")
        self.assertEqual(rx["risk_tier"], "high")
        self.assertIn("베트남", rx["crosscheck_prompt"])

    def test_all_14_pages_have_full_meta_og_links_zero_example_zero_secrets(self):
        snap_raw = (ROOT / "data" / "snapshot.json").read_text(encoding="utf-8")
        self.assertNotIn("grk_", snap_raw)
        app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("example.com", app_js.lower())

        pages = [ROOT / "index.html"]
        pages += sorted((ROOT / "categories").glob("*/index.html"))
        pages += sorted((ROOT / "brands").glob("*/index.html"))
        self.assertEqual(len(pages), 14)

        for p in pages:
            txt = p.read_text(encoding="utf-8")
            self.assertNotIn("grk_", txt, f"secret in {p}")
            self.assertNotIn("example.com", txt.lower(), f"example.com in {p}")
            for req in (
                '<meta name="description"',
                '<link rel="canonical"',
                'property="og:title"',
                'property="og:description"',
                'property="og:image"',
                "GenRank.com",
                "2026-12-20",
                "https://www.genrank.com/ko-kr/",
            ):
                self.assertIn(req, txt, f"missing {req} in {p}")

        idx = (ROOT / "index.html").read_text(encoding="utf-8")
        for marker in (
            "split-empty",
            "split-reset-btn",
            "snapshot-loading-banner",
            "snapshot-error-banner",
            "btn-retry-fetch",
            "btn-download-ics",
            "btn-share-decision",
            "btn-open-partner",
            "chk-step",
            "70,946",
            "일본",
            "베트남",
        ):
            self.assertIn(marker, idx)

        self.assertTrue((ROOT / "og-image.png").is_file())
        self.assertTrue((ROOT / "sitemap.xml").is_file())
        self.assertTrue((ROOT / "robots.txt").is_file())

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for ep in ("/api/v2/runs", "/api/v2/models", "/api/v2/sources", "/api/v2/categories", "/matrix", "/citations", "/history", "/overview"):
            self.assertIn(ep, readme)
        self.assertIn("weekly-refresh.yml", readme)
        self.assertIn("preview_mobile.png", readme)
        self.assertIn("Ask-Two-AIs v6.0", idx)
        self.assertIn("#diff-workbench", idx)
        self.assertIn("도메인 인용 에코체임버 지수", idx)
        self.assertNotIn("Ask-Two-AIs v4.0", idx)

        css = (ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertNotIn("border-left: 4px", css)
        self.assertNotIn("border-left: 5px", css)

    def test_v60_bias_receipt_present(self):
        idx = (ROOT / "index.html").read_text(encoding="utf-8")
        for element in ("bias-receipt-section", "bias-receipt", "btn-receipt-png", "btn-receipt-copy"):
            self.assertEqual(idx.count(f'id="{element}"'), 1, element)
        self.assertLess(idx.index('id="bias-receipt-section"'), idx.index('id="rx"'))
        self.assertEqual(idx.count('data-scenario="'), 10)
        self.assertEqual(idx.count('data-trust="'), 6)
        secrets = re.compile(
            r'grk_|sk_live_|\bsk-(?:proj-)?[\w-]{20,}|AKIA[A-Z0-9]{16}|gh[pousr]_\w{30,}|'
            r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----', re.I,
        )
        for text in (idx, (ROOT / "app.js").read_text(encoding="utf-8")):
            self.assertFalse(secrets.search(text), "Possible secret in public output")

    def test_v51_echo_chamber_cosine_pairs(self):
        d = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
        echo = analytics.compute_echo_chamber_pairs(d["global_sources"])
        self.assertGreater(len(echo["pairs"]), 0)
        self.assertIsNotNone(echo["highest_echo"])
        self.assertIsNotNone(echo["lowest_echo"])
        self.assertGreaterEqual(echo["highest_echo"]["cosine"], echo["lowest_echo"]["cosine"])

    def test_v53_brand_clash_present(self):
        idx = (ROOT / "index.html").read_text(encoding="utf-8")
        for marker in ("id=\"brand-clash\"", "id=\"clash-a\"", "id=\"clash-b\"", "id=\"clash-grid\""):
            self.assertIn(marker, idx)
        for forbidden in ("grk_", "example.com", "sk_live_", "-----BEGIN PRIVATE KEY-----", "AKIA"):
            self.assertNotIn(forbidden.lower(), idx.lower())


if __name__ == "__main__":
    unittest.main()
