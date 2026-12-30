"""Derive public aggregates and short, traceable excerpts from the supplied answers."""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
POS_QUIET_RE = re.compile(r'(?<![가-힣])(조용|저소음|무소음|정숙|quiet|silent|low noise)', re.I)
URL_RE = re.compile(r'https?://\S+', re.I)
DB_NUMBER_RE = re.compile(
    r'(?<![A-Za-z0-9/._-])\d{1,3}(?:\.\d+)?\s*(?:dB\(A\)|dBA|dB|㏈|데시벨)(?![A-Za-z0-9])',
    re.I,
)
WARNING_MARKERS = (
    '소음이 큰', '소음 주의', '소음이 다소', '시끄', '소음 발생',
    '소음이 있을', '소음 우려', '다소 시끄', '소음이 크', '소음 문제',
    '취침 시 거슬', '소리 크', '진동이 크', '진동 소음', 'noisy', 'loud',
)
NEGATED_WARN_RE = re.compile(r'(크지 않|적은 편|걱정 없|거의 없|방지|줄여|저감)')


def has_pos_quiet(row):
    return bool(POS_QUIET_RE.search(row['response_text']))


def has_db_number(row):
    cleaned = URL_RE.sub(' ', row['response_text'])
    return bool(DB_NUMBER_RE.search(cleaned))


def has_noise_warning(row):
    for sentence in re.split(r'(?<=[.!?])\s+|\n', row['response_text']):
        if any(m.lower() in sentence.lower() for m in WARNING_MARKERS) and not NEGATED_WARN_RE.search(sentence):
            return True
    return False


def brand_tokens(appliance):
    brand = appliance['brand']
    if brand == '삼성·LG 대표군':
        return ['삼성', 'samsung', '비스포크', '무풍', 'lg', '엘지', '휘센']
    tokens = {brand.replace('전자', '').replace(' 등', '').replace(' 대표군', ''), brand}
    mapping = {
        'LG': ['LG', '엘지', '휘센', '퓨리케어', '디오스'],
        '삼성': ['삼성', 'Samsung', '비스포크', '무풍'],
        '위닉스': ['위닉스', 'Winix', '뽀송'],
        '캐리어': ['캐리어', 'Carrier'],
        '쿠쿠': ['쿠쿠', 'Cuckoo'],
        '신일': ['신일', 'Shinil'],
        '파세코': ['파세코', 'Paseco'],
    }
    for key, extra in mapping.items():
        if key in brand:
            tokens.update(extra)
    return [t.lower() for t in tokens if t]


def stats(rows):
    pos_flags = [has_pos_quiet(r) for r in rows]
    db_flags = [has_db_number(r) for r in rows]
    warn_flags = [has_noise_warning(r) for r in rows]
    counts = dict(
        noise_related_mentions=sum(bool(r.get('has_quiet_claim')) for r in rows),
        pos_quiet=sum(pos_flags),
        pos_quiet_without_db=sum(p and not d for p, d in zip(pos_flags, db_flags)),
        with_db_number=sum(db_flags),
        with_noise_warning=sum(warn_flags),
    )
    return dict(
        total=len(rows),
        **counts,
        rates_pct={key: round(100 * n / len(rows), 1) for key, n in counts.items()},
    )


def engines(rows):
    labels = {r['model_id']: r['engine'] for r in rows}
    return [dict(model_id=k, engine=labels[k], **stats([r for r in rows if r['model_id'] == k]))
            for k in sorted(labels)]


def excerpts(rows):
    candidates = {}
    seen_answers = set()
    for row in rows:
        if not has_pos_quiet(row) or has_db_number(row):
            continue
        ans_key = (row['slug'], row['week'], row['model_id'])
        if ans_key in seen_answers:
            continue
        for sentence in re.split(r'(?<=[.!?])\s+|\n', row['response_text'].replace('**', '')):
            text = sentence.strip().lstrip('-*• ')
            if (15 <= len(text) <= 120 and text.endswith('.') and POS_QUIET_RE.search(text)
                    and not re.search(r'[|#\[\]*]|https|한눈에|혁신적인|스마트한|AI 기반|인사이트|솔루션', text)):
                if text not in candidates:
                    candidates[text] = dict(
                        text=text,
                        **{k: row[k] for k in ('engine', 'week', 'slug', 'category_label')},
                    )
                    seen_answers.add(ans_key)
                    break
    ranked = sorted(candidates, key=lambda t: ('조용' not in t, not t.endswith(('다.', '요.')), abs(len(t) - 48)))
    return [candidates[t] for t in ranked[:4]]


def acoustic(db, room_db, standards):
    delta = (db - room_db) / 10
    return dict(perceived_loudness_ratio=round(2 ** delta, 1), energy_ratio=round(10 ** delta, 1),
                exceeds={k: db > standards[k]['db'] for k in
                         ('kr_airborne_night', 'kr_airborne_day', 'who_bedroom_night')})


def install_group(appliance):
    slug = appliance['slug']
    if slug in ('paseco-window-ac', 'samsung-windowfit', 'lg-whisen-window-ac'):
        return 'window_ac'
    if slug == 'portable-single-ac':
        return 'portable_ac'
    if slug == 'studio-wall-inverter-ac':
        return 'wall_ac'
    return appliance['category']


def build_summary():
    raw, db = [json.loads((DATA / f'{name}.json').read_text(encoding='utf8'))
               for name in ('quiet_answers_4w', 'official_noise_db')]
    rows = raw['responses']
    weeks = sorted({r['week'] for r in rows})
    seen = set()
    for r in rows:
        key = (r['slug'], r['week'], r['model_id'])
        if key in seen:
            raise ValueError(f'Duplicate response key: {key}')
        seen.add(key)
    questions = []
    for q in raw['questions']:
        subset = [r for r in rows if r['slug'] == q['slug']]
        if not subset or len(weeks) < 1:
            raise ValueError(f"Empty coverage: {q['slug']}")
        questions.append(dict(slug=q['slug'], label=q['label'], prompt=q['prompt'], **stats(subset),
                              engines=engines(subset), quotes=excerpts(subset)))
    questions.sort(key=lambda q: (bool(q['with_db_number'] or q['with_noise_warning']), -q['pos_quiet']))
    appliances = db['appliances']
    for a in appliances:
        for key in ('summary', 'kca_rating', 'category_ko'):
            a.pop(key, None)
        a['install_group'] = install_group(a)
        q_rows = [r for r in rows if r['slug'] == a['question_slug']]
        tokens = brand_tokens(a)
        mentioned = [
            r for r in q_rows
            if any(t in (r['response_text'] + ' ' + ' '.join(r.get('brands', []))).lower() for t in tokens)
        ]
        a['genrank_total'] = len(q_rows)
        a['genrank_mentions'] = len(mentioned)
        a['genrank_no_db'] = sum(1 for r in mentioned if not has_db_number(r))
        peers = [b for b in appliances if install_group(b) == a['install_group']]
        for mode in ('sleep', 'max'):
            field = mode + '_db'
            best = min(peers, key=lambda b: b[field])
            a[mode] = dict(**acoustic(a[field], db['rooms'][1]['db'], db['standards']),
                           quieter=best['slug'] if best[field] < a[field] else None)
    models = engines(rows)
    quotes = [q['quotes'][0] for q in questions if q['quotes']]
    result = dict(
        weeks=weeks,
        total_responses=len(rows),
        truncated_count=sum(1 for r in rows if len(r['response_text']) >= 1600),
        **stats(rows),
        engines=models,
        model_count=len(models),
        questions=questions,
        quotes=quotes[:4],
        reference_db=db['rooms'][1]['db'],
        appliances=appliances,
        rooms=db['rooms'],
        standards=db['standards'],
    )
    text = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
    if '_'.join(['grk', '']) in text:
        raise ValueError('Unsafe data')
    (DATA / 'quiet_summary.json').write_text(text, encoding='utf8')
    return result


if __name__ == '__main__':
    build_summary()
