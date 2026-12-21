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

  let state = { data: null, catIdx: 0, sort: "spread" };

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
    const norm = Math.min(1, rate / scale);
    const alpha = 0.1 + norm * 0.8;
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

  function renderHeaderKPIs(data) {
    const run = data.latest_run || {};
    const week = run.week_start || (data.global_sources && data.global_sources.week_start) || "-";
    document.getElementById("hero-week").textContent = `${week} 주간 인덱스`;
    document.getElementById("kpi-models").textContent = `${(data.models || []).length}개`;
    document.getElementById("kpi-cats").textContent = `${Number(data.total_categories || 0).toLocaleString()}개`;

    const gs = data.global_sources || {};
    document.getElementById("kpi-hhi").textContent = Number(gs.hhi || 0).toLocaleString();
    document.getElementById("kpi-hhi-label").textContent = gs.hhi_label_ko || "-";

    const cats = data.categories || [];
    if (cats.length) {
      const top = [...cats].sort((a, b) => (b.divergence_index || 0) - (a.divergence_index || 0))[0];
      document.getElementById("kpi-div-cat").textContent = top.name_ko;
      document.getElementById("kpi-div-val").textContent = `분열 지수 ${top.divergence_index} / 100`;
    }
    document.getElementById("footer-ts").textContent = (data.generated_at || "").slice(0, 16).replace("T", " ") + " UTC";
  }

  function renderTabs() {
    const wrap = document.getElementById("cat-tabs");
    wrap.innerHTML = "";
    (state.data.categories || []).forEach((c, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cat-tab" + (idx === state.catIdx ? " active" : "");
      btn.innerHTML = `${esc(c.name_ko)}<small>분열 ${c.divergence_index}</small>`;
      btn.addEventListener("click", () => {
        state.catIdx = idx;
        renderCategory();
      });
      wrap.appendChild(btn);
    });
  }

  function renderMatrix(cat) {
    document.getElementById("cat-meta").textContent =
      `질문 ${cat.questions}개 · 브랜드 ${cat.brands}개 · 분열 지수 ${cat.divergence_index}/100`;

    const spotlight = document.getElementById("bias-spotlight");
    if (cat.most_divisive_brand) {
      spotlight.innerHTML =
        `가장 모델 간 의견이 갈리는 브랜드: <strong>${esc(cat.most_divisive_brand)}</strong> ` +
        `(최대-최소 언급률 편차 <strong>${cat.most_divisive_spread}pp</strong>). ` +
        `같은 질문을 물어도 특정 AI는 자주 추천하고 다른 AI는 거의 언급하지 않는 편향 구간입니다.`;
    } else {
      spotlight.textContent = "충분한 모델 비교 데이터가 없는 카테고리입니다.";
    }

    const surfaces = cat.surfaces || [];
    const table = document.getElementById("matrix-table");
    const headCells = surfaces.map((s) => `<th title="${esc(s.name)}">${esc(shortModel(s.name))}</th>`).join("");
    table.querySelector("thead").innerHTML =
      `<tr><th>#</th><th>브랜드</th>${headCells}<th class="num">평균</th><th class="num">편차</th></tr>`;

    const rows = [...(cat.rows || [])];
    if (state.sort === "spread") rows.sort((a, b) => (b.stats.spread || 0) - (a.stats.spread || 0));
    else if (state.sort === "mentions") rows.sort((a, b) => (b.total_mentions || 0) - (a.total_mentions || 0));
    else rows.sort((a, b) => (a.rank ?? 999) - (b.rank ?? 999));

    const maxRate = Math.max(
      1,
      ...rows.flatMap((r) => Object.values(r.per_model || {}).map((c) => Number(c.rate || 0)))
    );

    const bodyHtml = rows
      .map((r) => {
        const mCells = surfaces
          .map((s) => {
            const cell = (r.per_model || {})[s.model_id];
            if (!cell || !cell.trials) return `<td class="cell">-</td>`;
            return `<td class="cell" style="background:${heatBg(cell.rate, maxRate)};color:${heatColor(cell.rate, maxRate)}" title="${cell.mentions}/${cell.trials}회">${cell.rate}%</td>`;
          })
          .join("");
        const sp = r.stats ? r.stats.spread : 0;
        return (
          `<tr>` +
          `<td class="num">${r.rank ?? "-"}</td>` +
          `<td class="brand-cell">${esc(r.name)}</td>` +
          `${mCells}` +
          `<td class="num">${r.stats ? r.stats.mean : 0}%</td>` +
          `<td class="num"><span class="spread-pill ${spreadClass(sp)}">${sp}pp</span></td>` +
          `</tr>`
        );
      })
      .join("");
    table.querySelector("tbody").innerHTML = bodyHtml;
  }

  function renderCitations(cat) {
    const cit = cat.citations || {};
    const hhi = Number(cit.hhi || 0);
    const badge = document.getElementById("cat-hhi-badge");
    badge.className = `badge ${cit.hhi_level || "low"}`;
    badge.textContent = `HHI ${hhi.toLocaleString()} · ${cit.hhi_label_ko || ""}`;

    const fill = document.getElementById("hhi-fill");
    fill.className = `hhi-fill ${cit.hhi_level || "low"}`;
    fill.style.width = `${Math.max(4, Math.min(100, hhi / 100)).toFixed(1)}%`;

    document.getElementById("cit-week").textContent = cit.week_start ? `${cit.week_start} 주간` : "-";

    const types = (cit.types || []).map((t) => {
      let val = Number(t.answers || 0);
      if (!val && Array.isArray(t.by_model)) {
        val = t.by_model.reduce((acc, m) => acc + Number((m && (m.responses ?? m.answers)) || 0), 0);
      }
      return { type: t.type, answers: val };
    }).sort((a, b) => b.answers - a.answers);
    const maxT = Math.max(1, ...types.map((t) => t.answers));
    document.getElementById("source-types-list").innerHTML = types.slice(0, 8).map((t) => {
      const pct = Math.round(((t.answers || 0) / maxT) * 100);
      return (
        `<div class="bar-row">` +
        `<span class="bar-label">${esc(TYPE_KO[t.type] || t.type)}</span>` +
        `<div class="bar-bg"><div class="bar-val" style="width:${pct}%"></div></div>` +
        `<span class="bar-num">${Number(t.answers || 0).toLocaleString()}</span>` +
        `</div>`
      );
    }).join("");

    const dRows = (cit.domains || []).slice(0, 12).map((d) => (
      `<tr>` +
      `<td><strong>${esc(d.domain)}</strong></td>` +
      `<td><span class="type-tag">${esc(TYPE_KO[d.type] || d.type)}</span></td>` +
      `<td class="num">${Number(d.answers || 0).toLocaleString()}</td>` +
      `<td class="num">${d.share_pct}%</td>` +
      `</tr>`
    )).join("");
    document.querySelector("#domains-table tbody").innerHTML = dRows || `<tr><td colspan="4">인용 데이터 없음</td></tr>`;
  }

  function renderDuel(cat) {
    const selA = document.getElementById("duel-a");
    const selB = document.getElementById("duel-b");
    const rows = cat.rows || [];
    if (rows.length < 2) {
      document.getElementById("duel-bars").textContent = "비교할 브랜드가 충분하지 않습니다.";
      return;
    }
    const opts = rows.map((r, i) => `<option value="${i}">${esc(r.name)}</option>`).join("");
    selA.innerHTML = opts;
    selB.innerHTML = opts;
    selA.value = "0";
    selB.value = rows.length > 1 ? "1" : "0";

    function draw() {
      const a = rows[Number(selA.value)];
      const b = rows[Number(selB.value)];
      const duelMax = Math.max(
        5,
        ...(cat.surfaces || []).flatMap((s) => [
          ((a.per_model || {})[s.model_id] || {}).rate || 0,
          ((b.per_model || {})[s.model_id] || {}).rate || 0,
        ])
      );
      const html = (cat.surfaces || []).map((s) => {
        const ra = ((a.per_model || {})[s.model_id] || {}).rate || 0;
        const rb = ((b.per_model || {})[s.model_id] || {}).rate || 0;
        const wa = Math.min(100, (ra / duelMax) * 100).toFixed(1);
        const wb = Math.min(100, (rb / duelMax) * 100).toFixed(1);
        return (
          `<div class="duel-row">` +
          `<div class="duel-side left"><span class="duel-pct">${ra}%</span><div class="duel-track"><div class="duel-bar-a" style="width:${wa}%"></div></div></div>` +
          `<div class="duel-model">${esc(shortModel(s.name))}</div>` +
          `<div class="duel-side"><div class="duel-track"><div class="duel-bar-b" style="width:${wb}%"></div></div><span class="duel-pct">${rb}%</span></div>` +
          `</div>`
        );
      }).join("");
      document.getElementById("duel-bars").innerHTML = html;
    }
    selA.onchange = draw;
    selB.onchange = draw;
    draw();
  }

  function renderEntities(data) {
    const wrap = document.getElementById("entity-cards");
    const ents = data.featured_entities || [];
    if (!ents.length) {
      wrap.innerHTML = `<p class="muted">크롤러 점검 데이터가 없습니다.</p>`;
      return;
    }
    wrap.innerHTML = ents.map((e) => {
      const site = e.site || {};
      const reading = site.reading || {};
      const crawlers = reading.crawlers || site.crawlers || site.ai_crawlers || null;
      let tags = "";
      if (crawlers && typeof crawlers === "object") {
        tags = Object.entries(crawlers).slice(0, 10).map(([k, v]) => {
          const sv = String(v).toLowerCase();
          const allowed = v === true || sv === "open" || sv.includes("allow");
          return `<span class="ctag ${allowed ? "allow" : "block"}">${esc(k)}: ${allowed ? "허용" : "차단"}</span>`;
        }).join("");
      }
      const primaryCat = (e.categories || [])[0] || {};
      const citedTxt = site.cited_answers != null ? ` · 인용 응답 ${site.cited_answers}건` : "";
      const httpsTxt = reading.https === true ? "HTTPS ✓" : "";
      const robotsTxt = reading.robots === "found" ? "robots.txt ✓" : "";
      const metaLine = [httpsTxt, robotsTxt].filter(Boolean).join(" · ");
      return (
        `<article class="entity-card">` +
        `<h4>${esc(e.name)}</h4>` +
        `<p>${e.website ? `<a href="${esc(e.website.startsWith("http") ? e.website : "https://" + e.website)}" target="_blank" rel="noopener">${esc(e.website)}</a>` : "공식 사이트 미등록"}${citedTxt}</p>` +
        `<p>대표 카테고리: ${esc(primaryCat.name_ko || primaryCat.key || "-")} · 4주 언급 ${primaryCat.mentions_4w ?? "-"}회</p>` +
        (metaLine ? `<p class="muted">${esc(metaLine)}</p>` : "") +
        (tags ? `<div class="crawler-tags">${tags}</div>` : `<p class="muted">AI 크롤러 세부 상태 미제공</p>`) +
        `</article>`
      );
    }).join("");
  }

  function renderCategory() {
    renderTabs();
    const cat = (state.data.categories || [])[state.catIdx];
    if (!cat) return;
    renderMatrix(cat);
    renderCitations(cat);
    renderDuel(cat);
  }

  document.querySelectorAll(".btn-chip[data-sort]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".btn-chip[data-sort]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.sort = btn.dataset.sort;
      renderMatrix(state.data.categories[state.catIdx]);
    });
  });

  fetch("data/snapshot.json")
    .then((r) => {
      if (!r.ok) throw new Error("snapshot load failed: " + r.status);
      return r.json();
    })
    .then((data) => {
      state.data = data;
      state.catIdx = Math.max(0, (data.categories || []).findIndex((c) => c.key === "services-health"));
      renderHeaderKPIs(data);
      renderCategory();
      renderEntities(data);
    })
    .catch((err) => {
      document.getElementById("bias-spotlight").textContent = "스냅샷 데이터를 불러오지 못했습니다: " + err.message;
    });
})();
