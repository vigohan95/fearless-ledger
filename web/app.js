/* Fearless Ledger — coach UI (milestone 1 scaffold) */
"use strict";

const DATA = window.__AGGREGATES__;
const engine = new Engine(DATA);
const ROLE_ORDER = ["top", "jungle", "mid", "adc", "support"];
const ROLE_LABEL = {
  top: "Top", jungle: "Jungle", mid: "Mid",
  adc: "ADC", support: "Support"
};

const state = {
  ourTeam: "Cloud9 Kia",
  oppTeam: "T1",
  format: 5,
  scoreUs: 0,
  scoreOpp: 0,
  sideNext: "blue",
  used: new Set(),
  curveChampion: null,
};

const $ = (sel) => document.querySelector(sel);

function pct(x) {
  return (x * 100).toFixed(1) + "%";
}

function signed(x) {
  return (x >= 0 ? "+" : "") + x.toFixed(3);
}

function teamOptions(selected) {
  return DATA.teams.map((t) =>
    `<option value="${t.name}"${t.name === selected ? " selected" : ""}>${t.name}</option>`
  ).join("");
}

function renderControls() {
  $("#our-team").innerHTML = teamOptions(state.ourTeam);
  $("#opp-team").innerHTML = teamOptions(state.oppTeam);
  $("#score-us").textContent = state.scoreUs;
  $("#score-opp").textContent = state.scoreOpp;
  $("#side-toggle").textContent =
    state.sideNext === "blue" ? "Blue side next" : "Red side next";
  $("#side-toggle").setAttribute("aria-label",
    `Next game side: ${state.sideNext}`);
  $("#side-toggle").setAttribute("aria-pressed",
    state.sideNext === "blue" ? "true" : "false");
  document.querySelectorAll("[data-format]").forEach((b) => {
    const active = parseInt(b.dataset.format, 10) === state.format;
    b.classList.toggle("active", active);
    b.setAttribute("aria-pressed", active ? "true" : "false");
  });
  renderPoolEditor();
}

function renderPoolEditor() {
  const filter = ($("#pool-filter").value || "").toLowerCase();
  const champs = DATA.champions
    .filter((c) => c.name.toLowerCase().includes(filter))
    .slice(0, 60);
  $("#pool-grid").innerHTML = champs.map((c) => {
    const used = state.used.has(c.name);
    return `<button class="chip${used ? " used" : ""}"
      data-champ="${c.name}" aria-pressed="${used}">${c.name}</button>`;
  }).join("");
  $("#pool-count").textContent =
    `${state.used.size} champions in the Fearless pool`;
}

function trajectorySVG(games) {
  if (!games.length) return "";
  const W = 640, H = 190, PAD = 38;
  const n = games.length;
  const x = (i) => PAD + i * (W - 2 * PAD) / Math.max(1, n - 1);
  const y = (v) => H - PAD - v * (H - 2 * PAD);
  const series = games.map((g, i) =>
    `${x(i)},${y(g.series_win_prob_from_here)}`).join(" ");
  const bars = games.map((g, i) => {
    const bw = Math.min(46, (W - 2 * PAD) / n * 0.5);
    return `<rect class="traj-bar" x="${x(i) - bw / 2}"
      y="${y(g.win_prob)}" width="${bw}" height="${y(0) - y(g.win_prob)}"/>
      <text x="${x(i)}" y="${y(g.win_prob) - 5}"
      text-anchor="middle">${pct(g.win_prob)}</text>
      <text x="${x(i)}" y="${H - 12}" text-anchor="middle">G${g.game}</text>`;
  }).join("");
  const dots = games.map((g, i) =>
    `<circle cx="${x(i)}" cy="${y(g.series_win_prob_from_here)}" r="3.5"/>
     <text x="${x(i)}" y="${y(g.series_win_prob_from_here) - 9}"
     text-anchor="middle">${pct(g.series_win_prob_from_here)}</text>`
  ).join("");
  return `<h3>Series trajectory (modal path)</h3>
    <p class="hint">Bars: win probability of each game on the projected
    path. Line: series win probability from that game onward, under the
    optimal plan.</p>
    <svg viewBox="0 0 ${W} ${H}" class="curve traj">
      <line x1="${PAD}" y1="${y(0.5)}" x2="${W - PAD}" y2="${y(0.5)}"
        class="zero"/>
      ${bars}
      <polyline points="${series}"/>
      ${dots}
    </svg>`;
}

function gameCard(g) {
  const picks = (obj, cls) => ROLE_ORDER.map((r) =>
    `<div class="pick-row"><span class="role role-${r}">${ROLE_LABEL[r]}</span>
     <span class="pick-name">${obj[r] || "—"}</span></div>`).join("");
  const bans = (arr) => arr.map((b) =>
    `<span class="ban-chip">${b}</span>`).join("");
  const wp = Math.round(g.win_prob * 100);
  const proj = g.win_prob >= 0.5
    ? `<span class="proj proj-w">projected W</span>`
    : `<span class="proj proj-l">projected L</span>`;
  const dvTotal = Math.abs(g.our_draft_value)
    + Math.abs(g.opp_draft_value) || 1;
  const dvUs = Math.round(
    Math.max(0, g.our_draft_value) / dvTotal * 100);
  return `<article class="game-card">
    <header>
      <h3>Game ${g.game}</h3>
      <span class="side side-${g.side}">${g.side} side</span>
      <span class="lambda">λ = ${g.lambda}</span>
      ${proj}
      <span class="series-p">series ${pct(g.series_win_prob_from_here)}</span>
    </header>
    <div class="winbar"><div class="winbar-fill" style="width:${wp}%"></div>
      <span>win prob ${pct(g.win_prob)}</span></div>
    <div class="dvbar" title="draft value share">
      <div class="dvbar-us" style="width:${dvUs}%"></div>
      <span>draft value ${signed(g.our_draft_value)} vs
        ${signed(g.opp_draft_value)}</span></div>
    <div class="draft-grid">
      <div><h4>${state.ourTeam}</h4>${picks(g.our_picks)}
        <div class="bans">Bans ${bans(g.our_bans)}</div>
        <div class="draft-value">draft value ${signed(g.our_draft_value)}</div></div>
      <div><h4>${state.oppTeam}</h4>${picks(g.opp_picks)}
        <div class="bans">Bans ${bans(g.opp_bans)}</div>
        <div class="draft-value">draft value ${signed(g.opp_draft_value)}</div></div>
    </div>
  </article>`;
}

function adviceTable(advice) {
  let html = `<h3>Game ${advice.game} — pick advice</h3>`;
  for (const role of ROLE_ORDER) {
    const block = advice.picks[role];
    if (!block) continue;
    html += `<h4><span class="role role-${role}">${ROLE_LABEL[role]}</span>
      ${block.player}</h4>
      <table class="advice"><thead><tr><th>Champion</th><th>Value now</th>
      <th>Future loss</th><th>Net</th><th>Call</th></tr></thead><tbody>`;
    for (const c of block.candidates) {
      html += `<tr class="${c.advice}">
        <td>${c.champion}${c.in_comfort_pool ? ' <span class="comfort">comfort</span>' : ""}</td>
        <td>${signed(c.value_now)}</td><td>${c.opportunity_cost.toFixed(3)}</td>
        <td>${signed(c.net)}</td>
        <td>${c.advice === "spend_now" ? "Spend now" : "Hold"}</td></tr>`;
    }
    html += "</tbody></table>";
  }
  html += `<h4>Ban targets</h4><table class="advice"><thead><tr>
    <th>Champion</th><th>Threatens</th><th>Series value</th></tr></thead><tbody>`;
  for (const b of advice.bans) {
    html += `<tr><td>${b.champion}</td><td>${b.threatens} (${ROLE_LABEL[b.role]})</td>
      <td>${b.series_value.toFixed(3)}</td></tr>`;
  }
  html += "</tbody></table>";
  return html;
}

function curveSVG(curves) {
  const names = Object.keys(curves);
  if (!names.length) return "";
  if (!state.curveChampion || !curves[state.curveChampion]) {
    state.curveChampion = names[0];
  }
  const pts = curves[state.curveChampion];
  const W = 520, H = 180, PAD = 34;
  const vals = pts.map((p) => p.net_if_spent);
  const min = Math.min(0, ...vals), max = Math.max(0, ...vals);
  const x = (i) => PAD + i * (W - 2 * PAD) / Math.max(1, pts.length - 1);
  const y = (v) => H - PAD - (v - min) / (max - min || 1) * (H - 2 * PAD);
  const line = pts.map((p, i) => `${x(i)},${y(p.net_if_spent)}`).join(" ");
  const dots = pts.map((p, i) =>
    `<circle cx="${x(i)}" cy="${y(p.net_if_spent)}" r="3.5"/>
     <text x="${x(i)}" y="${H - 10}" text-anchor="middle">G${p.game}</text>
     <text x="${x(i)}" y="${y(p.net_if_spent) - 8}" text-anchor="middle">${p.net_if_spent.toFixed(2)}</text>`
  ).join("");
  const options = names.map((n) =>
    `<option${n === state.curveChampion ? " selected" : ""}>${n}</option>`).join("");
  return `<h3>Opportunity-cost curve</h3>
    <label>Comfort pick <select id="curve-select"
      aria-label="Champion for opportunity-cost curve">${options}</select></label>
    <p class="hint">Net value if spent in each remaining game.
    Rising curve = the pick is worth more later; spend when it peaks
    relative to the games the series is likely to reach.</p>
    <svg viewBox="0 0 ${W} ${H}" class="curve">
      <line x1="${PAD}" y1="${y(0)}" x2="${W - PAD}" y2="${y(0)}" class="zero"/>
      <polyline points="${line}"/>
      ${dots}
    </svg>`;
}

function riskList(risks) {
  const depthBar = (r) => {
    const maxSeg = 8;
    const segs = [];
    for (let i = 0; i < maxSeg; i++) {
      const cls = i < r.comfort_left
        ? (i < r.expected_games_needed ? "seg-on" : "seg-spare")
        : "seg-off";
      segs.push(`<span class="seg ${cls}"></span>`);
    }
    return `<span class="depth">${segs.join("")}</span>`;
  };
  const rows = risks.map((r) => `<tr class="${r.at_risk ? "risk" : ""}">
    <td>${r.side === "us" ? state.ourTeam : state.oppTeam}</td>
    <td>${r.player}</td><td>${ROLE_LABEL[r.role]}</td>
    <td>${depthBar(r)} ${r.comfort_left}</td>
    <td>${r.expected_games_needed}</td>
    <td>${r.off_pool_game ? "G" + r.off_pool_game : "—"}</td>
    <td>${r.at_risk ? "At risk" : "OK"}</td></tr>`).join("");
  return `<h3>Comfort-pool collapse risk</h3>
    <p class="hint">Empirical anchor: first-ever picks rise from 4.2% of
    game-1 picks to 30.0% by game 5 — pools run out. "Off-pool game" is
    the first game where the optimal allocation leaves the player's
    comfort pool.</p>
    <table class="advice"><thead><tr><th>Team</th><th>Player</th><th>Role</th>
    <th>Comfort left</th><th>Expected games</th><th>Off-pool</th>
    <th>Status</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function plan() {
  const btn = $("#plan-btn");
  btn.disabled = true;
  btn.textContent = "Planning…";
  setTimeout(() => {
    const t0 = performance.now();
    const result = engine.planSeries(state.ourTeam, state.oppTeam,
      state.format, state.scoreUs, state.scoreOpp, [...state.used],
      state.sideNext);
    const ms = Math.round(performance.now() - t0);
    $("#headline").innerHTML = `
      <div class="big-num">${pct(result.series_win_prob)}</div>
      <div class="headline-label">series win probability —
        ${state.ourTeam} vs ${state.oppTeam}</div>
      <div class="headline-sub">Single-game greedy baseline
        ${pct(result.baseline_series_win_prob)} ·
        planning edge <strong>${signed(result.planning_edge)}</strong> ·
        searched ${result.search_nodes} states in ${ms} ms</div>`;
    $("#trajectory").innerHTML = trajectorySVG(result.games);
    $("#games").innerHTML = result.games.map(gameCard).join("");
    $("#advice").innerHTML = adviceTable(result.next_game_advice);
    $("#curve").innerHTML =
      curveSVG(result.next_game_advice.opportunity_curves);
    $("#risk").innerHTML = riskList(result.collapse_risk);
    const sel = $("#curve-select");
    if (sel) sel.addEventListener("change", () => {
      state.curveChampion = sel.value;
      $("#curve").innerHTML =
        curveSVG(result.next_game_advice.opportunity_curves);
      const s2 = $("#curve-select");
      if (s2) s2.addEventListener("change", () => {
        state.curveChampion = s2.value;
        $("#curve").innerHTML =
          curveSVG(result.next_game_advice.opportunity_curves);
      });
    });
    btn.disabled = false;
    btn.textContent = "Plan series";
  }, 30);
}

function bind() {
  $("#our-team").addEventListener("change", (e) => {
    state.ourTeam = e.target.value;
  });
  $("#opp-team").addEventListener("change", (e) => {
    state.oppTeam = e.target.value;
  });
  document.querySelectorAll("[data-format]").forEach((b) => {
    b.addEventListener("click", () => {
      state.format = parseInt(b.dataset.format, 10);
      const need = Math.floor(state.format / 2) + 1;
      state.scoreUs = Math.min(state.scoreUs, need - 1);
      state.scoreOpp = Math.min(state.scoreOpp, need - 1);
      renderControls();
    });
  });
  const bump = (key, delta) => {
    const need = Math.floor(state.format / 2) + 1;
    state[key] = Math.max(0, Math.min(need - 1, state[key] + delta));
    renderControls();
  };
  $("#us-plus").addEventListener("click", () => bump("scoreUs", 1));
  $("#us-minus").addEventListener("click", () => bump("scoreUs", -1));
  $("#opp-plus").addEventListener("click", () => bump("scoreOpp", 1));
  $("#opp-minus").addEventListener("click", () => bump("scoreOpp", -1));
  $("#side-toggle").addEventListener("click", () => {
    state.sideNext = state.sideNext === "blue" ? "red" : "blue";
    renderControls();
  });
  $("#pool-filter").addEventListener("input", renderPoolEditor);
  $("#pool-grid").addEventListener("click", (e) => {
    const champ = e.target.dataset && e.target.dataset.champ;
    if (!champ) return;
    if (state.used.has(champ)) state.used.delete(champ);
    else state.used.add(champ);
    renderPoolEditor();
  });
  $("#pool-clear").addEventListener("click", () => {
    state.used.clear();
    renderPoolEditor();
  });
  $("#plan-btn").addEventListener("click", plan);
}

renderControls();
bind();
plan();
