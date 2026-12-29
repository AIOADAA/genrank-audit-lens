(() => {
  const [week, labels, sites] = __INDEX__;
  const id = 'gxray-hud-root';
  document.querySelectorAll('[data-gxray-owned="1"]').forEach(el => el.remove());
  const hostEl = document.createElement('div');
  hostEl.id = document.getElementById(id) ? id + '-panel' : id;
  hostEl.dataset.gxrayOwned = '1';
  hostEl.lang = 'ko';
  hostEl.style.cssText = 'all:initial!important;position:fixed!important;right:16px!important;top:16px!important;z-index:2147483647!important;display:block!important;max-width:calc(100vw - 32px)!important';
  document.body.append(hostEl);
  const shadow = hostEl.attachShadow({mode: 'open'});
  const css = document.createElement('style');
  css.textContent = ':host{all:initial}section{background:#fff;color:#141619;padding:16px;width:min(330px,calc(100vw - 32px));max-height:80vh;overflow:auto;overflow-wrap:anywhere;border:2px solid #1D4ED8;border-radius:12px;box-shadow:0 10px 36px rgba(20,22,25,.28);font:14px/1.65 system-ui,sans-serif;font-variant-numeric:tabular-nums;box-sizing:border-box}button{float:right;cursor:pointer;font-size:20px;width:44px;height:44px;border:1px solid #E3DDD2;background:#FAF8F4;border-radius:8px;color:#141619}strong{display:block;color:#1D4ED8;margin-bottom:4px}.muted{color:#525866;font-size:12px;margin-bottom:8px}.zero{color:#BE123C}.row{display:flex;justify-content:space-between;gap:8px;border-top:1px solid #f0ece4;padding:3px 0}a{display:inline-block;margin-top:10px;color:#1D4ED8;font-weight:700;text-decoration:none}';
  shadow.append(css);
  const panel = document.createElement('section');
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-label', 'AI 출처 투시기');
  shadow.append(panel);
  function add(tag, text, cls) {
    const item = document.createElement(tag);
    item.textContent = text;
    if (cls) item.className = cls;
    panel.append(item);
    return item;
  }
  const close = add('button', '×');
  close.setAttribute('aria-label', '닫기');
  close.onclick = () => hostEl.remove();
  add('strong', 'AI 출처 투시기 · ' + week);
  const cleanHost = location.hostname.toLowerCase().replace(/^www\./, '').replace(/\.+$/, '');
  let key = cleanHost;
  while (key && !Object.hasOwn(sites, key)) key = key.split('.').slice(1).join('.');
  add('div', key && key !== cleanHost ? cleanHost + ' (' + key + ' 기준)' : cleanHost, 'muted');
  if (!key) add('div', '이번 주 상위 출처 집계에 없는 도메인입니다.');
  else if (typeof sites[key] === 'number') add('div', '분야 합산 ' + sites[key] + '건 · AI별 수치 미제공');
  else {
    const rows = sites[key];
    const active = rows.filter(row => row[0] > 0);
    add('strong', '6곳 중 ' + active.length + '곳 인용 · 미관측 ' + (6 - active.length) + '곳');
    if (key === 'genrank.com') add('div', '자기 인용 루프 관측 (인과 영향 미단정)', 'muted');
    if (active.length === 1) add('div', '이번 주 ' + labels[rows.indexOf(active[0])] + '에서만 관측', 'muted');
    rows.forEach(([n, total], i) => {
      const pct = total ? (n > 0 && (100 * n / total) < 0.05 ? '<0.1%' : (100 * n / total).toFixed(1) + '%') : '0.0%';
      const row = add('div', '', 'row' + (n === 0 ? ' zero' : ''));
      const kEl = document.createElement('span');
      kEl.textContent = labels[i];
      const vEl = document.createElement('span');
      vEl.textContent = n + '/' + total + ' · ' + pct;
      row.append(kEl, vEl);
    });
  }
  const src = add('a', 'GenRank.com 홈 ↗');
  src.href = 'https://www.genrank.com/ko-kr/';
  src.target = '_blank';
  src.rel = 'noopener';
})();
