(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const {week, generated_at, source_xray} = JSON.parse($('data').textContent);
  const {domains, detective_rounds: rounds} = source_xray;
  const origin = 'https://www.genrank.com/ko-kr/';
  const catUrl = cat => origin + 'c/' + encodeURIComponent(cat.key);
  const count = n => n.toLocaleString('ko-KR');
  const fmtPct = (n, total) => {
    if (!total) return '0.0%';
    const raw = (100 * n) / total;
    return n > 0 && raw < 0.05 ? '<0.1%' : raw.toFixed(1) + '%';
  };
  function node(tag, text = '', cls = '') {
    const el = document.createElement(tag);
    el.textContent = text;
    el.className = cls;
    return el;
  }
  function link(text, href) {
    const a = node('a', text + ' ↗');
    a.href = href;
    return a;
  }
  function button(text, click) {
    const b = node('button', text);
    b.onclick = click;
    return b;
  }
  function read(key, fallback) {
    try { return JSON.parse(localStorage.getItem(key)) ?? fallback; }
    catch { return fallback; }
  }
  function store(key, data) {
    try { localStorage.setItem(key, JSON.stringify(data)); }
    catch { toast('브라우저 저장이 꺼져 있어 이번 화면에서만 유지됩니다.'); }
  }
  let timer;
  function toast(text) {
    clearTimeout(timer);
    $('toast').textContent = text;
    timer = setTimeout(() => $('toast').replaceChildren(), 2800);
  }
  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      toast('복사했습니다.');
    } catch { window.prompt('전체 선택 후 복사하세요.', text); }
  }
  function download(name, blob) {
    const a = node('a');
    a.download = name;
    a.href = URL.createObjectURL(blob);
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }

  function kit(inputHost, statKey, data) {
    const blind = data?.per_model.filter(m => m.responses === 0).map(m => m.label) || [];
    const cats = data?.categories || [];
    const chatBlind = data?.per_model.filter(m => /^(openai|anthropic|google)\//.test(m.model_id) && m.responses === 0).length === 3;
    const status = data?.scope !== 'global' ? 'AI별 측정값 없음' : `미관측: ${blind.join(', ') || '없음'}`;
    const basis = statKey && statKey !== inputHost ? ` (${statKey} 통계 기준)` : '';
    $('kit-host').textContent = `${inputHost}${basis} · ${status}`;
    $('tasks').replaceChildren(...[
      chatBlind ? 'GPT·Claude·Gemini 측정 답변에서 인용이 관측되지 않았습니다. 포털 밖 공식 사이트에도 제목과 원문을 구조화한 HTML로 게시하세요.' :
        `${inputHost}의 대표 문서에 저자, 갱신일과 원본 URL을 표시하세요.`,
      data?.exclusive_model ? `이번 주 6곳 중 ${data.exclusive_model}에서만 관측됐습니다. 다른 검색 경로에서도 원문을 찾도록 사이트맵과 내부 링크를 점검하세요.` :
        blind.length ? `${blind.join(', ')}의 크롤러 허용 정책과 공개 문서 접근성을 확인하세요.` : 'robots.txt와 실제 문서 응답 상태를 확인하세요.',
      cats.length ? `${cats.map(c => c.name_ko).join(', ')} 분야의 인용 문서를 아래 링크에서 확인하고 관련 질문에 대한 근거를 보강하세요.` : '대표 질문과 출처 URL을 기록해 다음 주에도 확인하세요.'
    ].map(text => node('li', text)));
    $('template').value = [
      `# ${inputHost}`, '', '> 사이트의 목적과 대상 독자를 직접 입력하세요.', '', '## 주요 문서',
      '- 실제 공개 확인된 홈·대표 문서 URL을 `- [제목](https://...): 한 줄 설명` 형식으로 추가하세요.', '',
      `## Reference`, `- [GenRank.com 홈](${origin}): ${week}${basis} · ${status}`,
      ...cats.map(c => `- [${c.name_ko}](${catUrl(c)}): 분야별 인용 출처`)
    ].join('\n');
  }
  $('copy-kit').onclick = () => copy($('template').value);
  $('save-kit').onclick = () => download('llms.txt', new Blob([$('template').value], {type:'text/plain;charset=utf-8'}));
  $('copy-bookmark').onclick = () => copy($('bookmarklet-link').getAttribute('href'));
  $('bookmarklet-link').onclick = event => {
    event.preventDefault();
    toast('북마크바로 끌어 놓거나 코드를 복사하세요.');
  };

  const historyKey = 'gxray_history_v7';
  let recent = read(historyKey, []);
  function scan(input, remember = true) {
    let host;
    try {
      const value = input.trim();
      const url = new URL(/^https?:\/\//i.test(value) ? value : 'https://' + value);
      host = url.hostname.toLowerCase().replace(/^www\./, '').replace(/\.+$/, '');
      if (!host.includes('.') || url.username || url.password || !/^[a-z0-9.-]+$/.test(host)) throw Error();
    } catch { toast('도메인 또는 웹 주소를 확인하세요.'); return; }
    let key = host;
    while (key && !Object.hasOwn(domains, key)) key = key.split('.').slice(1).join('.');
    const data = domains[key];
    $('domain').value = host;
    $('host').textContent = host + (key && key !== host ? ` · ${key} 기준` : '');
    for (const b of document.querySelectorAll('[data-domain]')) {
      b.setAttribute('aria-pressed', String(b.dataset.domain === key));
    }
    const summary = $('summary'), meters = $('meters');
    summary.replaceChildren(node('small', key || host));
    meters.replaceChildren();
    if (data?.scope === 'global') {
      summary.append(node('strong', `6곳 중 ${6-data.blind_models}곳 인용`),
        node('b', `미관측 ${data.blind_models}곳`, data.blind_models ? 'blind' : 'allow'));
      if (data.self_loop) summary.append(node('b', '자기 인용 루프 관측', 'loop'));
      if (data.exclusive_model) summary.append(node('b', `이번 주 ${data.exclusive_model}에서만 관측`, 'seen'));
      for (const m of [...data.per_model].sort((a,b) => b.responses/Math.max(1,b.answers) - a.responses/Math.max(1,a.answers))) {
        const row = node('div', '', 'measure ' + (m.responses ? 'seen' : 'blind'));
        const track = node('i'), bar = node('u');
        bar.style.width = (m.responses && m.rate_pct === 0 ? 0.8 : m.rate_pct) + '%';
        track.append(bar);
        row.append(node('span', m.label), node('b', `${count(m.responses)} / ${count(m.answers)} · ${fmtPct(m.responses, m.answers)}`), track);
        meters.append(row);
      }
    } else {
      summary.append(node('strong', data ? `분야 합산 ${count(data.total_responses)}건` : '집계 범위 밖'));
      meters.append(node('p', data ? '분야별 상위 출처에만 포함됩니다. AI별 인용률은 제공되지 않습니다.' : '이번 주 상위 출처 목록에 없습니다. 인용이 0건이라는 뜻은 아닙니다.'));
    }
    const cats = data?.categories || [];
    $('links').replaceChildren(link('GenRank.com 홈', origin), ...cats.map(c => link(c.name_ko, catUrl(c))));
    kit(host, key, data);
    if (remember) {
      recent = [host, ...recent.filter(h => h !== host)].slice(0, 5);
      store(historyKey, recent);
    }
    $('history').replaceChildren(...recent.map(h => button(h, () => scan(h))));
    if (recent.length) $('history').prepend(node('small', '최근'));
  }
  document.querySelectorAll('[data-domain]').forEach(b => b.onclick = () => scan(b.dataset.domain));
  $('scan').onsubmit = e => { e.preventDefault(); scan($('domain').value); };
  scan(recent[0] || 'blog.naver.com', false);

  const gameKey = 'gxray_detective_v7';
  const weeks = read(gameKey, {});
  const state = weeks[week] ??= {answers: [], score: 0, streak: 0};
  const game = $('game');
  function play(i) {
    const round = rounds[i];
    const selected = state.answers[i];
    const locked = selected !== undefined;
    game.replaceChildren(node('p', `${week} · ${i+1} / ${rounds.length} · ${state.score}점 · ${state.streak}주 연속 완료`), node('h3', round.question));
    const choices = node('div', '', 'actions');
    round.choices.forEach((choice, j) => {
      const option = button(choice, () => {
        if (state.answers.length !== i) return;
        state.answers.push(j);
        if (j === round.answer_index) state.score++;
        if (state.answers.length === rounds.length) {
          const prev = new Date(Date.parse(week) - 7 * 86400000).toISOString().slice(0,10);
          state.streak = 1 + (weeks[prev]?.streak || 0);
        }
        store(gameKey, weeks);
        play(i);
      });
      option.disabled = locked;
      option.setAttribute('aria-pressed', String(selected === j));
      if (locked && j === round.answer_index) option.className = 'correct';
      choices.append(option);
    });
    game.append(choices);
    if (!locked) return;
    const right = selected === round.answer_index;
    game.append(node('p', (right ? '정답! ' : `정답은 ${round.choices[round.answer_index]}입니다. `) + round.explanation, right ? 'allow' : 'blind'), link(round.source_label || 'GenRank.com 홈', round.genrank_url));
    if (i+1 < rounds.length) game.append(button('다음 문제', () => play(i+1)));
    else $('finish').hidden = false;
  }
  play(Math.max(0, state.answers.length-1));
  const shareText = () => `AI 출처 탐정 카드 · ${week} · ${state.score}/${rounds.length}점 · ${state.streak}주 연속 완료\n${document.querySelector('link[rel=canonical]').href}#detective`;
  $('copy-share').onclick = () => copy(shareText());
  $('share').onclick = async () => {
    if (!navigator.share) return copy(shareText());
    try { await navigator.share({text: shareText()}); }
    catch (e) { if (e.name !== 'AbortError') copy(shareText()); }
  };
  $('png').onclick = () => {
    const canvas = node('canvas');
    canvas.width = canvas.height = 1080;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#FAF8F4';
    ctx.fillRect(0,0,1080,1080);
    function line(text, y, size, color = '#141619') {
      ctx.font = `bold ${size}px "Malgun Gothic", sans-serif`;
      ctx.fillStyle = color;
      ctx.fillText(text, 80, y, 920);
    }
    line(`Source X-Ray v7.0   /   ${week}`, 125, 40, '#1D4ED8');
    line('AI 출처 탐정 카드', 275, 90);
    line(`${state.score} / ${rounds.length}`, 580, 255, '#1D4ED8');
    line(`${state.streak}주 연속 완료`, 700, 58);
    line(rounds[0].question, 855, 40);
    line(`GenRank.com   ·   ${rounds[0].explanation}`, 950, 35);
    canvas.toBlob(blob => download(`xray-${week}.png`, blob));
  };
  $('btn-download-ics').onclick = () => {
    const stamp = date => date.toISOString().replace(/[-:]/g,'').replace(/\.\d+Z$/, 'Z');
    const monday = new Date();
    monday.setUTCHours(3, 15, 0, 0);
    monday.setUTCDate(monday.getUTCDate() + (8-monday.getUTCDay())%7);
    if (monday <= new Date()) monday.setUTCDate(monday.getUTCDate()+7);
    const event = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Source X-Ray//KO','BEGIN:VEVENT',
      'UID:weekly@aioadaa.github.io', 'DTSTAMP:'+stamp(new Date()), 'DTSTART:'+stamp(monday),
      'DURATION:PT5M','RRULE:FREQ=WEEKLY;BYDAY=MO','SUMMARY:GenRank 주간 AI 출처 추리',
      'URL:'+document.querySelector('link[rel=canonical]').href+'#detective',
      'BEGIN:VALARM','TRIGGER:PT0M','ACTION:DISPLAY','DESCRIPTION:AI 출처 추리','END:VALARM',
      'END:VEVENT','END:VCALENDAR',''].join('\r\n');
    download('xray.ics', new Blob([event], {type:'text/calendar;charset=utf-8'}));
  };

  const search = $('split-search');
  function filter() {
    let visible = 0;
    for (const row of $('split-tbody').rows) {
      row.hidden = !row.cells[0].textContent.toLowerCase().includes(search.value.trim().toLowerCase());
      if (!row.hidden) visible++;
    }
    $('split-count').value = `${visible}개 분야`;
    $('split-empty').hidden = visible > 0;
  }
  search.oninput = filter;
  $('split-reset-btn').onclick = () => { search.value = ''; filter(); search.focus(); };
  filter();
  async function refresh() {
    $('btn-refresh-now').disabled = true;
    $('snapshot-loading-banner').hidden = false;
    $('snapshot-error-banner').hidden = true;
    try {
      const response = await fetch('data/snapshot.json', {cache:'no-store', signal:AbortSignal.timeout(10000)});
      if (!response.ok) throw Error();
      const data = await response.json();
      if (!data.global_sources?.domains?.length || !data.latest_run?.week_start) throw Error();
      $('status-row').textContent = data.generated_at === generated_at ? `${week} · 주간 자료 확인 완료` : `${week} 내장 자료 · 새 자료가 있습니다. 페이지를 새로고침하세요.`;
    } catch {
      $('status-row').textContent = `${week} 내장 자료`;
      $('snapshot-error-banner').hidden = false;
    } finally {
      $('snapshot-loading-banner').hidden = true;
      $('btn-refresh-now').disabled = false;
    }
  }
  $('btn-refresh-now').onclick = $('btn-retry-fetch').onclick = refresh;
  refresh();
})();
