/* GenRank AI Spend Mixer v3.0 — Zero-key client-side simulator & workflow engine */
(function () {
  "use strict";

  const BUCKETS = [
    { key: "portal", label: "네이버 블로그·포털 콘텐츠", desc: "검색 유입·브랜드 블로그·질문형 정보글", types: ["portal"] },
    { key: "directory", label: "플레이스·지도·리뷰 디렉토리", desc: "네이버 플레이스·지도·전문 리뷰 플랫폼 등록·관리", types: ["directory"] },
    { key: "social", label: "유튜브·SNS·카카오", desc: "유튜브 리뷰·숏폼·인스타·카카오채널 콘텐츠", types: ["social", "video"] },
    { key: "media", label: "언론·PR·브리핑 기사", desc: "보도자료·전문 매체 인터뷰·신뢰 기사 확보", types: ["media", "editorial"] },
    { key: "public_official", label: "공식 사이트·구조화 문서", desc: "자사 공식 페이지·JSON-LD·AI 크롤러 개방·참고문서", types: ["public", "government", "reference", "academic", "other"] },
    { key: "community_commerce", label: "커뮤니티·카페·쇼핑몰", desc: "네이버 카페·레딧·쇼핑몰 상세페이지·후기 관리", types: ["community", "shopping"] },
  ];
  const TYPE_TO_BUCKET = {};
  BUCKETS.forEach((b) => b.types.forEach((t) => { TYPE_TO_BUCKET[t] = b.key; }));

  const HABITS = {
    blog_heavy: { label: "블로그 몰빵 (80%)", map: { portal: 80, directory: 5, social: 5, media: 4, public_official: 3, community_commerce: 3 } },
    social_heavy: { label: "유튜브·SNS 몰빵 (70%)", map: { portal: 8, directory: 6, social: 70, media: 6, public_official: 5, community_commerce: 5 } },
    pr_heavy: { label: "언론·PR 몰빵 (70%)", map: { portal: 8, directory: 6, social: 6, media: 70, public_official: 5, community_commerce: 5 } },
    even: { label: "6채널 균등 배분", map: { portal: 16.7, directory: 16.7, social: 16.7, media: 16.7, public_official: 16.6, community_commerce: 16.6 } },
  };

  const STORAGE_KEY = "genrank_spend_mixer_saved_v3";
  let DATA = window.__GENRANK_SNAPSHOT__ || null;
  let LAST_CALC = null;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }
  function fmtKrw(n) { return Math.round(n).toLocaleString("ko-KR") + "원"; }
  function fmtMan(n) { return Math.round(n / 10000).toLocaleString("ko-KR") + "만 원"; }

  function showToast(msg) {
    const el = $("action-toast");
    if (!el) return;
    el.textContent = msg;
    window.clearTimeout(showToast._t);
    showToast._t = window.setTimeout(() => { el.textContent = ""; }, 2800);
  }

  function roundExact(rawMap, totalKrw) {
    const keys = BUCKETS.map((b) => b.key);
    const sum = keys.reduce((acc, k) => acc + Math.max(0, rawMap[k] || 0), 0) || 1;
    const exactP = {};
    const floorP = {};
    keys.forEach((k) => {
      exactP[k] = (Math.max(0, rawMap[k] || 0) / sum) * 100;
      floorP[k] = Math.floor(exactP[k] * 10);
    });
    let remP = 1000 - keys.reduce((acc, k) => acc + floorP[k], 0);
    keys.slice().sort((a, b) => (exactP[b] * 10 - floorP[b]) - (exactP[a] * 10 - floorP[a]))
      .slice(0, Math.max(0, remP)).forEach((k) => { floorP[k] += 1; });

    const pcts = {};
    const exactK = {};
    const floorK = {};
    keys.forEach((k) => {
      pcts[k] = floorP[k] / 10;
      exactK[k] = (floorP[k] / 1000) * totalKrw;
      floorK[k] = Math.floor(exactK[k]);
    });
    let remK = totalKrw - keys.reduce((acc, k) => acc + floorK[k], 0);
    keys.slice().sort((a, b) => (exactK[b] - floorK[b]) - (exactK[a] - floorK[a]))
      .slice(0, Math.max(0, remK)).forEach((k) => { floorK[k] += 1; });
    return { pcts, krws: floorK };
  }

  function computeAllocation(catKey, modelIds, budgetManwon, habitKey) {
    const cats = (DATA && DATA.categories) || [];
    const cat = cats.find((c) => c.key === catKey) || cats[0];
    const dnaModels = (DATA && DATA.model_dna && DATA.model_dna.models) || {};
    const validMids = modelIds.filter((m) => dnaModels[m]);
    const useMids = validMids.length ? validMids : Object.keys(dnaModels);
    const totalKrw = Math.max(10, Number(budgetManwon) || 300) * 10000;
    const habit = HABITS[habitKey] ? habitKey : "blog_heavy";

    const dnaMix = {};
    BUCKETS.forEach((b) => { dnaMix[b.key] = 0; });
    useMids.forEach((mid) => {
      const bp = dnaModels[mid].bucket_pct || {};
      BUCKETS.forEach((b) => { dnaMix[b.key] += Number(bp[b.key] || 0); });
    });
    if (useMids.length) {
      BUCKETS.forEach((b) => { dnaMix[b.key] /= useMids.length; });
    }

    const catCounts = {};
    BUCKETS.forEach((b) => { catCounts[b.key] = 0; });
    (((cat || {}).citations || {}).types || []).forEach((t) => {
      const bk = TYPE_TO_BUCKET[t.type || "other"] || "public_official";
      catCounts[bk] += Number(t.answers || 0);
    });
    const catTot = Object.values(catCounts).reduce((a, b) => a + b, 0) || 1;
    const blended = {};
    BUCKETS.forEach((b) => {
      const catPct = (catCounts[b.key] / catTot) * 100;
      blended[b.key] = 0.60 * dnaMix[b.key] + 0.40 * catPct;
    });

    const { pcts, krws } = roundExact(blended, totalKrw);
    const hMap = HABITS[habit].map;
    const tvd = 0.5 * BUCKETS.reduce((acc, b) => acc + Math.abs((hMap[b.key] || 0) - pcts[b.key]), 0);
    const wastedPct = Math.round(tvd * 10) / 10;
    const wastedKrw = Math.round((wastedPct / 100) * totalKrw);

    const domMap = {};
    (((cat || {}).citations || {}).domains || []).forEach((d) => {
      const bk = TYPE_TO_BUCKET[d.type || "other"] || "public_official";
      if (!domMap[bk]) domMap[bk] = [];
      if (d.domain && domMap[bk].length < 3) domMap[bk].push(d.domain);
    });

    const rows = BUCKETS.map((b) => ({
      key: b.key,
      label: b.label,
      desc: b.desc,
      pct: pcts[b.key],
      krw: krws[b.key],
      habitPct: hMap[b.key] || 0,
      deltaPp: Math.round((pcts[b.key] - (hMap[b.key] || 0)) * 10) / 10,
      domains: domMap[b.key] || [],
    })).sort((a, b) => b.krw - a.krw);

    return {
      cat,
      catKey: cat ? cat.key : "",
      catName: cat ? cat.name_ko : "",
      budgetManwon: totalKrw / 10000,
      totalKrw,
      modelIds: useMids,
      habitKey: habit,
      habitLabel: HABITS[habit].label,
      wastedPct,
      wastedKrw,
      rows,
    };
  }

  function getSelectedModels() {
    const boxes = Array.from(document.querySelectorAll("input[name='ai-model']"));
    const checked = boxes.filter((b) => b.checked).map((b) => b.value);
    return checked;
  }

  function renderSavedDiff(calc) {
    const note = $("saved-diff-note");
    if (!note) return;
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) { note.hidden = true; return; }
      const saved = JSON.parse(raw);
      const dw = calc.wastedKrw - (saved.wastedKrw || 0);
      const sign = dw > 0 ? "+" : (dw < 0 ? "-" : "");
      note.hidden = false;
      note.innerHTML =
        `저장된 기준안(<strong>${esc(saved.week || "-")}</strong> · ${esc(saved.catName)} · ${fmtMan(saved.totalKrw)} · ${esc(saved.habitLabel)}) 대비 ` +
        `낭비 추정액 차이: <strong>${dw === 0 ? "변동 없음" : sign + fmtKrw(Math.abs(dw))}</strong> ` +
        `(${saved.wastedPct}% → ${calc.wastedPct}%)`;
    } catch (_e) {
      note.hidden = true;
    }
  }

  function renderCalc() {
    if (!DATA || !$("calc-category")) return;
    const catKey = $("calc-category").value;
    const budgetManwon = Number($("calc-budget").value || 300);
    const habitKey = $("calc-habit").value;
    let selected = getSelectedModels();
    const warn = $("model-empty-warn");
    if (selected.length === 0) {
      if (warn) warn.hidden = false;
      return;
    }
    if (warn) warn.hidden = true;

    $("budget-display").textContent = Number(budgetManwon).toLocaleString("ko-KR") + "만 원";
    document.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.budget) === budgetManwon);
    });

    const calc = computeAllocation(catKey, selected, budgetManwon, habitKey);
    LAST_CALC = calc;

    $("verdict-title").textContent = `${calc.catName} · 월 ${budgetManwon.toLocaleString("ko-KR")}만 원 AI 맞춤 배분`;
    $("verdict-sub").textContent = `선택 AI ${calc.modelIds.length}종(60%) + 업종 실측 인용(40%) · 비교 기준: ${calc.habitLabel}`;
    $("waste-krw").textContent = fmtKrw(calc.wastedKrw);
    $("waste-sub").textContent = `월 예산의 ${calc.wastedPct}%가 현재 습관(${calc.habitLabel})과 어긋납니다`;

    const bar = $("alloc-bar");
    if (bar) {
      bar.innerHTML = calc.rows.map((r) => (
        `<div class="seg c-${esc(r.key)}" style="width:${r.pct}%" title="${esc(r.label)} ${r.pct}% (${fmtKrw(r.krw)})">` +
        `${r.pct >= 12 ? `<span>${r.pct}%</span>` : ""}</div>`
      )).join("");
    }

    const tbody = $("alloc-tbody");
    if (tbody) {
      const domHtml = (arr) => arr.length
        ? `<span class="dom-hint">핵심 출처: ${arr.map(esc).join(" · ")}</span>`
        : `<span class="dom-hint">업종 상위 인용 출처 연계</span>`;
      tbody.innerHTML = calc.rows.map((r) => {
        const dCls = r.deltaPp > 0.4 ? "delta-up" : (r.deltaPp < -0.4 ? "delta-down" : "");
        const dStr = r.deltaPp > 0 ? `+${r.deltaPp}pp` : `${r.deltaPp}pp`;
        return `<tr>` +
          `<td><span class="swatch c-${esc(r.key)}"></span><strong>${esc(r.label)}</strong>${domHtml(r.domains)}</td>` +
          `<td class="num">${r.pct.toFixed(1)}%</td>` +
          `<td class="num"><strong>${fmtKrw(r.krw)}</strong></td>` +
          `<td class="num ${dCls}">${dStr}</td>` +
          `</tr>`;
      }).join("") +
      `<tr class="total-row"><td>합계 (정확히 일치)</td><td class="num">100.0%</td><td class="num">${fmtKrw(calc.totalKrw)}</td><td class="num">TVD ${calc.wastedPct}%</td></tr>`;
    }

    renderSavedDiff(calc);
  }

  function applyQueryParams() {
    const sp = new URLSearchParams(window.location.search);
    if (sp.get("cat") && $("calc-category")) {
      const hasOpt = Array.from($("calc-category").options).some((o) => o.value === sp.get("cat"));
      if (hasOpt) $("calc-category").value = sp.get("cat");
    }
    if (sp.get("budget") && $("calc-budget")) {
      const v = Math.min(3000, Math.max(50, Number(sp.get("budget")) || 300));
      $("calc-budget").value = String(v);
    }
    if (sp.get("habit") && $("calc-habit") && HABITS[sp.get("habit")]) {
      $("calc-habit").value = sp.get("habit");
    }
    if (sp.get("models")) {
      const list = sp.get("models").split(",").filter(Boolean);
      const boxes = Array.from(document.querySelectorAll("input[name='ai-model']"));
      const valid = list.filter((m) => boxes.some((b) => b.value === m));
      if (valid.length) {
        boxes.forEach((b) => { b.checked = valid.includes(b.value); });
      }
    }
  }

  function buildMarkdownBrief(calc) {
    const week = ((DATA && DATA.latest_run) || {}).week_start || "-";
    const lines = [
      `# AI 마케팅 예산 배분 기획서 (${calc.catName})`,
      ``,
      `- **기준 주:** ${week} (출처: GenRank.com API v2)`,
      `- **월 예산:** ${fmtKrw(calc.totalKrw)} (${calc.budgetManwon.toLocaleString("ko-KR")}만 원)`,
      `- **비교 습관:** ${calc.habitLabel}`,
      `- **낭비 추정액:** **${fmtKrw(calc.wastedKrw)} (${calc.wastedPct}%)**`,
      `- **선택 AI 엔진:** ${calc.modelIds.join(", ")}`,
      ``,
      `| 채널 | 권장 비중 | 월 예산 | 기존 습관 대비 | 핵심 인용 출처 |`,
      `| --- | ---: | ---: | ---: | --- |`,
    ];
    calc.rows.forEach((r) => {
      const dStr = r.deltaPp > 0 ? `+${r.deltaPp}pp` : `${r.deltaPp}pp`;
      lines.push(`| ${r.label} | ${r.pct.toFixed(1)}% | ${fmtKrw(r.krw)} | ${dStr} | ${r.domains.join(", ") || "-"} |`);
    });
    lines.push("", `출처: GenRank.com · 생성 도구: https://aioadaa.github.io/genrank-audit-lens/`);
    return lines.join("\n");
  }

  function downloadFile(name, text, mime) {
    const blob = new Blob([text], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function bindActions() {
    if ($("calc-category")) $("calc-category").addEventListener("change", renderCalc);
    if ($("calc-budget")) $("calc-budget").addEventListener("input", renderCalc);
    if ($("calc-habit")) $("calc-habit").addEventListener("change", renderCalc);
    document.querySelectorAll("input[name='ai-model']").forEach((el) => el.addEventListener("change", renderCalc));
    document.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        $("calc-budget").value = btn.dataset.budget;
        renderCalc();
      });
    });

    if ($("btn-dl-md")) $("btn-dl-md").addEventListener("click", () => {
      if (!LAST_CALC) return;
      downloadFile(`ai-spend-plan-${LAST_CALC.catKey}-${LAST_CALC.budgetManwon}m.md`, buildMarkdownBrief(LAST_CALC), "text/markdown;charset=utf-8");
      showToast("기획서(.md) 저장 완료");
    });
    if ($("btn-dl-csv")) $("btn-dl-csv").addEventListener("click", () => {
      if (!LAST_CALC) return;
      const rows = [["채널", "권장비중(%)", "월예산(KRW)", "기존습관대비(pp)", "핵심인용출처"]];
      LAST_CALC.rows.forEach((r) => rows.push([r.label, r.pct.toFixed(1), r.krw, r.deltaPp, r.domains.join(" / ")]));
      const csv = "\uFEFF" + rows.map((row) => row.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
      downloadFile(`ai-spend-plan-${LAST_CALC.catKey}-${LAST_CALC.budgetManwon}m.csv`, csv, "text/csv;charset=utf-8");
      showToast("예산표(.csv) 저장 완료");
    });
    if ($("btn-copy-link")) $("btn-copy-link").addEventListener("click", () => {
      if (!LAST_CALC) return;
      const u = new URL(window.location.href);
      u.searchParams.set("cat", LAST_CALC.catKey);
      u.searchParams.set("budget", String(LAST_CALC.budgetManwon));
      u.searchParams.set("habit", LAST_CALC.habitKey);
      u.searchParams.set("models", LAST_CALC.modelIds.join(","));
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(u.toString()).then(() => showToast("시뮬레이션 링크 복사됨")).catch(() => showToast(u.toString()));
      } else {
        showToast("주소창에서 링크를 복사하세요");
      }
    });
    if ($("btn-save-plan")) $("btn-save-plan").addEventListener("click", () => {
      if (!LAST_CALC) return;
      const week = ((DATA && DATA.latest_run) || {}).week_start || "-";
      const payload = {
        week,
        catKey: LAST_CALC.catKey,
        catName: LAST_CALC.catName,
        totalKrw: LAST_CALC.totalKrw,
        habitLabel: LAST_CALC.habitLabel,
        wastedPct: LAST_CALC.wastedPct,
        wastedKrw: LAST_CALC.wastedKrw,
      };
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
        renderSavedDiff(LAST_CALC);
        showToast("이번 주 기준안 저장 완료");
      } catch (_e) {
        showToast("브라우저 저장 공간이 비활성화되어 있습니다");
      }
    });
  }

  function bindDirectoryFilter() {
    const input = $("dir-search");
    const empty = $("dir-empty");
    const reset = $("dir-reset-btn");
    if (!input) return;
    function applyFilter() {
      const q = input.value.trim().toLowerCase();
      const rows = Array.from(document.querySelectorAll("#dir-tbody tr"));
      let visible = 0;
      rows.forEach((tr) => {
        const hit = !q || (tr.dataset.search || "").toLowerCase().includes(q);
        tr.hidden = !hit;
        if (hit) visible += 1;
      });
      if (empty) empty.hidden = visible > 0;
      if ($("dir-count")) $("dir-count").textContent = `${visible} / ${rows.length}개 업종 표시`;
    }
    input.addEventListener("input", applyFilter);
    if (reset) reset.addEventListener("click", () => { input.value = ""; applyFilter(); input.focus(); });
  }

  function cleanDomainInput(val) {
    let s = String(val || "").trim().toLowerCase();
    s = s.replace(/^https?:\/\//, "").split("/")[0].replace(/\s+/g, "");
    if (!s || !/^[a-z0-9.-]+\.[a-z]{2,}$/.test(s)) return "";
    return s;
  }

  function bindRobotsTool() {
    const inp = $("domain-input");
    const out = $("robots-output");
    const copyBtn = $("btn-copy-robots");
    if (!inp || !out) return;
    function update() {
      const dom = cleanDomainInput(inp.value);
      if (!dom) {
        out.textContent = "위 입력칸에 실제 운영 도메인(예: 자사 홈페이지 주소)을 입력하거나\n오른쪽 실측 기업 버튼(snuh.org · lge.co.kr · ikea.com)을 누르면\n맞춤 robots.txt 권장 초안이 즉시 생성됩니다.";
        if (copyBtn) copyBtn.disabled = true;
        return;
      }
      if (copyBtn) copyBtn.disabled = false;
      out.textContent = [
        `# AI 검색·추천 크롤러 허용 권장안 (${dom})`,
        `# 출처 참고: GenRank.com 19종 AI 크롤러 점검 기준`,
        `User-agent: OAI-SearchBot`,
        `Allow: /`,
        `User-agent: GPTBot`,
        `Allow: /`,
        `User-agent: ClaudeBot`,
        `Allow: /`,
        `User-agent: PerplexityBot`,
        `Allow: /`,
        `User-agent: Google-Extended`,
        `Allow: /`,
        `Sitemap: https://${dom}/sitemap.xml`,
      ].join("\n");
    }
    inp.addEventListener("input", update);
    document.querySelectorAll(".sample-dom-btn").forEach((btn) => {
      btn.addEventListener("click", () => { inp.value = btn.dataset.domain || ""; update(); });
    });
    if (copyBtn) copyBtn.addEventListener("click", () => {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(out.textContent).then(() => showToast("robots.txt 복사됨"));
      }
    });
    update();
  }

  async function refreshSnapshot() {
    const errBanner = $("snapshot-error-banner");
    const loadBanner = $("snapshot-loading-banner");
    if (errBanner) errBanner.hidden = true;
    const slowTimer = window.setTimeout(() => { if (loadBanner) loadBanner.hidden = false; }, 250);
    try {
      const resp = await fetch("data/snapshot.json", { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const json = await resp.json();
      if (json && Array.isArray(json.categories) && json.categories.length) {
        // Keep server-computed model_dna if fresh JSON lacks it
        if (!json.model_dna && DATA && DATA.model_dna) json.model_dna = DATA.model_dna;
        DATA = json;
        renderCalc();
      }
    } catch (_e) {
      if (errBanner) errBanner.hidden = false;
    } finally {
      window.clearTimeout(slowTimer);
      if (loadBanner) loadBanner.hidden = true;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    applyQueryParams();
    bindActions();
    bindDirectoryFilter();
    bindRobotsTool();
    renderCalc();
    if ($("btn-retry-fetch")) $("btn-retry-fetch").addEventListener("click", refreshSnapshot);
    refreshSnapshot();
  });
})();
