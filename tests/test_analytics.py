"""Source X-Ray analytics and generated site integrity."""

from __future__ import annotations

import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from html import unescape
from urllib.parse import unquote
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analytics  # noqa: E402


class TestSourceXRay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'data/snapshot.json').read_text(encoding='utf-8'))
        cls.xray = analytics.compute_source_xray_index(cls.data)
        cls.index = (ROOT / 'index.html').read_text(encoding='utf-8')

    def test_domains_and_category_scope(self):
        domains = self.xray['domains']
        sources = {s['domain']: s for s in self.data['global_sources']['domains']}
        cats = self.data['categories']
        self.assertEqual(set(domains), set(sources) | {r['domain'] for c in cats for r in c['citations']['domains']})
        for host, site in domains.items():
            hits = [(c, r) for c in cats for r in c['citations']['domains'] if r['domain'] == host]
            self.assertEqual(site['cat_count'], len(hits))
            self.assertEqual(site['categories'], [dict(key=c['key'], name_ko=c['name_ko']) for c, _ in hits])
            self.assertEqual(len(site['per_model']), 6)
            self.assertEqual(site['self_loop'], host == 'genrank.com')
            if host not in sources:
                self.assertEqual(site['scope'], 'category')
                self.assertEqual(site['total_responses'], sum(r['answers'] for _, r in hits))
                self.assertIsNone(site['blind_models'])
                for m in site['per_model']:
                    for key in ('answers', 'responses', 'rate_pct'):
                        self.assertIsNone(m[key])
                continue
            source = sources[host]
            self.assertEqual(site['total_responses'], source['responses'])
            self.assertEqual(site['global_questions'], source['questions'])
            models = {m['model_id']: m for m in source['by_model']}
            self.assertEqual(site['blind_models'], sum(m['responses'] == 0 for m in models.values()))
            for m in site['per_model']:
                raw = models[m['model_id']]
                self.assertEqual((m['responses'], m['answers']), (raw['responses'], raw['answers']))
                self.assertEqual(m['rate_pct'], round(100*raw['responses']/raw['answers'], 1))

    def test_discoveries(self):
        expected = [[(5654,6544), (3803,6416), (0,19647)], [(3067,6544), (312, 32611)],
                    [(1328,6549), (933,6549), (0,6549), (1876,6549)],
                    [(3510,6548), (0,32607), (3479,6548), (0,32607)]]
        findings = self.xray['discoveries']
        self.assertEqual(len(findings), 4)
        for item, rows in zip(findings, expected):
            self.assertIn(item['title'], self.index)
            self.assertTrue(item['genrank_url'].startswith('https://www.genrank.com/'))
            self.assertEqual([(r['responses'], r['answers'], r['rate_pct']) for r in item['evidence_rows']],
                             [(n, d, round(n*100/d, 1)) for n, d in rows])
        self.assertIn('3,379', findings[1]['body'])
        for host in ('map.naver.com','place.naver.com'):
            self.assertEqual(self.xray['domains'][host]['exclusive_model'], '네이버 AI 탭')

    def test_weekly_rounds(self):
        rounds = self.xray['detective_rounds']
        self.assertEqual(len(rounds), 5)
        self.assertEqual(rounds, analytics.compute_source_xray_index(self.data)['detective_rounds'])
        for r, answer in zip(rounds, ['86.4%', '0건', '46.9%', '1,876건', '3,510건']):
            self.assertEqual(r['week_start'], self.data['latest_run']['week_start'])
            self.assertIn(len(set(r['choices'])), (3,4))
            self.assertEqual(r['choices'][r['answer_index']], answer)
            self.assertIn(f"{r['evidence']['responses']:,} / {r['evidence']['answers']:,}", r['explanation'])
            self.assertTrue(r['genrank_url'].startswith('https://www.genrank.com/'))

    def test_offline_bookmarklet(self):
        href = unescape(re.search(r'id="bookmarklet-link" href="([^"]+)"', self.index)[1])
        self.assertTrue(href.startswith('javascript:'))
        js = unquote(href[11:], errors='strict')
        for token in ('innerHTML','outerHTML','document.write','eval(','Function(','fetch(',
                      'XMLHttpRequest','grk_','example.com'):
            self.assertNotIn(token, js)
        for token in ('gxray-hud-root', 'gxrayOwned', 'attachShadow', '<0.1%', 'location.hostname', 'document.createElement', 'textContent'):
            self.assertIn(token, js)
        stack = []
        for ch in js:
            if ch in '([{':
                stack.append(ch)
            if ch in ')]}':
                self.assertEqual(stack.pop(), dict(zip(')]}', '([{'))[ch])
        self.assertFalse(stack)
        week, labels, sites = json.loads(re.search(r'const \[week, labels, sites\] = (.*?);', js)[1])
        self.assertEqual(week, self.data['latest_run']['week_start'])
        self.assertEqual(set(sites), set(self.xray['domains']))
        self.assertEqual(sites['blog.naver.com'][labels.index('네이버 AI 브리핑')], [5654,6544])
        self.assertEqual(sites['namu.wiki'], 92)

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

        descriptions, canonicals = set(), set()
        for p in pages:
            txt = p.read_text(encoding="utf-8")
            descriptions.add(re.search(r'<meta name="description" content="([^"]+)"', txt)[1])
            canonicals.add(re.search(r'<link rel="canonical" href="([^"]+)"', txt)[1])
            self.assertNotIn("grk_", txt, f"secret in {p}")
            self.assertNotIn("example.com", txt.lower(), f"example.com in {p}")
            for req in (
                '<meta name="description"',
                '<link rel="canonical"',
                '<link rel="icon" type="image/svg+xml"',
                'type="application/ld+json"',
                'property="og:title"',
                'property="og:description"',
                'property="og:image"',
                'name="twitter:image"', 'name="twitter:title"', 'name="twitter:description"',
                'AI 출처 투시기',
                "GenRank.com",
                "2026-12-20",
                "https://www.genrank.com/ko-kr/",
            ):
                self.assertIn(req, txt, f"missing {req} in {p}")
            if 'categories' in p.parts:
                self.assertNotIn('추천 결과 비교', txt, f"blacklisted wording in {p}")
                self.assertNotIn(' vs ', txt, f"comparison H1 in {p}")

        self.assertEqual(len(descriptions), 14)
        self.assertEqual(len(canonicals), 14)
        sitemap = ET.parse(ROOT / 'sitemap.xml')
        self.assertEqual({unquote(loc.text) for loc in sitemap.findall('.//{*}loc')}, canonicals)
        idx = self.index
        for marker in (
            "split-empty",
            "split-reset-btn",
            "snapshot-loading-banner",
            "snapshot-error-banner",
            "btn-retry-fetch",
            "btn-download-ics",
            'btn-refresh-now', 'status-row', 'split-count', 'split-search', 'split-tbody',
            'WebApplication', 'Dataset', 'Source X-Ray v7.0',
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
        self.assertNotRegex(idx, 'bias-receipt-section|brand-clash|10초 AI 편향 영수증|6개 AI 1위 추천 비교 처방기|Brand Bias Clash')

        css = (ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r'border-left:\s*[45]px')
        self.assertIn('prefers-reduced-motion', css)

    def test_v7_sections_and_safe_dom(self):
        idx = (ROOT / "index.html").read_text(encoding="utf-8")
        for element in ('source-xray', 'bookmarklet-link', 'discoveries', 'detective', 'llms-kit', 'explorer', 'crawlers'):
            self.assertEqual(idx.count(f'id="{element}"'), 1, element)
        app = (ROOT / 'app.js').read_text(encoding='utf-8')
        self.assertNotRegex(app, r'innerHTML|outerHTML|document\.write|insertAdjacentHTML')
        for token in ('textContent','createElement','gxray_history_v7','gxray_detective_v7'):
            self.assertIn(token, app)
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


if __name__ == "__main__":
    unittest.main()
