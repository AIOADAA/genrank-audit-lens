"""Build the static Korean listening pages. Run from any directory."""
import json
from html import escape as e
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont
import analyze_noise

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://aioadaa.github.io/genrank-audit-lens/'
GEN = 'https://www.genrank.com/ko-kr/'
TITLE = '밤 11시, 틀어도 되나?'
CSS = Path(__file__).with_name('inline.css').read_text(encoding='utf8')
ICON = quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#1B4332"/><path d="M4 23A12 12 0 0 1 28 23M16 23L22 10" stroke="#FBF9F4" stroke-width="3" fill="none"/></svg>')


def write(name, content):
    file = ROOT / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding='utf8', newline='\n')


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')


def dial(db):
    ticks = []
    for n in range(15, 66):
        angle = (n-40)*3.6
        color = '#B91C1C' if n >= 40 else '#92400E' if n > 30 else '#1B4332'
        major = n % 5 == 0
        ticks.append(f'<g transform="rotate({angle} 160 157)"><path d="M160 16v{17 if major else 8}" stroke="{color}" stroke-width="{4 if n==40 else 2 if major else 1}"/>')
        if major:
            ticks.append(f'<text transform="translate(160 49) rotate({-angle})" fill="{color}">{n}</text>')
        ticks.append('</g>')
    return f'''<svg id="meter-dial" viewBox="0 0 320 170" role="img" aria-label="15~65 dB 소음 눈금" text-anchor="middle" dominant-baseline="central">
    <path d="M12 157A148 148 0 0 1 308 157" fill="none" stroke="#D6CFC2" stroke-width="3"/>
    <path d="M160 9A148 148 0 0 1 308 157" fill="none" stroke="#B91C1C" stroke-width="3"/>
    {''.join(ticks)}<path id="needle" style="transform:rotate({(db-40)*3.6}deg)" d="M156 157L160 68L164 157Z" fill="#161616"/>
    <circle cx="160" cy="157" r="10" fill="#161616"/><circle cx="160" cy="157" r="4" fill="#FBF9F4"/></svg>'''


def verdict_for(db):
    if db > 40:
        return 'over', '40 dB 초과 · 야간 기준선 넘음'
    if db > 30:
        return 'warn', '30 초과~40 이하 · 밤 11시 주의'
    return 'safe', '30 dB 이하 · 수면 권장선 안'


def night_board(s):
    rows = sorted(s['appliances'], key=lambda b: b['max_db'] - b['sleep_db'], reverse=True)[:5]
    bars = ''
    for b in rows:
        gap = b['max_db'] - b['sleep_db']
        ratio = round(2 ** (gap / 10), 1)
        pct = min(100, round(gap / 30 * 100))
        bars += (
            f'<div class="gap-row">'
            f'<div class="gap-head"><a href="./listen/{b["slug"]}/">{e(b["name"])}</a>'
            f'<strong>{b["sleep_db"]}→{b["max_db"]} dB (+{gap} · {ratio}배)</strong></div>'
            f'<div class="gap-track"><i style="width:{pct}%"></i></div>'
            f'<small>취침↔최대 · GenRank 질문 언급 {b["genrank_mentions"]}건 중 dB 미검출 {b["genrank_no_db"]}건</small>'
            f'</div>'
        )
    return f'''<article id="night-board" class="reveal">
<h2>밤 11시 통과 가전 vs 아침까지 미룰 가전</h2>
<p class="fine">내 방 배경음(<strong id="board-room">{s["reference_db"]} dB</strong>)과 취침모드 참고치 기준 40 dB 야간선으로 자동 분류합니다. 누르면 바로 비교음으로 넘어갑니다.</p>
<div class="night-cols">
  <div class="night-col pass"><h3>40 dB 이하 · 밤 11시 통과 <span id="pass-count"></span></h3><div id="pass-list"></div></div>
  <div class="night-col wait"><h3>40 dB 초과 · 아침 권장 <span id="wait-count"></span></h3><div id="wait-list"></div></div>
</div>
<h3 class="gap-title">취침모드 vs 실사용 최대풍량 소음 격차 TOP 5</h3>
<p class="fine">AI가 “저소음”으로 취침모드 숫자만 말해도 실제 최대풍량에서는 체감 소리가 몇 배나 커질 수 있습니다.</p>
<div id="gap-list">{bars}</div>
</article>'''


def simulator(s, a):
    db = a['sleep_db']
    room = s['reference_db']
    style, verdict = verdict_for(db)
    presets = ''.join(f'<button data-room="{r["db"]}" aria-pressed="{str(room==r["db"]).lower()}">{r["label"]}<strong>{r["db"]} dB</strong></button>' for r in s['rooms'])
    cats = dict(all='전체', dehumidifier='제습기', ac='에어컨', purifier='공기청정기', fan='서큘레이터', dishwasher='식기세척기')
    pills = ''.join(f'<button data-category="{k}" aria-pressed="{str(k=="all").lower()}">{v}</button>' for k,v in cats.items())
    options = ''.join(f'<option value="{b["slug"]}" {"selected" if b==a else ""}>{e(b["name"])}</option>' for b in s['appliances'])
    return f'''<div id="instrument">
    <section id="pick-box"><h3><label for="appliance">어떤 가전을 틀까요?</label></h3><div class="group" id="categories">{pills}</div>
    <select id="appliance">{options}</select><a id="evidence" class="fine" href="{e(a['source_url'])}">{e(a['evidence_label'])}</a>
    <p class="fine" id="note">{e(a['sleep_db_note'])}</p>
    <p class="fine" id="genrank-meta">4주 질문 답 {a['genrank_total']}건 중 브랜드 언급 {a['genrank_mentions']}건 · 수집 본문에서 dB 숫자 미검출 {a['genrank_no_db']}건 (<a id="meta-q" href="{GEN}q/{a['question_slug']}">질문 ↗</a> · <a id="meta-e" href="{GEN}e/{quote(a['genrank_entity_slug'])}">브랜드 ↗</a>)</p></section>
    <section id="meter-box"><div id="settings">{e(a['name'])} · 취침모드</div>{dial(db)}
    <div aria-live="polite"><strong id="reading"><span id="db">{db}</span> <small>dB</small></strong>
    <b class="{style}" id="verdict">{verdict}</b><p id="delta">내 방 대비 {db-room:+} dB · 체감 약 {a['sleep']['perceived_loudness_ratio']:.1f}배</p>
    <p class="fine" id="meter-source">출처: <a id="meter-q" href="{GEN}q/{a['question_slug']}">GenRank.com 질문 ↗</a> · <a id="meter-e" href="{GEN}e/{quote(a['genrank_entity_slug'])}">브랜드 ↗</a> · {s['weeks'][-1]}</p>
    <div id="live-verdict-bar"><span id="live-verdict-pill">저장 자료 · {len(s['weeks'])}주 {s['total']}건</span><button type="button" id="hero-live-btn">최신 API 반영</button></div>
    <p class="fine">제품·조건 참고치 기준 · 수음 세대 5분 측정 및 실내 합산 소음과 다릅니다.</p></div>
    <div class="key"><span>30 dB<br>WHO 수면 권장</span><b>40 dB 야간 기준선<br>(22~06시)</b><span>45 dB<br>주간 기준선</span></div>
    <button id="alternative" class="wide" hidden></button></section>
    <section id="listen-box"><div class="row"><h3 id="playing" role="status">눌러서 소리 비교하기</h3><button id="stop">정지</button></div>
    <div class="group"><button data-mode="room">내 방 배경음<strong>{room} dB</strong></button><button data-mode="sleep">취침모드<strong>{db} dB</strong></button><button data-mode="max">실사용·최대풍량<strong>{a['max_db']} dB</strong></button></div>
    <label>출력 기준 볼륨<input id="volume" type="range" min="0" max="35" value="14"></label>
    <p class="fine">체감 차이를 압축한 합성 예시음입니다. 번갈아 재생하며 실제 스피커 출력 음량에 따라 체감 크기는 달라질 수 있습니다.</p></section>
    <section id="room-box"><h3>내 방 배경음 <span id="baseline">{room} dB</span></h3><div class="group">{presets}</div>
    <button class="wide" id="mic">내 방 조용한 정도 재기</button><p id="mic-status" role="status" class="fine">마이크 3초 상대 크기 계산 · 녹음 미저장 · 공인 소음계 아님.</p></section>
    <section id="share-box"><button class="wide primary" id="share">룸메이트·가족에게 이 소리 보내기</button>
    <p id="toast" role="status"></p><a id="shared" hidden>소리 카드 열기</a>
    <button class="wide" id="calendar">다음 밤 11시 다시 듣기 (.ics)</button>
    <p class="fine">매주 월요일 오전(한국 시간) GitHub Actions 자동 갱신 예정 · 북마크해 두고 다음 주 답변과 비교하세요.</p></section></div>'''


def live_api_box(slug):
    safe = e(quote(slug, safe=''))
    return f'''<article id="live-api-box"><h2>GenRank.com API 실시간 확인</h2>
<p class="fine">브라우저에서 <code id="live-api-url">https://www.genrank.com/api/v2/questions/{safe}/results</code>를 직접 조회해 ‘조용·저소음’ 표현과 dB 숫자 누락을 바로 분석합니다. 키는 <a href="https://www.genrank.com/api-key">GenRank 무료 발급</a> 후 입력할 수 있으며, 인증 요청 헤더에만 사용하고 입력란과 저장소에는 남기지 않습니다.</p>
<div class="live-api-controls">
<label for="genrank-key">GenRank API 키 (무료 계정 발급)</label>
<input id="genrank-key" type="password" autocomplete="off" spellcheck="false" placeholder="선택 입력 · 비워 두면 저장 자료로 표시">
<div class="row live-api-actions">
<button type="button" class="primary" id="live-genrank-btn">최신 GenRank.com API 확인</button>
<button type="button" id="live-genrank-retry" hidden>다시 시도</button>
</div></div>
<p id="live-api-status" role="status" aria-live="polite" class="fine">대기 중 · 응답 실패·지연 시 아래 4주 검증 자료로 계속 볼 수 있습니다.</p>
<div id="live-api-result" hidden></div></article>'''


def table(rows, root, questions=False):
    result = '<table><thead><tr><th scope="col">'+('질문 · 원문' if questions else 'AI 엔진')+'</th><th>답변</th><th>조용</th><th>dB</th><th>경고</th></tr></thead><tbody>'
    for row in rows:
        if questions:
            slug = row['slug']
            label = f'<a href="{root}q/{slug}/">{e(row["label"])}</a> <a href="{GEN}q/{slug}" aria-label="{e(row["label"])} 원문">↗</a>'
        else:
            label = e(row['engine'])
        result += f'<tr><th scope="row">{label}</th>'
        for key in ('total','pos_quiet','with_db_number','with_noise_warning'):
            hot = questions and (row[key]==0 or key=='pos_quiet' and row[key]==max(r[key] for r in rows))
            result += f'<td class="{"hot" if hot else ""}">{row[key]}</td>'
        result += '</tr>'
    return result + '</tbody></table>'


def findings(data, root):
    trunc = int(data.get('truncated_count', 0))
    trunc_note = f' (그중 {trunc}건은 1,600자에서 잘림)' if trunc else ''
    html = '<article id="findings"><h2>조용하다는 말에 숫자가 붙었을까?</h2>'
    html += f'<p class="fine">이 묶음 수집 본문(답변당 최대 1,600자) {data["total"]}건{trunc_note} 중 소음·야간 관련어 {data["noise_related_mentions"]}건, 그중 ‘조용·저소음·무소음·정숙’ 직접 표현 {data["pos_quiet"]}건, 그중 dB 숫자 미검출 {data["pos_quiet_without_db"]}건입니다. 경고는 부정·예방 문맥을 제외한 지정 경고어 일치 수입니다. · <a href="{GEN}">GenRank.com 원본 ↗</a></p>'
    if 'questions' in data:
        html += table(data['questions'], root, True)
    else:
        for key,label in [('pos_quiet','조용·저소음·무소음·정숙 표현'),('with_db_number','dB 표기'),('pos_quiet_without_db','조용 표현 후 dB 미검출'),('with_noise_warning','소음 경고')]:
            html += f'<p>{label} {data[key]}건 ({data["rates_pct"][key]}%)</p>'
    html += '<h3>AI별 답변 수</h3>' + table(data['engines'], root) + '</article>'
    html += '<article id="quotes"><h2>수집 본문에서 dB 숫자가 검출되지 않은 답변 발췌</h2>'
    for q in data['quotes']:
        html += f'<figure><blockquote>“{e(q["text"])}”</blockquote><figcaption>{e(q["engine"])} · {q["week"]} · {e(q["category_label"])} · <a href="{GEN}q/{q["slug"]}">GenRank 질문 원문 ↗</a></figcaption></figure>'
    return html + '</article>'


PASTE = '''<details id="paste-box"><summary>내가 받은 AI 답변에서 가전 찾기</summary>
<form><label for="paste">답변을 붙여 넣으세요. 이 기기에서만 확인합니다.</label><textarea id="paste" rows="4" required></textarea>
<button class="wide primary" type="submit">가전과 dB 표기 찾기</button></form><div role="status" id="matches"></div>
<p id="paste-miss" role="status" hidden>일치하는 제품이 없습니다. 제습기, 에어컨, 공기청정기, 서큘레이터, 식기세척기의 브랜드와 모델명을 함께 넣어 보세요.</p></details>'''


def page(s, path='', a=None, q=None):
    root = '../../' if path else './'
    name = a['name'] if a else q['prompt'] if q else TITLE
    title = e(name + (' | ' + TITLE if path else ''))
    hook = '밤 11시, 원룸·아기방에서 가전 결제 직전이나 처음 틀기 전에 엽니다. AI가 "조용하다"고 추천한 가전을 내 방 소음 위에 직접 들어 보세요.'
    desc = e(name + ' · ' + ('AI 답변의 조용 표현과 dB 표기를 확인하세요.' if q else hook))
    url = SITE + path
    schema = {'@context':'https://schema.org','@type':'WebPage' if path else 'WebApplication','url':url,'name':name,'inLanguage':'ko'}
    if path:
        schema['breadcrumb'] = {'@type':'BreadcrumbList','itemListElement':[
            {'@type':'ListItem','position':i,'name':n,'item':u} for i,(n,u) in enumerate([(TITLE,SITE),(name,url)],1)]}
    data = q or s
    eyebrow = f'출처: GenRank.com · {len(s["weeks"])}주 AI 답변 {data["total"]}건 분석'
    back = f'<a href="{root}">← {TITLE}</a>' if path else ''
    trunc_head = int(data.get('truncated_count', 0))
    trunc_head_note = f'(그중 {trunc_head}건은 1,600자에서 잘림) ' if trunc_head else ''
    lead = f'{len(s["weeks"])}주 수집 본문(답변당 최대 1,600자) {data["total"]}건 {trunc_head_note}중 {data["pos_quiet"]}건이 "조용·저소음·무소음·정숙"을 직접 적었고, 그중 {data["pos_quiet_without_db"]}건에서 dB 숫자가 검출되지 않았습니다.'
    content = '' if q else simulator(s, a or s['appliances'][0])
    target_slug = q['slug'] if q else (a or s['appliances'][0])['question_slug']
    live_box = live_api_box(target_slug)
    if a:
        slug = a['question_slug']
        content += live_box + f'''<article><h2>관련 질문과 브랜드</h2><a id="related" href="../../q/{slug}/">같은 종류의 가전과 답변 비교</a> · <a id="original" href="{GEN}q/{slug}">GenRank 질문</a> · <a id="brand" href="{GEN}e/{quote(a['genrank_entity_slug'])}">{e(a['brand'])} 정보</a> · <a href="{GEN}">GenRank에서 직접 찾기</a></article>'''
    elif q:
        content += f'<a href="{GEN}q/{q["slug"]}">GenRank 질문 원문 ↗</a><article><h2>비교해 들을 가전</h2>'
        for b in s['appliances']:
            if b['question_slug']==q['slug']:
                content += f'<a class="link" href="../../listen/{b["slug"]}/">{e(b["name"])}<small>{b["sleep_db"]}~{b["max_db"]} dB · {e(b["evidence_label"])}</small></a>'
        content += '</article>'+live_box+findings(q,root)
    else:
        content += night_board(s) + live_box + PASTE + findings(s,root)
    std = s['standards']
    notes = '휴대전화 마이크 측정값은 참고용이며 공인 소음계 측정값이 아닙니다. 상대 음량을 모사한 합성음으로 실제 스피커 출력 음량에 따라 체감 크기는 달라질 수 있습니다.' if q else ''
    html_out = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:url" content="{url}"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:image" content="{SITE}og-image.png">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{SITE}og-image.png">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; connect-src 'self' https://www.genrank.com; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; font-src https://cdn.jsdelivr.net data:; img-src 'self' data: https:;">
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,{ICON}">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<style>{CSS}</style><script type="application/ld+json">{encode(schema)}</script><script defer src="{root}app.js"></script></head>
<body data-root="{root}" data-slug="{a['slug'] if a else ''}" data-question="{q['slug'] if q else ''}"><main>
<header>{back}<div class="eyebrow">{eyebrow}<span class="signal" aria-hidden="true">{'<i></i>'*9}</span></div>
<aside id="notice" role="status" hidden><span></span> <button id="retry" hidden>다시 시도</button></aside>
<h1>{e(name)}</h1>{'' if q else f'<p>{hook}</p>'}<p id="lead">{lead} · <a href="{GEN}q/{target_slug}">GenRank 원문 ↗</a> · <a href="#live-api-box">API 실시간 확인 ↓</a></p></header>{content}
<article id="sources"><h2>소리의 기준과 출처</h2>
<p><a href="{std['kr_airborne_night']['source_url']}">환경부·국토교통부 별표</a> · 공동주택 공기전달 소음은 수음 세대에서 5분간 측정한 등가소음도 기준입니다. 제품 수치만으로 법 위반이나 수면 안전을 판단할 수 없습니다.</p>
<p><a href="https://www.who.int/publications/i/item/a68672">WHO Guidelines for Community Noise (1999)</a> · 침실 연속 소음 30 dB 권장의 직접 근거입니다. <a href="{std['who_bedroom_night']['source_url']}">Night Noise Guidelines (2009)</a>를 함께 참고했습니다.</p>
<p><a href="{s['appliances'][0]['source_url']}">한국소비자원 비교공감 제2024-12호</a> · 제습기 비교시험. 개별 수치가 없으면 등급·동급 범위의 참고값을 사용했습니다. 취침모드는 최소 풍량을 포함합니다.</p>
<p><a href="{GEN}q/{target_slug}">GenRank.com 질문 원문 ↗</a> · API v2 수집 · <a href="{root}data/quiet_answers_4w.json">저장 스냅숏 JSON</a> · 측정 주차 {' · '.join(s['weeks'])}</p>{f'<p class="fine">{notes}</p>' if notes else ''}</article></main>
<footer>출처: GenRank.com · 비공식 독립 제작 도구 · <a href="https://github.com/aioadaa/genrank-audit-lens">GitHub 저장소</a></footer>
<script type="application/json" id="initial-data">{encode(s)}</script></body></html>'''
    assert html_out.count('id="live-api-box"') == 1
    assert html_out.count('id="live-genrank-btn"') == 1
    assert html_out.count('id="live-genrank-retry"') == 1
    assert html_out.count('id="live-api-status"') == 1
    assert '{slug}' not in html_out
    write(path+'index.html', html_out)
    return url


def poster(s):
    import cmath
    import math
    def font(size, bold=False):
        windows = Path('C:/Windows/Fonts/malgun'+('bd' if bold else '')+'.ttf')
        linux = '/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc'
        return ImageFont.truetype(str(windows) if windows.exists() else linux, size, index=0 if windows.exists() else 1)
    img = Image.new('RGB',(1200,630),'#F4F1EA')
    draw = ImageDraw.Draw(img)
    pine,red = '#1B4332','#B91C1C'
    draw.line((64,58,1136,58),pine,6)
    draw.text((64,148),TITLE,'#161616',font(74,True))
    draw.text((64,300),f'"조용하다"고 적은 AI 답변 {s["pos_quiet"]}건 중',pine,font(34,True))
    draw.text((64,352),f'{s["pos_quiet_without_db"]}건엔 dB 숫자가 없었습니다.',red,font(36,True))
    draw.text((64,430),f'4주 한국어 답변 {s["total"]}건 · 6개 AI 답변 원문 분석', '#4A463F', font(24))
    draw.text((64,518),'출처: GenRank.com',pine,font(26,True))
    cx, cy, r_outer = 975, 390, 152
    draw.arc((cx-r_outer,cy-r_outer,cx+r_outer,cy+r_outer),180,270,pine,10)
    draw.arc((cx-r_outer,cy-r_outer,cx+r_outer,cy+r_outer),270,360,red,10)
    for db_tick in range(15, 66, 5):
        deg = 180 + (db_tick - 15) * 3.6
        p_in = cmath.rect(r_outer - (26 if db_tick % 10 == 0 else 16), math.radians(deg))
        p_out = cmath.rect(r_outer - 6, math.radians(deg))
        color = red if db_tick >= 40 else '#92400E' if db_tick > 30 else pine
        w = 5 if db_tick == 40 else 3
        draw.line((cx+p_in.real, cy+p_in.imag, cx+p_out.real, cy+p_out.imag), color, w)
    needle = cmath.rect(112, math.radians(180 + (50 - 15) * 3.6))
    draw.line((cx, cy, cx+needle.real, cy+needle.imag), '#161616', 7)
    draw.ellipse((cx-13, cy-13, cx+13, cy+13), fill='#161616')
    draw.ellipse((cx-5, cy-5, cx+5, cy+5), fill='#F4F1EA')
    draw.text((cx-36, cy-r_outer-40), '40 dB', red, font(24, True))
    draw.text((cx-46, cy+16), '예시 50 dB', '#161616', font(18, True))
    draw.text((cx-r_outer-8, cy+14), '15', pine, font(22, True))
    draw.text((cx+r_outer-22, cy+14), '65', red, font(22, True))
    img.save(ROOT/'og-image.png')


if __name__ == '__main__':
    summary = analyze_noise.build_summary()
    urls = [page(summary)]
    urls += [page(summary, 'listen/'+a['slug']+'/', a=a) for a in summary['appliances']]
    urls += [page(summary, 'q/'+q['slug']+'/', q=q) for q in summary['questions']]
    write('sitemap.xml','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{url}</loc></url>\n' for url in urls)+'</urlset>\n')
    write('robots.txt',f'User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n')
    poster(summary)
    print(f"Built {len(urls)} pages from {summary['total']} answers.")
