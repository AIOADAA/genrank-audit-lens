'use strict';
const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
const {root, slug, question} = document.body.dataset;
const base = new URL(root, location.href);
const query = new URLSearchParams(location.search);
let data = JSON.parse($('#initial-data').textContent);

// Centre frequency, resonance, modulation rate and depth. Filter offline so
// each loop can be RMS-matched before applying the mode's relative level.
const spectra = {
  room: [340, .55, .25, .03], compressor_hum: [112, 4, 1.5, .09],
  window_ac: [176, 2.6, 2.25, .12], portable_ac: [138, 3, 3.5, .15],
  gentle_air: [450, .65, .25, .05], airflow_soft: [730, .7, .5, .06],
  airflow_bright: [1250, .8, .75, .07], fan_blade: [560, 1.1, 12, .17],
  water_swish: [950, 1.4, .5, .43]
};
class QuietAudioEngine {
  cache = new Map();
  revision = 0;
  context() {
    return this.ctx ??= new AudioContext();
  }
  async noise(profile, high) {
    const rate = this.ctx.sampleRate;
    const offline = new OfflineAudioContext(1, 4 * rate, rate);
    const source = offline.createBufferSource();
    source.buffer = offline.createBuffer(1, 4 * rate, rate);
    const samples = source.buffer.getChannelData(0);
    const [hz, q, speed, depth] = spectra[profile];
    let brown = 0, slow = 0, middle = 0, fast = 0;
    for (let i = 0; i < samples.length; i++) {
      const white = Math.random() * 2 - 1;
      brown = brown * .992 + white * .025;
      slow = slow * .99765 + white * .099046;
      middle = middle * .963 + white * .2965164;
      fast = fast * .57 + white * 1.0526913;
      const pink = (slow + middle + fast + white * .1848) * .1;
      samples[i] = pink + brown * (hz < 200 ? 1.5 : .22);
    }
    const eq = offline.createBiquadFilter();
    eq.type = 'bandpass';
    eq.frequency.value = hz * (high ? 1.28 : 1);
    eq.Q.value = q;
    const air = offline.createBiquadFilter();
    air.type = 'lowpass';
    air.frequency.value = high ? 2400 : 1200;
    const mix = offline.createGain();
    mix.gain.value = high ? .21 : .11;
    source.connect(eq).connect(offline.destination);
    source.connect(air).connect(mix).connect(offline.destination);
    source.start();
    const buffer = await offline.startRendering();
    const x = buffer.getChannelData(0);
    let power = 0, peak = 0;
    for (let i = 0; i < x.length; i++) {
      const phase = 2 * Math.PI * i / rate;
      const envelope = 1 + depth * Math.cos(speed * phase) + depth * .32 * Math.cos(.75 * phase);
      x[i] *= envelope * Math.min(1, i / 128, (x.length - i - 1) / 128);
      power += x[i] ** 2;
      peak = Math.max(peak, Math.abs(x[i]));
    }
    const scale = Math.min(.14 / Math.sqrt(power / x.length), 1 / peak);
    for (let i = 0; i < x.length; i++) x[i] *= scale;
    return buffer;
  }
  fade() {
    if (!this.voice) return;
    const {source, gain} = this.voice;
    gain.gain.setTargetAtTime(0, this.ctx.currentTime, .025);
    source.stop(this.ctx.currentTime + .25);
    this.voice = null;
  }
  stop() {
    this.revision++;
    this.fade();
  }
  volume() {
    const ceiling = Math.min(.35, Number($('#volume').value) / 100);
    // Fixed reference keeps the same appliance at the same level across A/B/C.
    const level = ceiling * 2 ** ((currentDb() - 65) / 10);
    this.voice?.gain.gain.setTargetAtTime(level, this.ctx.currentTime, .035);
  }
  async play() {
    const revision = ++this.revision;
    const ctx = this.context();
    await ctx.resume();
    const profile = mode === 'room' ? 'room' : selected.acoustic_profile;
    const key = `${profile}:${mode}`;
    if (!this.cache.has(key)) this.cache.set(key, this.noise(profile, mode === 'max'));
    const buffer = await this.cache.get(key);
    if (revision !== this.revision) return;
    this.fade();
    const source = ctx.createBufferSource(), gain = ctx.createGain();
    source.buffer = buffer;
    source.loop = true;
    gain.gain.value = 0;
    source.connect(gain).connect(ctx.destination);
    this.voice = {source, gain};
    this.volume();
    source.start();
  }
}

const audio = new QuietAudioEngine();
const key = 'quiet11_v8';
let saved;
try { saved = JSON.parse(localStorage.getItem(key)); } catch {}
const find = id => data.appliances.find(a => a.slug === id);
let selected = find(slug || saved?.slug) || data.appliances[0];
const valid = n => Number.isInteger(n) && n >= 22 && n <= 65;
const requested = Number(query.get('room'));
let room = valid(requested) ? requested : valid(saved?.room) ? saved.room : data.reference_db;
const comparisons = Array.isArray(saved?.history) ? saved.history.slice(-19) : [];
const validMode = m => m === 'room' || m === 'sleep' || m === 'max';
const requestedMode = query.get('mode');
let mode = validMode(requestedMode) ? requestedMode : validMode(saved?.mode) ? saved.mode : 'sleep';
let playing = false, measuring = false;
const labels = {room:'내 방 배경음', sleep:'취침모드', max:'실사용·최대풍량'};
const currentDb = () => mode === 'room' ? room : selected[mode + '_db'];
const shareUrl = () => new URL(`listen/${selected.slug}/?room=${room}&mode=${mode}`, base).href;

function render(record = true) {
  const db = currentDb(), diff = db - room;
  const standards = data.standards;
  const [style, verdict] = db > standards.kr_airborne_night.db ? ['over','40 dB 초과 · 야간 기준선 넘음'] :
    db > standards.who_bedroom_night.db ? ['warn','30 초과~40 이하 · 밤 11시 주의'] : ['safe','30 dB 이하 · 수면 권장선 안'];
  $('#needle').style.transform = `rotate(${(db - 40) * 3.6}deg)`;
  $('#db').textContent = db;
  $('#verdict').className = style;
  $('#verdict').textContent = verdict;
  $('#settings').textContent = mode === 'room' ? labels.room : `${selected.name} · ${labels[mode]}`;
  $('#delta').textContent = `내 방 대비 ${diff > 0 ? '+' : ''}${diff} dB · 체감 약 ${(2 ** (diff / 10)).toFixed(1)}배`;
  $('#baseline').textContent = room + ' dB';
  for (const b of all('[data-room]')) b.setAttribute('aria-pressed', +b.dataset.room === room);
  for (const b of all('[data-mode]')) {
    const m = b.dataset.mode;
    b.setAttribute('aria-pressed', m === mode && playing);
    b.querySelector('strong').textContent = (m === 'room' ? room : selected[m+'_db']) + ' dB';
  }
  $('#appliance').value = selected.slug;
  if (slug) {
    $('h1').textContent = selected.name;
    document.title = `${selected.name} | 밤 11시, 틀어도 되나?`;
    try { history.replaceState(null, '', shareUrl()); } catch {}
    $('#related').href = new URL(`q/${selected.question_slug}/`,base);
    $('#original').href = `https://www.genrank.com/ko-kr/q/${selected.question_slug}`;
    $('#brand').href = `https://www.genrank.com/ko-kr/e/${encodeURIComponent(selected.genrank_entity_slug)}`;
    $('#brand').textContent = selected.brand + ' 정보';
  }
  $('#evidence').textContent = selected.evidence_label;
  $('#evidence').href = selected.source_url;
  $('#note').textContent = `취침 ${selected.sleep_db} dB · ${selected.sleep_db_note} / 최대 ${selected.max_db} dB · ${selected.max_db_note}`;
  const gm = $('#genrank-meta');
  if (gm) {
    gm.textContent = `4주 질문 답 ${selected.genrank_total}건 중 브랜드 언급 ${selected.genrank_mentions}건 · 답 전체에 dB 미표기 ${selected.genrank_no_db}건 (`;
    const aq = document.createElement('a');
    aq.id = 'meta-q';
    aq.href = `https://www.genrank.com/ko-kr/q/${selected.question_slug}`;
    aq.textContent = '질문 ↗';
    const ae = document.createElement('a');
    ae.id = 'meta-e';
    ae.href = `https://www.genrank.com/ko-kr/e/${encodeURIComponent(selected.genrank_entity_slug)}`;
    ae.textContent = '브랜드 ↗';
    gm.append(aq, ' · ', ae, ')');
  }
  const compareMode = mode === 'room' ? 'max' : mode;
  const alt = find(selected[compareMode].quieter);
  $('#alternative').hidden = !alt;
  if (alt) {
    const short = a => `${a.name.split(' ')[0]} ${a[compareMode+'_db']} dB`;
    const mLabel = compareMode === 'max' ? '최대 풍량 비교' : '취침모드 비교';
    $('#alternative').textContent = `${mLabel}: ${short(selected)} → ${short(alt)}`;
    $('#alternative').onclick = () => choose(alt, compareMode);
  }
  $('#playing').textContent = playing ? `${labels[mode]} · ${verdict}` : '눌러서 소리 비교하기';
  $('#playing').className = playing && style === 'over' ? 'hot' : '';
  if (!record) return;
  $('#toast').textContent = '';
  $('#shared').hidden = true;
  const state = {slug:selected.slug, room, mode};
  comparisons.push(state);
  if (comparisons.length > 20) comparisons.shift();
  try { localStorage.setItem(key, JSON.stringify({...state, history:comparisons})); } catch {}
  if (playing) audio.play().catch(() => stop('오디오를 재생할 수 없습니다. 브라우저 설정을 확인하세요.'));
}
function stop(message = '재생 정지') {
  playing = false;
  audio.stop();
  render(false);
  $('#playing').textContent = message;
}
function filter(category) {
  for (const b of all('[data-category]')) b.setAttribute('aria-pressed', b.dataset.category === category);
  const options = data.appliances.filter(a => category === 'all' || category === a.category);
  $('#appliance').replaceChildren(...options.map(a => new Option(a.name, a.slug)));
  if (!options.includes(selected)) selected = options[0];
}
function choose(a, m) {
  if (measuring) return;
  selected = a;
  mode = m;
  playing = true;
  filter('all');
  render();
  $('#meter-box').scrollIntoView();
}

async function measure() {
  stop();
  measuring = true;
  let stream, analyser, source;
  const status = $('#mic-status');
  $('#mic').disabled = true;
  for (const b of all('[data-mode], #alternative, #matches button')) b.disabled = true;
  status.textContent = '마이크 접근을 허용해 주세요.';
  try {
    const ctx = audio.context();
    await ctx.resume();
    stream = await navigator.mediaDevices.getUserMedia({audio:true});
    source = ctx.createMediaStreamSource(stream);
    analyser = ctx.createAnalyser();
    analyser.fftSize = 2048;
    source.connect(analyser);
    const frame = new Float32Array(analyser.fftSize);
    let power = 0, samples = 0;
    status.textContent = '3초간 측정 중입니다. 잠시 조용히 해 주세요.';
    await new Promise(resolve => {
      const timer = setInterval(() => {
        analyser.getFloatTimeDomainData(frame);
        for (const x of frame) power += x*x;
        samples += frame.length;
      }, 45);
      setTimeout(() => { clearInterval(timer); resolve(); }, 3000);
    });
    if (!samples || !power) throw Error('No signal');
    room = Math.min(65, Math.max(22, Math.round(90 + 20 * Math.log10(Math.sqrt(power/samples)))));
    status.textContent = `내 방 약 ${room} dB · 기기별 보정 없이 RMS에 임의 기준을 적용한 상대값입니다.`;
    render();
  } catch {
    status.textContent = '마이크를 사용할 수 없습니다. 위에서 방을 선택해 주세요.';
  } finally {
    measuring = false;
    stream?.getTracks().forEach(t => t.stop());
    source?.disconnect();
    analyser?.disconnect();
    $('#mic').disabled = false;
    for (const b of all('[data-mode], #alternative, #matches button')) b.disabled = false;
  }
}

async function share() {
  const url = shareUrl();
  $('#shared').href = url;
  $('#shared').hidden = false;
  try {
    await navigator.clipboard.writeText(url);
    $('#toast').textContent = '소리 카드 주소를 복사했습니다. 대화창에 붙여 넣으세요.';
  } catch {
    $('#toast').textContent = '아래 링크를 길게 눌러 복사해 주세요.';
  }
  if (navigator.share) {
    try { await navigator.share({title:selected.name, url}); } catch {}
  } else {
    window.open(url, '_blank', 'noopener,noreferrer');
  }
}
function reminder() {
  const now = new Date(), start = new Date(now.getTime() + 9*3600000);
  start.setUTCHours(14, 0, 0, 0);
  if (start <= now) start.setUTCDate(start.getUTCDate()+1);
  const stamp = t => t.toISOString().replace(/[-:]/g,'').replace(/\.\d+Z$/, 'Z');
  const lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Quiet11//KO','BEGIN:VEVENT',
    `UID:${now.getTime()}@quiet11`, `DTSTAMP:${stamp(now)}`, `DTSTART:${stamp(start)}`,
    `DTEND:${stamp(new Date(+start + 600000))}`, 'SUMMARY:밤 11시 가전 소리 다시 듣기',
    `URL:${shareUrl()}`.replace(/.{73}(?=.)/g, '$&\r\n '), 'BEGIN:VALARM','TRIGGER:PT0S',
    'ACTION:DISPLAY','DESCRIPTION:가전 소리 다시 듣기','END:VALARM','END:VEVENT','END:VCALENDAR',''];
  const link = document.createElement('a');
  link.download = 'quiet11.ics';
  link.href = URL.createObjectURL(new Blob([lines.join('\r\n')], {type:'text/calendar;charset=utf-8'}));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  $('#toast').textContent = `${start.getUTCMonth()+1}월 ${start.getUTCDate()}일 밤 11시(한국 시간) 일정입니다.`;
}

function matchAnswer(event) {
  event.preventDefault();
  const norm = s => s.normalize('NFKC').toLowerCase().replace(/[\s\-_·]+/g,'');
  const rawText = $('#paste').value;
  const text = norm(rawText);
  const brandKeys = ['lg','엘지','삼성','samsung','파세코','paseco','위닉스','winix','캐리어','carrier','쿠쿠','cuckoo','신일','shinil'];
  const mentionedBrands = brandKeys.filter(b => text.includes(b));
  const shortAlias = new Set(['s10','s11']);
  const hits = data.appliances.filter(a => {
    const aliasHit = [a.name,...a.aliases].some(name => {
      const k = norm(name);
      if (shortAlias.has(k)) {
        return text.includes('신일') && new RegExp(`(?<![a-z0-9])${k}(?![a-z0-9])`,'i').test(rawText);
      }
      return k.length >= 2 && text.includes(k);
    });
    if (!aliasHit) return false;
    if (mentionedBrands.length > 0) {
      const aBrand = norm(a.brand);
      const okBrand = mentionedBrands.some(b =>
        aBrand.includes(b) ||
        (b === 'lg' && aBrand.includes('lg')) ||
        (b === '엘지' && aBrand.includes('lg')) ||
        (b === 'samsung' && aBrand.includes('삼성'))
      );
      if (!okBrand) return false;
    }
    return true;
  });
  const cleaned = rawText.replace(/https?:\/\/\S+/gi,' ');
  const hasDb = /(?<![A-Za-z0-9/._-])\d{1,3}(?:\.\d+)?\s*(?:dB\(A\)|dBA|dB|㏈|데시벨)(?![A-Za-z0-9])/i.test(cleaned);
  $('#paste-miss').hidden = hits.length > 0;
  $('#matches').replaceChildren();
  for (const a of hits) {
    const p = document.createElement('p'), button = document.createElement('button');
    p.textContent = `${a.name} · ${a.evidence_label} · ${hasDb ? '입력문에 dB 표기 있음' : '입력문에 dB 표기 없음'}`;
    button.textContent = '이 가전 바로 들어 보기';
    button.onclick = () => choose(a, 'sleep');
    $('#matches').append(p, button);
  }
}

async function refresh(simulate = false) {
  const controller = new AbortController();
  const notice = $('#notice');
  notice.hidden = $('#retry').hidden = true;
  const slow = setTimeout(() => {
    notice.hidden = false;
    $('#notice span').textContent = '최신 자료를 확인하고 있습니다. 먼저 화면의 자료를 이용하세요.';
  }, 3000);
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(new URL('data/quiet_summary.json', base), {signal:controller.signal, cache:'no-cache'});
    if (!response.ok || simulate) throw Error('Unavailable');
    const fresh = await response.json();
    if (!fresh || !Array.isArray(fresh.appliances) || !Array.isArray(fresh.questions) || !(fresh.total_responses > 0)) {
      throw Error('Invalid schema');
    }
    if (JSON.stringify(fresh) !== JSON.stringify(data)) {
      // Keep server-rendered tables, dates and quotes together as one edition.
      $('#notice span').textContent = '새 측정 자료가 있습니다. 페이지를 새로고침해 주세요.';
      notice.hidden = false;
      return;
    }
    data = fresh;
    selected = find(selected.slug);
    if (!question && !playing) render(false);
    notice.hidden = true;
  } catch {
    $('#notice span').textContent = '최신 자료를 받지 못했습니다. 저장된 자료로 계속 볼 수 있습니다.';
    notice.hidden = $('#retry').hidden = false;
  } finally {
    clearTimeout(slow);
    clearTimeout(timeout);
  }
}
if (!question) {
  for (const b of all('[data-room]')) b.onclick = () => { room = +b.dataset.room; render(); };
  for (const b of all('[data-category]')) b.onclick = () => { filter(b.dataset.category); render(); };
  for (const b of all('[data-mode]')) b.onclick = () => {
    if (measuring) return;
    mode = b.dataset.mode;
    playing = true;
    render();
  };
  $('#appliance').onchange = event => { selected = find(event.target.value); render(); };
  $('#stop').onclick = () => stop();
  $('#mic').onclick = measure;
  $('#volume').oninput = () => audio.volume();
  $('#share').onclick = share;
  $('#calendar').onclick = reminder;
  if ($('#paste-box')) $('#paste-box form').onsubmit = matchAnswer;
  window.addEventListener('pagehide', () => stop());
  render(false);
}
$('#retry').onclick = () => refresh();
refresh(query.get('fail') === '1');
