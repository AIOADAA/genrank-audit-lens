/* Ask-Two-AIs (둘에게 물어봐) v4.0 — Consumer Decision Safeguard */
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

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }
  function catUrl(key) { return `https://www.genrank.com/ko-kr/c/${encodeURIComponent(key)}`; }
  function brandUrl(slug) { return `https://www.genrank.com/ko-kr/e/${encodeURIComponent(slug)}`; }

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
    const dissentNames = Array.from(new Set(dissenting.map((d) => d.brand))).join(", ") || "대체 후보";

    const prompt =
      `방금 ${primary.label}에게 '${cat.name_ko}' 추천을 물었더니 '${primary.brand}'(언급률 ${primary.rate}%)을 1위로 꼽았어. ` +
      `하지만 한국어 AI 교차측정(출처: GenRank.com)에서는 '${dissentNames}'도 상위권으로 갈려. ` +
      `'${primary.brand}'의 단점·주의사항을 먼저 3가지 짚어주고, '${dissentNames}'와 장단점을 표로 비교해 줘. ` +
      `근거는 ${topDoms.join(", ") || "공식 사이트와 리뷰"} 같은 실제 출처를 우선해 줘.`;

    return { cat, primary, partner, agreeing, dissenting, uniq, tier, riskLabel, pair, pDna, qDna, prompt, picks };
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

    $("rx-pick-grid").innerHTML = rx.picks.map((p) => {
      const cls = "pick-chip" + (p.model_id === rx.primary.model_id ? " is-primary" : "") + (p.model_id === rx.partner.model_id ? " is-partner" : "");
      const role = p.model_id === rx.primary.model_id ? " [내 1차 AI]" : (p.model_id === rx.partner.model_id ? " [추천 2차 AI]" : "");
      return `<div class="${cls}">` +
        `<span class="pc-model">${esc(p.label)}${role}</span>` +
        `<span class="pc-brand"><a href="${esc(brandUrl(p.slug))}" target="_blank" rel="noopener">${esc(p.brand)} ↗</a></span>` +
        `<span class="pc-meta">${p.rate}% (${p.mentions}/${p.trials}회)</span>` +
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
    $("btn-open-partner").textContent = `${rx.partner.label}로 교차질문 열기 ↗`;
    renderChecklist(rx.cat.key);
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
      "PRODID:-//Ask-Two-AIs//GenRank v4.0//KO",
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
    }
    if (sp.get("ai") && MODEL_URLS[sp.get("ai")]) {
      CURRENT_AI = sp.get("ai");
    }
  }

  function bindEvents() {
    if ($("rx-category")) {
      $("rx-category").addEventListener("change", (e) => {
        CURRENT_CAT = e.target.value;
        renderRx();
      });
    }
    document.querySelectorAll(".ai-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        CURRENT_AI = btn.dataset.ai;
        renderRx();
      });
    });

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
        if (!json.model_dna && DATA && DATA.model_dna) json.model_dna = DATA.model_dna;
        if (!json.pair_stats && DATA && DATA.pair_stats) json.pair_stats = DATA.pair_stats;
        DATA = json;
        renderRx();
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
    refreshSnapshot(false);
  });
})();
