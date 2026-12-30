import json
import re
import struct
import unittest
from pathlib import Path
from xml.etree import ElementTree

from scripts import analyze_noise

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://aioadaa.github.io/genrank-audit-lens/'
LISTEN = list(ROOT.glob('listen/*/index.html'))
QUESTIONS = list(ROOT.glob('q/*/index.html'))
PAGES = [ROOT/'index.html', *LISTEN, *QUESTIONS]


def read(path):
    return (ROOT/path).read_text(encoding='utf8')


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads(read('data/quiet_answers_4w.json'))['responses']
        cls.summary = json.loads(read('data/quiet_summary.json'))

    def test_inputs_and_output(self):
        for name in ('quiet_answers_4w', 'official_noise_db', 'quiet_summary'):
            self.assertNotIn('_'.join(['grk','']), read(f'data/{name}.json'))

    def test_counts(self):
        s = self.summary
        self.assertEqual(s['total_responses'], len(self.rows))
        expected = analyze_noise.stats(self.rows)
        for field, value in expected.items():
            self.assertEqual(s[field], value)
        self.assertLessEqual(s['pos_quiet'], s['noise_related_mentions'])
        self.assertLessEqual(s['pos_quiet_without_db'], s['pos_quiet'])
        self.assertGreaterEqual(len(s['weeks']), 1)
        for a in s['appliances']:
            self.assertGreater(a['genrank_total'], 0)
            self.assertGreaterEqual(a['genrank_mentions'], 0)
            self.assertGreaterEqual(a['genrank_mentions'], a['genrank_no_db'])
        for group, key in [('engines','model_id'), ('questions','slug')]:
            for item in s[group]:
                rows = [r for r in self.rows if r[key] == item[key]]
                for field, value in analyze_noise.stats(rows).items():
                    self.assertEqual(item[field], value)

    def test_acoustics(self):
        s = self.summary
        for a in s['appliances']:
            for mode in ('sleep','max'):
                db = a[mode+'_db']
                delta = (db - s['reference_db']) / 10
                result = analyze_noise.acoustic(db,s['reference_db'],s['standards'])
                self.assertEqual(result['perceived_loudness_ratio'],round(2**delta,1))
                self.assertEqual(a[mode]['energy_ratio'],round(10**delta,1))
                self.assertEqual(a[mode]['exceeds']['kr_airborne_night'],db>40)
                if a[mode]['quieter']:
                    alt = next(x for x in s['appliances'] if x['slug']==a[mode]['quieter'])
                    self.assertEqual(a['install_group'],alt['install_group'])
                    self.assertLess(alt[mode+'_db'],db)

    def test_db_regex_rejects_urls_and_model_codes(self):
        self.assertFalse(analyze_noise.has_db_number({'response_text': 'SIF-R09DBK 모델 https://example.com/db/12'}))
        self.assertTrue(analyze_noise.has_db_number({'response_text': '저소음 모드 34 dB 수준입니다.'}))
        self.assertTrue(analyze_noise.has_db_number({'response_text': '최대 57데시벨 정도입니다.'}))
        self.assertFalse(analyze_noise.has_noise_warning({'response_text': '진동 방지 패드를 깔고 진동음이 크지 않은 편입니다.'}))
        self.assertTrue(analyze_noise.has_noise_warning({'response_text': '최대 풍량에서는 소음이 다소 큽니다.'}))

    def test_quotes(self):
        self.assertEqual(len(self.summary['quotes']),4)
        for group in [self.summary,*self.summary['questions']]:
            for q in group['quotes']:
                self.assertLessEqual(len(q['text']),120)
                self.assertTrue(any(analyze_noise.has_pos_quiet(r) and not analyze_noise.has_db_number(r) and
                                    all(r[k]==q[k] for k in ('engine','week','slug','category_label')) and
                                    q['text'] in r['response_text'].replace('**','') for r in self.rows))

    def test_html(self):
        self.assertEqual((len(LISTEN),len(QUESTIONS)),(17,6))
        titles = set()
        for file in PAGES:
            with self.subTest(file=file):
                html = read(file)
                self.assertRegex(html,r'<style>\s*\S[\s\S]+?</style>')
                self.assertNotIn('styles.css',html)
                self.assertNotIn('<p class="fine"></p>', html)
                self.assertNotRegex(html,'AI 기반|한눈에|인사이트|스마트한|혁신적인|솔루션')
                for word in ['출처: GenRank.com','공인 소음계','실제 스피커 출력 음량',*self.summary['weeks']]:
                    self.assertIn(word,html)
                title = re.search('<title>(.+?)</title>',html)[1]
                self.assertNotIn(title,titles)
                titles.add(title)
                url = BASE + file.relative_to(ROOT).as_posix().removesuffix('index.html')
                self.assertIn(f'rel="canonical" href="{url}"', html)
                self.assertIn(f'property="og:image" content="{BASE}og-image.png"',html)
                ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html)[1])
                self.assertEqual(ld['url'],url)
                if url!=BASE:
                    self.assertEqual(ld['breadcrumb']['@type'],'BreadcrumbList')
                self.assertEqual(json.loads(re.search(r'id="initial-data">(.*?)</script>',html)[1]),self.summary)
        self.assertNotRegex(read('index.html'),r'(?i)\bAEO\b|bookmarklet|X-Ray')

    def test_audio(self):
        for file in (ROOT/'scripts').glob('*.py'):
            self.assertNotRegex(read(file),r'math\.sin|\bwave\b')
        self.assertIn('createBiquadFilter',read('app.js'))

    def test_public_files(self):
        urls = [el.text for el in ElementTree.parse(ROOT/'sitemap.xml').findall('.//{*}loc')]
        self.assertCountEqual(urls,[BASE+p.relative_to(ROOT).as_posix().removesuffix('index.html') for p in PAGES])
        self.assertIn('Allow: /',read('robots.txt'))
        self.assertEqual(struct.unpack('>II',(ROOT/'og-image.png').read_bytes()[16:24]),(1200,630))
