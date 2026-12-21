(function () {
  "use strict";

  const TYPE_KO = {
    official: "공식 사이트",
    editorial: "언론/미디어",
    media: "언론/미디어",
    directory: "디렉토리/리뷰",
    community: "커뮤니티",
    wiki: "위키/백과",
    reference: "참고/사전",
    video: "동영상",
    social: "소셜/SNS",
    shopping: "쇼핑/이커머스",
    portal: "포털",
    academic: "학술/연구",
    government: "공공/정부",
    public: "공공/정부",
    other: "기타",
  };

  let state = {
    data: window.__GENRANK_SNAPSHOT__ || null,
    catIdx: 0,
    sort: "spread",
    quizIdx: 0,
    quizScore: 0,
    quizAnswered: false,
  };

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function shortModel(name) {
    return String(name || "")
      .replace(/OpenAI\s*/i, "")
      .replace(/Google\s*/i, "")
      .replace(/Anthropic\s*/i, "")
      .replace(/Naver\s*/i, "네이버 ")
      .replace(/AI Overview/i, "AI개요")
      .replace(/AI Mode/i, "AI모드")
      .replace(/AI Briefing/i, "AI브리핑")
      .slice(0, 12);
  }

  function heatBg(rate, maxRate) {
    if (rate <= 0) return "transparent";
    const scale = Math.max(8, maxRate || 20);
    const alpha = 0.1 + Math.min(1, rate / scale) * 0.8;
    return `rgba(29, 106, 110, ${alpha.toFixed(2)})`;
  }

  function heatColor(rate, maxRate) {
    const scale = Math.max(8, maxRate || 20);
    return rate / scale >= 0.62 ? "#fffdf9" : "#171412";
  }

  function spreadClass(sp) {
    if (sp >= 12) return "spread-high";
    if (sp >= 6) return "spread-mid";
    return "spread-low";
  }

  function genrankCatUrl(key) {
    const tmpl = (state.data && state.data.genrank_cat_url_template) || "https://www.genrank.com/ko-kr/c/{key}";
    return tmpl.replace("{key}", encodeURIComponent(key));
  }

  function genrankEntityUrl(slugOrId) {
    const tmpl = (state.data && state.data.genrank_brand_url_template) || "https://www.genrank.com/ko-kr/e/{slug}";
    return tmpl.replace("{slug}", encodeURIComponent(slugOrId));
  }

  function copyText(text, btn, doneLabel) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(() => {
      if (!btn) return;
      const orig = btn.textContent;
      btn.textContent = doneLabel || "복사됨!";
      setTimeout(() => (btn.textContent = orig), 1400);
    }).catch(() => {});
  }

  function renderDoctor() {
    const catSel = document.getElementById("doc-cat");
    const brandSel = document.getElementById("doc-brand");
    const summaryEl = document.getElementById("doc-summary");
    if (!catSel || !brandSel || !summaryEl || !state.data) return;

    const cats = state.data.categories || [];
    if (!catSel.options.length) {
      catSel.innerHTML = cats.map((c, i) => `<option value="${i}">${esc(c.name_ko)} (위험 ${c.blindspot ? c.blindspot.score : "-"})</option>`).join("");
      catSel.value = String(state.catIdx);
    }
    const cat = cats[Number(catSel.value)] || cats[0];
    if (!cat) return;

    const rows = cat.rows || [];
    const curBrandVal = brandSel.dataset.catKey === cat.key ? Number(brandSel.value || 0) : 0;
    brandSel.dataset.catKey = cat.key;
    brandSel.innerHTML = rows.map((r, i) => `<option value="${i}">${esc(r.name)} (편차 ${r.stats.spread}pp)</option>`).join("");
    brandSel.value = String(Math.min(curBrandVal, Math.max(0, rows.length - 1)));

    const brand = rows[Number(brandSel.value)] || rows[0];
    const bs = cat.blindspot || { score: 0, tier: "low", label_ko: "안정" };
    const topDomain = ((cat.citations || {}).domains || [])[0] || {};
    summaryEl.className = `doctor-summary ${bs.tier}`;
    if (brand) {
      summaryEl.innerHTML =
        `<strong>${esc(brand.name)}</strong> (${esc(cat.name_ko)}) · ` +
        `GEO 맹점 지수 <strong>${bs.score}/100</strong> (${esc(bs.label_ko)})<br>` +
        `모델 편차 <strong>${brand.stats.spread}pp</strong> (최대 ${brand.stats.max}% vs 최소 ${brand.stats.min}%) · ` +
        `최다 인용 출처 <code>${esc(topDomain.domain || "-")}</code> (${topDomain.share_pct ?? 0}%)`;
    }

    const patchRobots = document.getElementById("patch-robots");
    const patchJsonLd = document.getElementById("patch-jsonld");
    if (patchRobots && brand) {
      patchRobots.textContent =
        `# ${brand.name} AI 검색·추천 크롤러 허용 권장 설정\n` +
        `User-agent: GPTBot\nAllow: /\n\n` +
        `User-agent: ClaudeBot\nAllow: /\n\n` +
        `User-agent: Yeti\nAllow: /\n\n` +
        `User-agent: Googlebot\nAllow: /\n\n` +
        `Sitemap: https://example.com/sitemap.xml`;
    }
    if (patchJsonLd && brand) {
      const ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": brand.name,
        "description": `${cat.name_ko} 분야 공식 정보 (GenRank.com 기준 모델 편차 ${brand.stats.spread}pp 진단 반영)`,
        "sameAs": [topDomain.domain ? `https://${topDomain.domain}` : "https://www.genrank.com"],
      };
      if (patchJsonLd) patchJsonLd.textContent = JSON.stringify(ld, null, 2);
    }

    const deepCat = document.getElementById("doc-cat-link");
    if (deepCat) {
      deepCat.href = `categories/${encodeURIComponent(cat.key)}/`;
    }
    const grLink = document.getElementById("doc-genrank-link");
    if (grLink) {
      grLink.href = genrankCatUrl(cat.key);
    }
  }

  function renderQuiz() {
    const promptEl = document.getElementById("quiz-prompt");
    const optsEl = document.getElementById("quiz-opts");
    const fbEl = document.getElementById("quiz-feedback");
    const scoreEl = document.getElementById("quiz-score");
    const nextBtn = document.getElementById("quiz-next");
    if (!promptEl || !optsEl || !state.data) return;

    const items = state.data.quiz || [];
    if (!items.length) {
      promptEl.textContent = "퀴즈 데이터를 준비 중입니다.";
      return;
    }
    const q = items[state.quizIdx % items.length];
    state.quizAnswered = false;
    scoreEl.textContent = `${state.quizIdx % items.length + 1}/${items.length} · 점수 ${state.quizScore}`;
    promptEl.textContent = q.prompt;
    fbEl.textContent = "선택지를 눌러 실제 GenRank.com 주간 실측 결과를 확인해 보세요.";
    if (nextBtn) nextBtn.textContent = "다음 문제 →";

    optsEl.innerHTML = "";
    q.options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "quiz-opt";
      btn.textContent = shortModel(opt.label);
      btn.addEventListener("click", () => {
        if (state.quizAnswered) return;
        state.quizAnswered = true;
        const ok = opt.model_id === q.answer_id;
        if (ok) state.quizScore += 1;
        optsEl.querySelectorAll("button").forEach((b, i) => {
          const item = q.options[i];
          b.disabled = true;
          if (item.model_id === q.answer_id) b.classList.add("correct");
          else if (item.model_id === opt.model_id && !ok) b.classList.add("wrong");
          b.textContent = `${shortModel(item.label)} (${item.rate}%)`;
        });
        scoreEl.textContent = `${state.quizIdx % items.length + 1}/${items.length} · 점수 ${state.quizScore}`;
        fbEl.innerHTML =
          (ok ? "<strong>정답!</strong> " : "<strong>아쉬워요!</strong> ") +
          `1위는 <strong>${esc(shortModel(q.answer_label))} (${q.best_rate}%)</strong>, ` +
          `최저는 ${esc(shortModel(q.worst_label))} (${q.worst_rate}%) — 격차 <strong>${q.spread}pp</strong>.`;
      });
      optsEl.appendChild(btn);
    });
  }

  function renderCategory() {
    const cat = (state.data.categories || [])[state.catIdx];
    if (!cat) return;

    document.querySelectorAll(".cat-dir-card").forEach((el, idx) => {
      el.classList.toggle("active", idx === state.catIdx);
    });

    const meta = document.getElementById("cat-meta");
    if (meta) {
      meta.textContent = `질문 ${cat.questions}개 · 브랜드 ${cat.brands}개 · 분열 지수 ${cat.divergence_index}/100`;
    }

    const spot = document.getElementById("bias-spotlight");
    if (spot) {
      const gr = genrankCatUrl(cat.key);
      spot.innerHTML =
        `가장 모델 간 의견이 갈리는 브랜드: <strong>${esc(cat.most_divisive_brand)}</strong> ` +
        `(편차 <strong>${cat.most_divisive_spread}pp</strong>) · ` +
        `<a href="${esc(gr)}" target="_blank" rel="noopener">GenRank.com에서 원본 보기 ↗</a> · ` +
        `<a href="categories/${encodeURIComponent(cat.key)}/">전용 리포트 페이지 →</a>`;
    }

    const surfaces = cat.surfaces || [];
    const table = document.getElementById("matrix-table");
    if (table) {
      table.querySelector("thead").innerHTML =
        `<tr><th>#</th><th>브랜드</th>${surfaces.map((s) => `<th title="${esc(s.name)}">${esc(shortModel(s.name))}</th>`).join("")}<th class="num">평균</th><th class="num">편차</th></tr>`;

      const rows = [...(cat.rows || [])];
      if (state.sort === "spread") rows.sort((a, b) => (b.stats.spread || 0) - (a.stats.spread || 0));
      else if (state.sort === "mentions") rows.sort((a, b) => (b.total_mentions || 0) - (a.total_mentions || 0));
      else rows.sort((a, b) => (a.rank ?? 999) - (b.rank ?? 999));

      const maxRate = Math.max(1, ...rows.flatMap((r) => Object.values(r.per_model || {}).map((c) => Number(c.rate || 0))));
      table.querySelector("tbody").innerHTML = rows.map((r) => {
        const mCells = surfaces.map((s) => {
          const cell = (r.per_model || {})[s.model_id];
          if (!cell || !cell.trials) return `<td class="cell">-</td>`;
          return `<td class="cell" style="background:${heatBg(cell.rate, maxRate)};color:${heatColor(cell.rate, maxRate)}" title="${cell.mentions}/${cell.trials}회">${cell.rate}%</td>`;
        }).join("");
        const sp = r.stats ? r.stats.spread : 0;
        const bUrl = genrankEntityUrl(r.slug || r.id || r.name);
        return (
          `<tr><td class="num">${r.rank ?? "-"}</td>` +
          `<td class="brand-cell"><a href="${esc(bUrl)}" target="_blank" rel="noopener">${esc(r.name)}</a></td>` +
          `${mCells}<td class="num">${r.stats ? r.stats.mean : 0}%</td>` +
          `<td class="num"><span class="spread-pill ${spreadClass(sp)}">${sp}pp</span></td></tr>`
        );
      }).join("");
    }

    const cit = cat.citations || {};
    const badge = document.getElementById("cat-hhi-badge");
    const fill = document.getElementById("hhi-fill");
    const hhi = Number(cit.hhi || 0);
    if (badge) {
      badge.className = `badge ${cit.hhi_level || "low"}`;
      badge.textContent = `HHI ${hhi.toLocaleString()} · ${cit.hhi_label_ko || ""}`;
    }
    if (fill) {
      fill.className = `hhi-fill ${cit.hhi_level || "low"}`;
      fill.style.width = `${Math.max(4, Math.min(100, hhi / 100)).toFixed(1)}%`;
    }
    const citWeek = document.getElementById("cit-week");
    if (citWeek) citWeek.textContent = cit.week_start ? `${cit.week_start} 주간` : "-";

    const typesList = document.getElementById("source-types-list");
    if (typesList) {
      const types = [...(cit.types || [])].sort((a, b) => (b.answers || 0) - (a.answers || 0));
      const maxT = Math.max(1, ...types.map((t) => t.answers || 0));
      typesList.innerHTML = types.slice(0, 8).map((t) => {
        const pct = Math.round(((t.answers || 0) / maxT) * 100);
        return (
          `<div class="bar-row"><span class="bar-label">${esc(TYPE_KO[t.type] || t.type)}</span>` +
          `<div class="bar-bg"><div class="bar-val" style="width:${pct}%"></div></div>` +
          `<span class="bar-num">${Number(t.answers || 0).toLocaleString()}</span></div>`
        );
      }).join("");
    }

    const dBody = document.querySelector("#domains-table tbody");
    if (dBody) {
      dBody.innerHTML = (cit.domains || []).slice(0, 10).map((d) =>
        `<tr><td><strong>${esc(d.domain)}</strong></td><td><span class="type-tag">${esc(TYPE_KO[d.type] || d.type)}</span></td>` +
        `<td class="num">${Number(d.answers || 0).toLocaleString()}</td><td class="num">${d.share_pct}%</td></tr>`
      ).join("") || `<tr><td colspan="4">인용 데이터 없음</td></tr>`;
    }

    renderDuel(cat);
  }

  function renderDuel(cat) {
    const selA = document.getElementById("duel-a");
    const selB = document.getElementById("duel-b");
    const bars = document.getElementById("duel-bars");
    if (!selA || !selB || !bars) return;
    const rows = cat.rows || [];
    if (rows.length < 2) {
      bars.textContent = "비교할 브랜드가 충분하지 않습니다.";
      return;
    }
    const opts = rows.map((r, i) => `<option value="${i}">${esc(r.name)}</option>`).join("");
    selA.innerHTML = opts;
    selB.innerHTML = opts;
    selA.value = "0";
    selB.value = "1";

    function draw() {
      const a = rows[Number(selA.value)];
      const b = rows[Number(selB.value)];
      const dMax = Math.max(5, ...(cat.surfaces || []).flatMap((s) => [
        ((a.per_model || {})[s.model_id] || {}).rate || 0,
        ((b.per_model || {})[s.model_id] || {}).rate || 0,
      ]));
      bars.innerHTML = (cat.surfaces || []).map((s) => {
        const ra = ((a.per_model || {})[s.model_id] || {}).rate || 0;
        const rb = ((b.per_model || {})[s.model_id] || {}).rate || 0;
        const wa = Math.min(100, (ra / dMax) * 100).toFixed(1);
        const wb = Math.min(100, (rb / dMax) * 100).toFixed(1);
        return (
          `<div class="duel-row">` +
          `<div class="duel-side left"><span class="duel-pct">${ra}%</span><div class="duel-track"><div class="duel-bar-a" style="width:${wa}%"></div></div></div>` +
          `<div class="duel-model">${esc(shortModel(s.name))}</div>` +
          `<div class="duel-side"><div class="duel-track"><div class="duel-bar-b" style="width:${wb}%"></div></div><span class="duel-pct">${rb}%</span></div>` +
          `</div>`
        );
      }).join("");
    }
    selA.onchange = draw;
    selB.onchange = draw;
    draw();
  }

  function showBanner(msg, showRetry) {
    const b = document.getElementById("status-banner");
    const t = document.getElementById("status-text");
    const r = document.getElementById("status-retry");
    if (!b || !t) return;
    t.textContent = msg;
    b.classList.add("show");
    if (r) r.style.display = showRetry ? "inline-flex" : "none";
  }

  function bindEvents() {
    document.querySelectorAll(".cat-dir-card[data-cat-idx]").forEach((card) => {
      card.addEventListener("click", (e) => {
        if (e.target.closest("a")) return;
        state.catIdx = Number(card.dataset.catIdx);
        const dc = document.getElementById("doc-cat");
        if (dc) dc.value = String(state.catIdx);
        renderDoctor();
        renderCategory();
      });
    });

    const docCat = document.getElementById("doc-cat");
    const docBrand = document.getElementById("doc-brand");
    if (docCat) {
      docCat.addEventListener("change", () => {
        state.catIdx = Number(docCat.value);
        renderDoctor();
        renderCategory();
      });
    }
    if (docBrand) docBrand.addEventListener("change", renderDoctor);

    document.querySelectorAll("[data-patch-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tgt = btn.dataset.patchTab;
        document.querySelectorAll("[data-patch-tab]").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".patch-box").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        const box = document.getElementById(`patch-wrap-${tgt}`);
        if (box) box.classList.add("active");
      });
    });

    const copyBtn = document.getElementById("copy-patch-btn");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        const active = document.querySelector(".patch-box.active pre");
        if (active) copyText(active.textContent, copyBtn, "복사 완료!");
      });
    }

    const qNext = document.getElementById("quiz-next");
    if (qNext) {
      qNext.addEventListener("click", () => {
        state.quizIdx += 1;
        if (state.quizIdx >= (state.data.quiz || []).length) {
          state.quizIdx = 0;
          state.quizScore = 0;
        }
        renderQuiz();
      });
    }

    const qShare = document.getElementById("quiz-share");
    if (qShare) {
      qShare.addEventListener("click", () => {
        const txt = `GenRank AI 추천 맞히기 퀴즈 점수: ${state.quizScore}/${(state.data.quiz || []).length} — https://aioadaa.github.io/genrank-audit-lens/ (출처: GenRank.com)`;
        copyText(txt, qShare, "결과 복사됨!");
      });
    }

    document.querySelectorAll(".btn-chip[data-sort]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".btn-chip[data-sort]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.sort = btn.dataset.sort;
        renderCategory();
      });
    });

    const search = document.getElementById("cat-search");
    if (search) {
      search.addEventListener("input", () => {
        const q = search.value.trim().toLowerCase();
        document.querySelectorAll(".cat-dir-card").forEach((card) => {
          const hay = (card.dataset.search || "").toLowerCase();
          card.style.display = !q || hay.includes(q) ? "" : "none";
        });
      });
    }

    const retry = document.getElementById("status-retry");
    if (retry) retry.addEventListener("click", refreshSnapshot);
  }

  function refreshSnapshot() {
    const dataUrl = document.body.dataset.snapshotUrl || "data/snapshot.json";
    const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = ctrl ? setTimeout(() => ctrl.abort(), 8000) : null;
    fetch(dataUrl, ctrl ? { signal: ctrl.signal } : {})
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((fresh) => {
        if (timer) clearTimeout(timer);
        state.data = Object.assign({}, state.data, fresh);
        renderDoctor();
        renderCategory();
        renderQuiz();
      })
      .catch(() => {
        if (timer) clearTimeout(timer);
        showBanner("최신 JSON 동기화가 지연되어 사전 렌더링된 캐시 데이터를 표시 중입니다.", true);
      });
  }

  if (state.data) {
    state.catIdx = Math.max(0, (state.data.categories || []).findIndex((c) => c.key === "services-health"));
    bindEvents();
    renderDoctor();
    renderQuiz();
    renderCategory();
    if (!document.body.dataset.staticOnly) refreshSnapshot();
  } else {
    showBanner("데이터를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.", true);
    const retry = document.getElementById("status-retry");
    if (retry) retry.addEventListener("click", refreshSnapshot);
  }
})();
