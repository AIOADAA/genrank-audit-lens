/* Ask-Two-AIs (둘에게 물어봐) v6.0 — AI Bias Receipt */
(function () {
  "use strict";

  const MODEL_URLS = {
    "openai/gpt-6-luna": "https://chatgpt.com/",
    "anthropic/claude-haiku-5.5": "https://claude.ai/",
    "google/gemini-3.5-flash-lite": "https://gemini.google.com/",
    "serpapi/google-ai-overview": "https://www.google.com/",
    "serpapi/naver-ai-overview": "https://search.naver.com/",
    "serpapi/naver-ai-mode": "https://search.naver.com/",
  };

  const MODEL_LABELS = {
    "openai/gpt-6-luna": "GPT-6 Luna",
    "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
    "google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "serpapi/google-ai-overview": "Google AI 개요",
    "serpapi/naver-ai-overview": "네이버 AI 브리핑",
    "serpapi/naver-ai-mode": "네이버 AI 탭",
  };

  const CLASH_MODEL_ORDER = [
    "openai/gpt-6-luna",
    "anthropic/claude-haiku-5.5",
    "google/gemini-3.5-flash-lite",
    "serpapi/google-ai-overview",
    "serpapi/naver-ai-overview",
    "serpapi/naver-ai-mode",
  ];

  const TYPE_KO = {
    portal: "포털·블로그",
    directory: "지도·디렉토리",
    social: "유튜브·SNS",
    media: "언론·미디어",
    public: "공공·정부",
    shopping: "쇼핑·이커머스",
    community: "커뮤니티",
    reference: "참고·백과",
    other: "기타 웹문서",
  };

  const CHECK_KEY_PREFIX = "ask_two_ais_chk_v4_";
  let DATA = window.__GENRANK_SNAPSHOT__ || null;
  let CURRENT_CAT = "places-travel";
  let CURRENT_AI = "openai/gpt-6-luna";
  let CURRENT_RX = null;
  let scenarioChosen = true;
  let trustChosen = true;
  let CURRENT_CLASH_A = "";
  let CURRENT_CLASH_B = "";

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }
  function catUrl(key) { return `https://www.genrank.com/ko-kr/c/${encodeURIComponent(key)}`; }
  function brandUrl(slug) { return `https://www.genrank.com/ko-kr/e/${encodeURIComponent(slug)}`; }
  function rowId(r) { return String((r && (r.slug || r.name)) || ""); }
  function getActiveCategory() {
    const cats = (DATA && DATA.categories) || [];
    return cats.find((c) => c.key === CURRENT_CAT) || cats[0] || null;
  }

  function toast(msg) {
    const el = $("action-toast");
    if (!el) return;
    el.textContent = msg;
    window.clearTimeout(toast._t);
    toast._t = window.setTimeout(() => { el.textContent = ""; }, 3000);
  }

  function findPair(m1, m2) {
    const pairs = (DATA && DATA.pair_stats && DATA.pair_stats.pairs) || [];
    return pairs.find((p) => (p.m1 === m1 && p.m2 === m2) || (p.m1 === m2 && p.m2 === m1)) || { r: 0, mad_pp: 0, n: 0 };
  }

  function computeRx(catKey, primaryMid) {
    const cats = (DATA && DATA.categories) || [];
    const cat = cats.find((c) => c.key === catKey) || cats[0];
    if (!cat) return null;
    const rows = cat.rows || [];
    const picks = (cat.surfaces || []).map((s) => {
      const mid = s.model_id;
      let best = null;
      let bestRate = -1;
      rows.forEach((r) => {
        const cell = (r.per_model || {})[mid];
        const rt = cell ? Number(cell.rate || 0) : -1;
        if (rt > bestRate) { bestRate = rt; best = r; }
      });
      if (!best) return null;
      const cell = (best.per_model || {})[mid] || {};
      return {
        model_id: mid,
        label: MODEL_LABELS[mid] || s.name,
        brand: best.name || "?",
        slug: best.slug || best.name || "",
        rate: Number(cell.rate || 0),
        mentions: Number(cell.mentions || 0),
        trials: Number(cell.trials || 0),
      };
    }).filter(Boolean);

    const primary = picks.find((p) => p.model_id === primaryMid) || picks[0];
    const agreeing = picks.filter((p) => p.brand === primary.brand);
    const dissenting = picks.filter((p) => p.brand !== primary.brand);
    const uniq = new Set(picks.map((p) => p.brand)).size;
    const spread = Number(cat.most_divisive_spread || 0);

    let tier = "low";
    let riskLabel = "상대적 합의 · 6개 AI 모두 같은 1위";
    if (uniq >= 2 && (dissenting.length >= 2 || spread >= 12)) {
      tier = "high";
      riskLabel = "단일 AI 맹신 위험 · 반드시 둘에게 물어보세요";
    } else if (uniq >= 2 || spread >= 8) {
      tier = "medium";
      riskLabel = "주의 · AI마다 추천 비중이 다릅니다";
    }

    const cands = picks.filter((p) => p.model_id !== primary.model_id);
    cands.sort((a, b) => {
      const da = a.brand !== primary.brand ? 0 : 1;
      const db = b.brand !== primary.brand ? 0 : 1;
      if (da !== db) return da - db;
      const pa = findPair(primary.model_id, a.model_id);
      const pb = findPair(primary.model_id, b.model_id);
      if (pa.r !== pb.r) return pa.r - pb.r;
      return pb.mad_pp - pa.mad_pp;
    });
    const partner = cands[0] || primary;
    const pair = findPair(primary.model_id, partner.model_id);

    const dnaModels = (DATA && DATA.model_dna && DATA.model_dna.models) || {};
    const pDna = dnaModels[primary.model_id] || {};
    const qDna = dnaModels[partner.model_id] || {};
    const topDoms = (((cat.citations || {}).domains) || []).slice(0, 3).map((d) => d.domain).filter(Boolean);
    const dissentNames = Array.from(new Set(dissenting.map((d) => d.brand))).join(", ");

    const prompt =
      `GenRank.com ${DATA.latest_run.week_start} 주간 '${cat.name_ko}' 실측에서 ${primary.label}의 언급률 1위는 '${primary.brand}'(${primary.rate}%)야. ` +
      (dissentNames ? `다른 AI에서 1위인 '${dissentNames}'와 장단점을 표로 비교해 줘. ` :
        `AI ${picks.length}곳 모두 1위가 같아. 어떤 조건에서는 다른 후보가 더 나을지 비교해 줘. `) +
      `'${primary.brand}'의 단점과 주의사항도 3가지 짚어 줘. ` +
      `근거는 ${topDoms.join(", ") || "공식 사이트와 리뷰"} 같은 실제 출처를 우선해 줘.`;

    return { cat, primary, partner, agreeing, dissenting, uniq, tier, riskLabel, pair, pDna, qDna, prompt, picks };
  }

  function renderReceipt(rx) {
    const { cat, primary, partner, dissenting, picks } = rx;
    document.querySelectorAll('[data-scenario]').forEach(b => {
      b.setAttribute('aria-pressed', scenarioChosen && b.dataset.scenario === cat.key);
    });
    document.querySelectorAll('[data-trust]').forEach(b => {
      b.disabled = !scenarioChosen;
      b.setAttribute('aria-pressed', trustChosen && b.dataset.trust === primary.model_id);
    });
    $('btn-receipt-png').disabled = $('btn-receipt-copy').disabled = !trustChosen;
    $('receipt-status').textContent = '';
    const portal = cat.citations?.types?.find(t => t.type === 'portal')?.by_model?.find(m => m.model_id === primary.model_id);
    const rivals = [...new Set(dissenting.map(p => p.brand))];
    const lines = [
      ['내가 믿은 AI', `${primary.label}\n${primary.brand} ${primary.rate}% (${primary.mentions}/${primary.trials})`],
      [`${picks.length}명 중 반대 의견`, `${dissenting.length} / ${picks.length}곳`],
      ['반대편 대표 추천', rivals.join(' · ') || '없음 (만장일치)'],
      ['최대 언급률 편차', `${cat.most_divisive_spread} pp`],
      ['내 AI 포털 의존도', portal?.answers && portal.responses != null ? `${(100 * portal.responses / portal.answers).toFixed(1)}%` : '자료 없음'],
      ['추천 정반대 짝꿍', partner.label],
    ];
    $('paper-meta').textContent = `${DATA.latest_run.week_start} 주간${scenarioChosen ? ' · ' + cat.name_ko : ''}`;
    $('paper-lines').innerHTML = lines.map(([label, value]) =>
      `<div><dt>${esc(label)}</dt><dd>${trustChosen ? esc(value) : '······'}</dd></div>`
    ).join('');
    $('paper-note').textContent = trustChosen
      ? `반대 의견 = 언급률 1위가 다른 AI${rivals.length ? '' : ' · 짝꿍도 같은 1위'}\n동률이면 원본 표에서 앞선 후보를 1위로 집계\n포털 의존도 = 이 분야 답변 중 포털을 인용한 비율`
      : '같은 분야에서 AI 6곳의 언급률 1위를 비교합니다.';
  }

  function downloadReceipt() {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 1080;
    const ctx = canvas.getContext('2d');
    if (!ctx) { $('receipt-status').textContent = '이 브라우저에서 이미지 저장을 지원하지 않습니다.'; return; }
    ctx.fillStyle = '#FAF8F4';
    ctx.fillRect(0, 0, 1080, 1080);
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(80, 50, 920, 980);
    ctx.fillStyle = '#FAF8F4';
    for (let x = 90; x < 1000; x += 20) {
      for (const y of [50, 1030]) {
        ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI * 2); ctx.fill();
      }
    }
    function print(text, y, size, align = 'center', color = '#18181b', width = 820) {
      ctx.font = `bold ${size}px Consolas, monospace`;
      ctx.fillStyle = color;
      ctx.textAlign = align;
      ctx.fillText(text, { left: 130, center: 540, right: 950 }[align], y, width);
    }
    function rule(y) {
      ctx.fillStyle = '#E4DFD5';
      for (let x = 130; x < 950; x += 20) ctx.fillRect(x, y, 12, 3);
    }
    print($('paper-title').textContent, 135, 40);
    print($('paper-meta').textContent, 188, 28);
    rule(222);
    // Read the visible lines so the downloaded receipt always matches the selection.
    $('paper-lines').querySelectorAll('div').forEach((row, i) => {
      const y = 300 + i * 90;
      print(row.firstElementChild.textContent, y, 29, 'left', '#5c574f', 290);
      const parts = row.lastElementChild.textContent.split('\n');
      parts.forEach((s, j) => print(s, y + (j - (parts.length - 1) / 2) * 41,
        i === 1 ? 44 : 31, 'right', i === 1 ? '#be123c' : '#18181b', 508));
    });
    rule(795);
    $('paper-note').textContent.split('\n').forEach((s, i) => print(s, 847 + i * 37, 23, 'center', '#5c574f'));
    print('출처: GenRank.com', 967, 30);
    const link = document.createElement('a');
    link.download = `bias-receipt-${CURRENT_RX.cat.key}-${DATA.latest_run.week_start}.png`;
    link.href = canvas.toDataURL('image/png');
    link.click();
  }

  function loadChecklist(catKey) {
    try {
      return JSON.parse(localStorage.getItem(CHECK_KEY_PREFIX + catKey) || "{}");
    } catch (_e) {
      return {};
    }
  }

  function saveChecklist(catKey, state) {
    try {
      localStorage.setItem(CHECK_KEY_PREFIX + catKey, JSON.stringify(state));
    } catch (_e) { /* storage disabled */ }
  }

  function renderChecklist(catKey) {
    const state = loadChecklist(catKey);
    document.querySelectorAll(".chk-step").forEach((box) => {
      const k = box.dataset.step;
      box.checked = Boolean(state[k]);
      const lbl = box.closest(".chk-item");
      if (lbl) lbl.classList.toggle("done", box.checked);
    });
  }

  function renderRx() {
    if (!DATA || !$("rx-category")) return;
    const rx = computeRx(CURRENT_CAT, CURRENT_AI);
    if (!rx) return;
    CURRENT_RX = rx;
    renderReceipt(rx);

    const week = ((DATA.latest_run || {}).week_start) || "2026-12-20";
    $("rx-category").value = rx.cat.key;
    document.querySelectorAll(".ai-pill").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.ai === rx.primary.model_id);
    });

    const vBox = $("rx-verdict");
    vBox.className = "verdict" + (rx.tier === "high" ? "" : ` ${rx.tier}`);
    $("rx-risk-tag").textContent = `${rx.riskLabel} · ${week} 측정`;
    const otherBrands = Array.from(new Set(rx.dissenting.map((d) => d.brand)));
    if (rx.uniq >= 2) {
      $("rx-headline").textContent = `${rx.primary.label}는 '${rx.primary.brand}', 다른 AI는 '${otherBrands.join(" · ")}'`;
      $("rx-sub").innerHTML =
        `6개 AI 중 <strong>${rx.agreeing.length}곳</strong>만 ${esc(rx.primary.brand)}를 1위로 꼽았습니다 (${rx.uniq}파전). ` +
        `<a href="${esc(catUrl(rx.cat.key))}" target="_blank" rel="noopener">GenRank 원본 카테고리 ↗</a> · ` +
        `<a href="categories/${esc(rx.cat.key)}/">업종 상세 표 →</a>`;
    } else {
      $("rx-headline").textContent = `6개 AI 모두 '${rx.primary.brand}'를 1위로 꼽았습니다`;
      $("rx-sub").innerHTML =
        `1위 추천은 일치하지만 개별 언급률 편차는 최대 <strong>${rx.cat.most_divisive_spread}pp</strong>입니다. ` +
        `<a href="${esc(catUrl(rx.cat.key))}" target="_blank" rel="noopener">GenRank 원본 카테고리 ↗</a> · ` +
        `<a href="categories/${esc(rx.cat.key)}/">업종 상세 표 →</a>`;
    }

    // Render inline 6-AI faction split bar
    const splitEl = $("rx-split-bar");
    if (splitEl) {
      const counts = new Map();
      rx.picks.forEach((p) => counts.set(p.brand, (counts.get(p.brand) || 0) + 1));
      const totalP = Math.max(1, rx.picks.length);
      const segCls = ["seg-primary", "seg-partner", "seg-alt1", "seg-alt2"];
      splitEl.innerHTML = Array.from(counts.entries()).map(([brand, cnt], i) => (
        `<span class="sb-seg ${segCls[i % segCls.length]}" style="flex:${cnt}" title="${esc(brand)} ${cnt}/${totalP}">${esc(brand)} ${cnt}</span>`
      )).join("");
    }

    const maxRate = Math.max(1, ...rx.picks.map((p) => Number(p.rate || 0)));
    $("rx-pick-grid").innerHTML = rx.picks.map((p) => {
      const cls = "pick-chip" + (p.model_id === rx.primary.model_id ? " is-primary" : "") + (p.model_id === rx.partner.model_id ? " is-partner" : "");
      const role = p.model_id === rx.primary.model_id
        ? ` <em class="pc-role role-me">1차</em>`
        : (p.model_id === rx.partner.model_id ? ` <em class="pc-role role-pair">2차</em>` : "");
      const barW = Math.min(100, Math.round((Number(p.rate || 0) / maxRate) * 1000) / 10);
      return `<div class="${cls}">` +
        `<span class="pc-model">${esc(p.label)}${role}</span>` +
        `<span class="pc-brand"><a href="${esc(brandUrl(p.slug))}" target="_blank" rel="noopener">${esc(p.brand)} ↗</a></span>` +
        `<span class="pc-bar"><i style="width:${barW}%"></i></span>` +
        `<span class="pc-meta">${p.rate}% · ${p.mentions}/${p.trials}회</span>` +
        `</div>`;
    }).join("");

    const pPort = ((rx.pDna.pct || {}).portal || 0).toFixed(1);
    const qPort = ((rx.qDna.pct || {}).portal || 0).toFixed(1);
    const pTop = TYPE_KO[rx.pDna.top_type] || rx.pDna.top_type || "-";
    const qTop = TYPE_KO[rx.qDna.top_type] || rx.qDna.top_type || "-";
    $("rx-partner-title").textContent = `짝꿍 교차검증 AI: ${rx.partner.label}`;
    $("rx-partner-stat").textContent = `상관계수 r=${Number(rx.pair.r || 0).toFixed(3)} · 평균 편차 ${rx.pair.mad_pp || 0}pp · n=${rx.pair.n || 0}`;
    $("rx-partner-why").textContent =
      `${rx.primary.label}(포털 의존 ${pPort}%, 최다 출처 ${pTop}, 표본 ${Number(rx.pDna.total_responses || 0).toLocaleString("ko-KR")}건)과 ` +
      `${rx.partner.label}(포털 의존 ${qPort}%, 최다 출처 ${qTop}, 표본 ${Number(rx.qDna.total_responses || 0).toLocaleString("ko-KR")}건)의 시각 차이를 이용합니다.`;
    $("rx-prompt-text").textContent = rx.prompt;
    $("btn-open-partner").textContent = `${rx.partner.label} 교차질문 ↗`;
    renderChecklist(rx.cat.key);
  }

  function computeClashDefaults(cat) {
    const rows = (cat && cat.rows) || [];
    const bySpread = rows.slice().sort((a, b) => Number(((b.stats || {}).spread) || 0) - Number(((a.stats || {}).spread) || 0));
    const first = bySpread[0] || rows[0] || null;
    const second = bySpread[1] || rows[1] || first;
    return { first, second };
  }

  function pickComparisonPrompt(cat, brandA, brandB, cards) {
    const week = ((DATA && DATA.latest_run) || {}).week_start || "-";
    const topDomains = (((cat.citations || {}).domains) || []).slice(0, 5).map((d) => d.domain).filter(Boolean);
    const modelLines = cards.map((c) => `${c.label}: ${brandA.name} ${c.rateA}% (${c.mentionsA}/${c.trialsA}) vs ${brandB.name} ${c.rateB}% (${c.mentionsB}/${c.trialsB})`).join("; ");
    return [
      `GenRank ${cat.name_ko} 카테고리(${week}) 실측 기준으로 '${brandA.name}'와 '${brandB.name}'를 비교해줘.`,
      `6개 AI 원자료: ${modelLines}.`,
      `각 브랜드의 강점/리스크를 표로 정리하고, 어떤 사용자 조건에서 선택이 달라지는지 제안해줘.`,
      `근거 출처는 이 카테고리 상위 인용 도메인(${topDomains.join(", ") || "도메인 데이터 없음"})을 우선 사용해줘.`,
    ].join(" ");
  }

  function renderBrandClash(opts) {
    if (!$("clash-a") || !$("clash-b") || !$("clash-grid")) return;
    const resetPair = Boolean(opts && opts.resetPair);
    const cat = getActiveCategory();
    if (!cat) return;
    const rows = (cat.rows || []);
    if (!rows.length) return;

    const aSel = $("clash-a");
    const bSel = $("clash-b");
    const dft = computeClashDefaults(cat);
    const dftA = rowId(dft.first);
    const dftB = rowId(dft.second);

    const oldA = CURRENT_CLASH_A || aSel.value;
    const oldB = CURRENT_CLASH_B || bSel.value;
    const keepA = rows.some((r) => rowId(r) === oldA);
    const keepB = rows.some((r) => rowId(r) === oldB);
    CURRENT_CLASH_A = (!resetPair && keepA) ? oldA : dftA;
    CURRENT_CLASH_B = (!resetPair && keepB) ? oldB : dftB;
    if (CURRENT_CLASH_A === CURRENT_CLASH_B) {
      const alt = rows.find((r) => rowId(r) !== CURRENT_CLASH_A);
      if (alt) CURRENT_CLASH_B = rowId(alt);
    }

    const options = rows.map((r) => `<option value="${esc(rowId(r))}">${esc(r.name || "-")}</option>`).join("");
    aSel.innerHTML = options;
    bSel.innerHTML = options;
    aSel.value = CURRENT_CLASH_A;
    bSel.value = CURRENT_CLASH_B;

    const rowA = rows.find((r) => rowId(r) === CURRENT_CLASH_A) || rows[0];
    const rowB = rows.find((r) => rowId(r) === CURRENT_CLASH_B) || rows[1] || rows[0];
    if (!rowA || !rowB) return;

    const surfaces = (cat.surfaces || []);
    const surfaceMap = new Map(surfaces.map((s) => [s.model_id, s]));
    const cards = [];
    let aWin = 0;
    let bWin = 0;
    let draw = 0;

    CLASH_MODEL_ORDER.forEach((mid) => {
      if (!surfaceMap.has(mid)) return;
      const cA = ((rowA.per_model || {})[mid]) || {};
      const cB = ((rowB.per_model || {})[mid]) || {};
      const rateA = Number(cA.rate || 0);
      const rateB = Number(cB.rate || 0);
      let winner = "draw";
      if (rateA > rateB) { winner = "a"; aWin += 1; }
      else if (rateB > rateA) { winner = "b"; bWin += 1; }
      else { draw += 1; }
      cards.push({
        mid,
        label: MODEL_LABELS[mid] || (surfaceMap.get(mid) || {}).name || mid,
        rateA,
        rateB,
        mentionsA: Number(cA.mentions || 0),
        mentionsB: Number(cB.mentions || 0),
        trialsA: Number(cA.trials || 0),
        trialsB: Number(cB.trials || 0),
        winner,
      });
    });

    const total = Math.max(1, cards.length);
    const split = $("clash-split");
    if (split) {
      const segs = [];
      if (aWin > 0) segs.push(`<span class="clash-seg seg-a" style="flex:${aWin}">${aWin === 1 ? `A ${aWin}` : `A 우세 ${aWin}곳`}</span>`);
      if (draw > 0) segs.push(`<span class="clash-seg seg-draw" style="flex:${draw}">${draw === 1 ? `동 ${draw}` : `동률 ${draw}곳`}</span>`);
      if (bWin > 0) segs.push(`<span class="clash-seg seg-b" style="flex:${bWin}">${bWin === 1 ? `B ${bWin}` : `B 우세 ${bWin}곳`}</span>`);
      split.innerHTML = segs.join("");
      split.setAttribute("aria-label", `후보 A 우세 ${aWin}곳 / 후보 B 우세 ${bWin}곳 / 동률 ${draw}곳 (총 ${total}개 AI)`);
    }

    const gapBy = (mid) => {
      const cA = ((rowA.per_model || {})[mid]) || {};
      const cB = ((rowB.per_model || {})[mid]) || {};
      return Number(cA.rate || 0) - Number(cB.rate || 0);
    };
    const avg = (arr) => (arr.length ? (arr.reduce((s, v) => s + v, 0) / arr.length) : 0);
    const naverGaps = ["serpapi/naver-ai-overview", "serpapi/naver-ai-mode"].filter((mid) => surfaceMap.has(mid)).map(gapBy);
    const globalGaps = ["openai/gpt-6-luna", "anthropic/claude-haiku-5.5", "google/gemini-3.5-flash-lite"].filter((mid) => surfaceMap.has(mid)).map(gapBy);
    const naverAvg = avg(naverGaps);
    const globalAvg = avg(globalGaps);
    const shift = naverAvg - globalAvg;
    const side = (gap) => (gap > 0 ? `${rowA.name} +${Math.abs(gap).toFixed(1)}pp` : (gap < 0 ? `${rowB.name} +${Math.abs(gap).toFixed(1)}pp` : "동률 0.0pp"));
    const shiftText = shift > 0
      ? `네이버가 글로벌 대비 ${rowA.name} 쪽으로 +${Math.abs(shift).toFixed(1)}pp`
      : (shift < 0 ? `글로벌이 네이버 대비 ${rowB.name} 쪽으로 +${Math.abs(shift).toFixed(1)}pp` : "두 생태계 편향 차이 0.0pp");
    const eco = $("clash-ecosystem");
    if (eco) {
      eco.textContent = `네이버 생태계 평균 갭: ${side(naverAvg)} · 글로벌 생태계 평균 갭: ${side(globalAvg)} · Bias Shift: ${shiftText}`;
    }

    const grid = $("clash-grid");
    if (grid) {
      grid.innerHTML = cards.map((c) => {
        const badge = c.winner === "a" ? "A 우세" : (c.winner === "b" ? "B 우세" : "동률");
        const badgeCls = c.winner === "a" ? "win-a" : (c.winner === "b" ? "win-b" : "win-draw");
        return `<article class="clash-card">` +
          `<div class="clash-head"><strong>${esc(c.label)}</strong><span class="clash-badge ${badgeCls}">${badge}</span></div>` +
          `<div class="clash-row"><span class="clash-name">A · ${esc(rowA.name)}</span><span class="clash-metric">${c.rateA}% · ${c.mentionsA}/${c.trialsA}</span></div>` +
          `<div class="clash-row"><span class="clash-name">B · ${esc(rowB.name)}</span><span class="clash-metric">${c.rateB}% · ${c.mentionsB}/${c.trialsB}</span></div>` +
          `</article>`;
      }).join("");
    }

    const sub = $("clash-sub");
    if (sub) {
      sub.innerHTML = `현재 분야(<strong>${esc(cat.name_ko || "-")}</strong>) 실측 기준 · 후보 A <strong>${esc(rowA.name)}</strong> vs 후보 B <strong>${esc(rowB.name)}</strong>.`;
    }

    const prompt = pickComparisonPrompt(cat, rowA, rowB, cards);
    const promptEl = $("clash-prompt");
    if (promptEl) promptEl.textContent = prompt;
  }

  function downloadIcs(rx) {
    // Next Monday 12:30 KST (03:30 UTC) after GenRank weekly refresh
    const now = new Date();
    const day = now.getDay(); // 0=Sun..6=Sat
    const daysAhead = ((8 - day) % 7) || 7;
    const target = new Date(now.getTime() + daysAhead * 86400000);
    const y = target.getUTCFullYear();
    const m = String(target.getUTCMonth() + 1).padStart(2, "0");
    const d = String(target.getUTCDate()).padStart(2, "0");
    const dtStart = `${y}${m}${d}T033000Z`;
    const dtEnd = `${y}${m}${d}T034500Z`;
    const stamp = now.toISOString().replace(/[-:]/g, "").split(".")[0] + "Z";
    const shareUrl = `${window.location.origin}${window.location.pathname}?cat=${encodeURIComponent(rx.cat.key)}&ai=${encodeURIComponent(rx.primary.model_id)}`;
    const ics = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//Ask-Two-AIs//GenRank v6.0//KO",
      "BEGIN:VEVENT",
      `UID:ask-two-ais-${rx.cat.key}-${y}${m}${d}@aioadaa.github.io`,
      `DTSTAMP:${stamp}`,
      `DTSTART:${dtStart}`,
      `DTEND:${dtEnd}`,
      `SUMMARY:[둘에게 물어봐] ${rx.cat.name_ko} AI 추천 순위 재확인`,
      `DESCRIPTION:지난 확인: ${rx.primary.label}=${rx.primary.brand} / 교차확인: ${rx.partner.label}=${rx.partner.brand}\\n재확인 링크: ${shareUrl}\\n출처: ${catUrl(rx.cat.key)}`,
      `URL:${shareUrl}`,
      "END:VEVENT",
      "END:VCALENDAR",
    ].join("\r\n");
    const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `ask-two-ais-${rx.cat.key}-recheck.ics`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    toast("다음 주 재검증 캘린더(.ics) 저장 완료");
  }

  function applyQueryParams() {
    const sp = new URLSearchParams(window.location.search);
    if (sp.get("cat") && DATA && (DATA.categories || []).some((c) => c.key === sp.get("cat"))) {
      CURRENT_CAT = sp.get("cat");
      scenarioChosen = true;
    }
    if (sp.get("ai") && MODEL_URLS[sp.get("ai")]) {
      CURRENT_AI = sp.get("ai");
      trustChosen = scenarioChosen;
    }
  }

  function bindEvents() {
    document.querySelectorAll('[data-scenario]').forEach(b => b.addEventListener('click', () => {
      CURRENT_CAT = b.dataset.scenario;
      scenarioChosen = true;
      trustChosen = false;
      renderRx();
      renderBrandClash({ resetPair: true });
    }));
    document.querySelectorAll('[data-trust]').forEach(b => b.addEventListener('click', () => {
      CURRENT_AI = b.dataset.trust;
      trustChosen = true;
      renderRx();
      document.querySelector('.receipt-output').scrollIntoView({ block: 'nearest' });
    }));
    $('btn-receipt-png').addEventListener('click', downloadReceipt);
    $('btn-receipt-copy').addEventListener('click', async () => {
      const rx = CURRENT_RX;
      try {
        await navigator.clipboard.writeText(rx.prompt);
        $('receipt-status').textContent = `${rx.partner.label}에 붙여넣을 질문을 복사했습니다.`;
      } catch {
        const range = document.createRange();
        range.selectNodeContents($('rx-prompt-text'));
        window.getSelection().removeAllRanges();
        window.getSelection().addRange(range);
        $('rx-prompt-text').scrollIntoView({ block: 'center' });
        toast('선택된 질문을 직접 복사하세요.');
      }
    });
    if ($("rx-category")) {
      $("rx-category").addEventListener("change", (e) => {
        CURRENT_CAT = e.target.value;
        scenarioChosen = trustChosen = true;
        renderRx();
        renderBrandClash({ resetPair: true });
      });
    }
    document.querySelectorAll(".ai-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        CURRENT_AI = btn.dataset.ai;
        scenarioChosen = trustChosen = true;
        renderRx();
      });
    });

    if ($("clash-a")) {
      $("clash-a").addEventListener("change", (e) => {
        CURRENT_CLASH_A = e.target.value;
        renderBrandClash({ resetPair: false });
      });
    }
    if ($("clash-b")) {
      $("clash-b").addEventListener("change", (e) => {
        CURRENT_CLASH_B = e.target.value;
        renderBrandClash({ resetPair: false });
      });
    }
    if ($("btn-copy-clash-prompt")) {
      $("btn-copy-clash-prompt").addEventListener("click", () => {
        const txt = ($("clash-prompt") && $("clash-prompt").textContent) || "";
        if (!txt.trim()) return;
        const done = () => {
          if ($("clash-toast")) {
            $("clash-toast").textContent = "A vs B 프롬프트 복사됨";
            window.clearTimeout(bindEvents._clashT);
            bindEvents._clashT = window.setTimeout(() => { if ($("clash-toast")) $("clash-toast").textContent = ""; }, 2500);
          }
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(done).catch(() => toast("직접 선택해 복사하세요"));
        }
      });
    }

    if ($("btn-open-partner")) {
      $("btn-open-partner").addEventListener("click", () => {
        if (!CURRENT_RX) return;
        const text = CURRENT_RX.prompt;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).catch(() => {});
        }
        window.open(MODEL_URLS[CURRENT_RX.partner.model_id] || "https://www.google.com/", "_blank", "noopener");
        toast("교차질문 복사 완료 · 정반대 AI 창 열림");
      });
    }
    if ($("btn-copy-prompt")) {
      $("btn-copy-prompt").addEventListener("click", () => {
        if (!CURRENT_RX) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(CURRENT_RX.prompt).then(() => toast("교차질문 프롬프트 복사됨")).catch(() => toast("직접 선택해 복사하세요"));
        }
      });
    }
    if ($("btn-download-ics")) {
      $("btn-download-ics").addEventListener("click", () => {
        if (CURRENT_RX) downloadIcs(CURRENT_RX);
      });
    }
    if ($("btn-share-decision")) {
      $("btn-share-decision").addEventListener("click", async () => {
        if (!CURRENT_RX) return;
        const u = new URL(window.location.href);
        u.searchParams.set("cat", CURRENT_RX.cat.key);
        u.searchParams.set("ai", CURRENT_RX.primary.model_id);
        const shareData = {
          title: `둘에게 물어봐: ${CURRENT_RX.cat.name_ko}`,
          text: `${CURRENT_RX.primary.label}는 '${CURRENT_RX.primary.brand}', ${CURRENT_RX.partner.label}는 '${CURRENT_RX.partner.brand}' 추천! (출처: GenRank.com)`,
          url: u.toString(),
        };
        if (navigator.share) {
          try { await navigator.share(shareData); toast("공유 완료"); return; } catch (_e) { /* cancelled */ }
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(u.toString()).then(() => toast("공유 링크 복사됨")).catch(() => toast("주소창 링크를 복사하세요"));
        }
      });
    }

    document.querySelectorAll(".chk-step").forEach((box) => {
      box.addEventListener("change", () => {
        if (!CURRENT_RX) return;
        const st = loadChecklist(CURRENT_RX.cat.key);
        st[box.dataset.step] = box.checked;
        saveChecklist(CURRENT_RX.cat.key, st);
        const lbl = box.closest(".chk-item");
        if (lbl) lbl.classList.toggle("done", box.checked);
      });
    });

    // Empty-search state on 10-category split table
    const inp = $("split-search");
    const empty = $("split-empty");
    const reset = $("split-reset-btn");
    if (inp) {
      const filter = () => {
        const q = inp.value.trim().toLowerCase();
        const rows = Array.from(document.querySelectorAll("#split-tbody tr"));
        let shown = 0;
        rows.forEach((tr) => {
          const hit = !q || (tr.dataset.search || "").toLowerCase().includes(q);
          tr.hidden = !hit;
          if (hit) shown += 1;
        });
        if (empty) empty.hidden = shown > 0;
        if ($("split-count")) $("split-count").textContent = `${shown} / ${rows.length}개 분야`;
      };
      inp.addEventListener("input", filter);
      if (reset) reset.addEventListener("click", () => { inp.value = ""; filter(); inp.focus(); });
    }

    if ($("btn-retry-fetch")) $("btn-retry-fetch").addEventListener("click", () => refreshSnapshot(true));
    if ($("btn-refresh-now")) $("btn-refresh-now").addEventListener("click", () => refreshSnapshot(true));
    if ($("btn-export-card")) $("btn-export-card").addEventListener("click", () => { if (CURRENT_RX) exportShareCard(CURRENT_RX); });
    if ($("btn-run-diff")) $("btn-run-diff").addEventListener("click", runAnswerDiff);
    if ($("btn-sample-diff")) {
      $("btn-sample-diff").addEventListener("click", () => {
        if ($("diff-a")) $("diff-a").value = "일본 도쿄 3박 4일 항공권 평균 38만원, kr.trip.com 및 blog.naver.com 후기 기준 추천합니다.";
        if ($("diff-b")) $("diff-b").value = "베트남 다낭 3박 4일 항공권 평균 29만원, youtube.com 및 blog.naver.com 후기 기준 추천합니다.";
        runAnswerDiff();
      });
    }
    if ($("btn-clear-diff")) {
      $("btn-clear-diff").addEventListener("click", () => {
        if ($("diff-a")) $("diff-a").value = "";
        if ($("diff-b")) $("diff-b").value = "";
        if ($("diff-output")) $("diff-output").hidden = true;
      });
    }
  }

  function tokenizeWords(txt) {
    return new Set((String(txt || "").toLowerCase().match(/[가-힣a-z0-9]{2,}/g) || []).filter((w) => !["추천", "기준", "평균", "참고", "있음", "합니다", "입니다"].includes(w)));
  }

  function extractNumbers(txt) {
    return new Set((String(txt || "").match(/\d[\d,.]*(?:\s*(?:만원|원|%|박|일|시간|명|건|달러|\$|pp))?/g) || []).map((s) => s.trim()));
  }

  function extractDomains(txt) {
    return new Set((String(txt || "").toLowerCase().match(/\b(?:[a-z0-9-]+\.)+(?:com|kr|net|org|io|ai|co\.kr)\b/g) || []));
  }

  function runAnswerDiff() {
    const out = $("diff-output");
    if (!out) return;
    const a = ($("diff-a") && $("diff-a").value) || "";
    const b = ($("diff-b") && $("diff-b").value) || "";
    if (!a.trim() || !b.trim()) {
      out.hidden = false;
      out.innerHTML = "<p>두 답변을 모두 붙여넣으면 공통점과 불일치 항목을 표시합니다.</p>";
      return;
    }
    const wa = tokenizeWords(a); const wb = tokenizeWords(b);
    const sharedW = [...wa].filter((w) => wb.has(w)).slice(0, 12);
    const na = extractNumbers(a); const nb = extractNumbers(b);
    const onlyNa = [...na].filter((x) => !nb.has(x));
    const onlyNb = [...nb].filter((x) => !na.has(x));
    const da = extractDomains(a); const db = extractDomains(b);
    const sharedD = [...da].filter((d) => db.has(d));
    const onlyD = [...da].filter((d) => !db.has(d)).concat([...db].filter((d) => !da.has(d)));
    out.hidden = false;
    out.innerHTML = [
      `<div class="diff-row"><strong>공통 키워드 (${sharedW.length}):</strong> ${sharedW.length ? esc(sharedW.join(" · ")) : "없음"}</div>`,
      `<div class="diff-row"><strong>A에만 있는 숫자·금액 (${onlyNa.length}):</strong> ${onlyNa.length ? `<span class="diff-chip">${esc(onlyNa.join(" · "))}</span>` : "없음"}</div>`,
      `<div class="diff-row"><strong>B에만 있는 숫자·금액 (${onlyNb.length}):</strong> ${onlyNb.length ? `<span class="diff-chip warn">${esc(onlyNb.join(" · "))}</span>` : "없음"}</div>`,
      `<div class="diff-row"><strong>공통 인용 도메인 (${sharedD.length}):</strong> ${sharedD.length ? esc(sharedD.join(", ")) : "없음"} · <strong>단독 도메인 (${onlyD.length}):</strong> ${onlyD.length ? esc(onlyD.join(", ")) : "없음"}</div>`,
      `<p class="diff-note">※ 단순 문자열 추출 결과이며 사실 정확도나 정답 여부를 판정하지 않습니다. 숫자·조건이 갈린 항목은 반드시 공식 사이트에서 직접 확인하세요.</p>`,
    ].join("");
  }

  function exportShareCard(rx) {
    const c = document.createElement("canvas");
    c.width = 1080; c.height = 1080;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = "#faf8f4"; ctx.fillRect(0, 0, 1080, 1080);
    ctx.fillStyle = "#121212"; ctx.fillRect(0, 0, 1080, 18);
    ctx.fillStyle = "#be123c"; ctx.fillRect(0, 1064, 1080, 16);
    ctx.fillStyle = "#be123c"; ctx.font = "bold 28px sans-serif";
    ctx.fillText("둘에게 물어봐 · ASK-TWO-AIS", 72, 108);
    ctx.fillStyle = "#56524b"; ctx.font = "22px sans-serif";
    ctx.fillText(`출처: GenRank.com · ${rx.cat.name_ko} · ${DATA.latest_run.week_start}`, 72, 152);
    ctx.fillStyle = "#121212"; ctx.font = "bold 56px sans-serif";
    ctx.fillText("결제 1분 전,", 72, 270);
    ctx.fillStyle = "#be123c";
    ctx.fillText("AI 하나만 믿을 건가요?", 72, 344);
    ctx.fillStyle = "#121212"; ctx.fillRect(72, 420, 456, 290);
    ctx.fillStyle = "#ffffff"; ctx.font = "bold 24px sans-serif";
    ctx.fillText(`내 1차 AI · ${rx.primary.label}`, 102, 480);
    ctx.font = "bold 54px sans-serif"; ctx.fillText(rx.primary.brand.slice(0, 12), 102, 570);
    ctx.font = "24px sans-serif"; ctx.fillText(`언급률 ${rx.primary.rate.toFixed(1)}%`, 102, 646);
    ctx.fillStyle = "#1d4ed8"; ctx.fillRect(552, 420, 456, 290);
    ctx.fillStyle = "#ffffff"; ctx.font = "bold 24px sans-serif";
    ctx.fillText(`짝꿍 AI · ${rx.partner.label}`, 582, 480);
    ctx.font = "bold 54px sans-serif"; ctx.fillText(rx.partner.brand.slice(0, 12), 582, 570);
    ctx.font = "24px sans-serif"; ctx.fillText(`언급률 ${rx.partner.rate.toFixed(1)}%`, 582, 646);
    ctx.fillStyle = "#121212"; ctx.font = "bold 26px sans-serif";
    ctx.fillText(`상관계수 r=${rx.pair.r.toFixed(3)} · 평균 편차 ${rx.pair.mad_pp}pp`, 72, 792);
    ctx.fillStyle = "#56524b"; ctx.font = "22px sans-serif";
    ctx.fillText("6/10 분야에서 AI 1위 추천이 갈립니다 · 포털 격차 33.2배", 72, 842);
    ctx.fillStyle = "#121212"; ctx.font = "bold 24px sans-serif";
    ctx.fillText("aioadaa.github.io/genrank-audit-lens", 72, 990);
    const link = document.createElement("a");
    link.download = `ask-two-ais-${rx.cat.key}.png`;
    link.href = c.toDataURL("image/png");
    link.click();
    toast("비교 카드 PNG 저장 완료");
  }

  async function refreshSnapshot(forceShowLoading) {
    const errB = $("snapshot-error-banner");
    const loadB = $("snapshot-loading-banner");
    if (errB) errB.hidden = true;
    const timer = forceShowLoading
      ? (loadB && (loadB.hidden = false), null)
      : window.setTimeout(() => { if (loadB) loadB.hidden = false; }, 250);
    try {
      const resp = await fetch("data/snapshot.json", { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const json = await resp.json();
      if (json && Array.isArray(json.categories) && json.categories.length) {
        // Pair rankings and global DNA are computed at build time for this snapshot.
        if (json.generated_at !== DATA.generated_at && (!json.model_dna || !json.pair_stats)) {
          throw new Error('Snapshot and generated analytics are out of sync');
        }
        if (!json.model_dna && DATA && DATA.model_dna) json.model_dna = DATA.model_dna;
        if (!json.pair_stats && DATA && DATA.pair_stats) json.pair_stats = DATA.pair_stats;
        DATA = json;
        renderRx();
        renderBrandClash({ resetPair: true });
        if (forceShowLoading) toast("최신 주간 인덱스 확인 완료");
      }
    } catch (_e) {
      if (errB) errB.hidden = false;
    } finally {
      if (timer) window.clearTimeout(timer);
      if (loadB) loadB.hidden = true;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    applyQueryParams();
    bindEvents();
    renderRx();
    renderBrandClash({ resetPair: true });
    refreshSnapshot(false);
  });
})();
