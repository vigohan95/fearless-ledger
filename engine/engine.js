// Fearless Ledger engine v2 — JS port of engine.py (parity-tested).
// Implements docs/MODEL.md. Works in browser and Node (for parity tests).
"use strict";

const ROLES = ["top", "jungle", "mid", "adc", "support"];
const PRIOR_CHAMP = 100.0;
const PRIOR_ROLE = 40.0;
const PRIOR_PLAYER_CHAMP = 6.0;
const PRIOR_TEAM = 60.0;
const TEAM_DAMPEN = 0.5;
const DRAFT_K = 1.0;
const SIDE_LOGIT = 0.107;
const LAMBDAS = [0.0, 0.5, 1.0, 1.5];
const OPP_LAMBDA = 1.0;

function shrunkRate(wins, games, priorW, priorRate = 0.5) {
  if (games <= 0) return priorRate;
  return (wins + priorRate * priorW) / (games + priorW);
}

function logit(p) {
  p = Math.min(Math.max(p, 1e-6), 1 - 1e-6);
  return Math.log(p / (1 - p));
}

function sigmoid(x) {
  return 1.0 / (1.0 + Math.exp(-x));
}

function round4(x) {
  return Math.round(x * 10000) / 10000;
}

class Engine {
  constructor(data) {
    this.data = data;
    this.champions = {};
    for (const c of data.champions) this.champions[c.name] = c;
    this.players = {};
    for (const p of data.players) this.players[p.name] = p;
    this.teams = {};
    for (const t of data.teams) this.teams[t.name] = t;
    this.top3Share = {};
    for (const [g, v] of Object.entries(data.comfort_decay_by_game_number)) {
      this.top3Share[parseInt(g, 10)] = v.top3_share;
    }
    this._poolCache = {};
    this._valueCache = {};
    this._lossCache = {};
    this._eligibleCache = {};
    this._rosterCache = {};
    this._sigCache = new WeakMap();
  }

  _sig(set) {
    let s = this._sigCache.get(set);
    if (s === undefined) {
      s = [...set].sort().join(",");
      this._sigCache.set(set, s);
    }
    return s;
  }

  _eligible(player, role) {
    const key = player + "|" + role;
    if (!(key in this._eligibleCache)) {
      const out = [];
      for (const name of Object.keys(this.champions)) {
        if (this.roleEligible(player, name, role)) out.push(name);
      }
      this._eligibleCache[key] = out;
    }
    return this._eligibleCache[key];
  }

  champRate(name) {
    const c = this.champions[name];
    if (!c) return 0.5;
    return shrunkRate(c.pick_wins, c.picks, PRIOR_CHAMP);
  }

  roleRate(name, role) {
    const c = this.champions[name];
    if (!c) return 0.5;
    const base = this.champRate(name);
    const r = c.roles[role];
    if (!r || r.games < 10) return base;
    return shrunkRate(r.wins, r.games, PRIOR_ROLE, base);
  }

  playerPool(player) {
    if (!(player in this._poolCache)) {
      const p = this.players[player];
      const pool = {};
      if (p) for (const e of p.pool) pool[e.champion] = e;
      this._poolCache[player] = pool;
    }
    return this._poolCache[player];
  }

  comfortDelta(player, champ, game) {
    const entry = this.playerPool(player)[champ];
    if (!entry) return 0.0;
    const base = this.champRate(champ);
    const pcRate = shrunkRate(entry.wins, entry.games,
      PRIOR_PLAYER_CHAMP, base);
    const share = (game in this.top3Share) ? this.top3Share[game] : 0.3;
    const scarcity = 1.0 + (1.0 - share);
    return (pcRate - base) * scarcity;
  }

  pickValueNow(player, champ, role, game) {
    const key = [player, champ, role, game].join("|");
    if (!(key in this._valueCache)) {
      this._valueCache[key] = (this.roleRate(champ, role) - 0.5)
        + this.comfortDelta(player, champ, game);
    }
    return this._valueCache[key];
  }

  roleEligible(player, champ, role) {
    const c = this.champions[champ];
    if (!c || c.picks <= 0) return false;
    if (champ in this.playerPool(player)) return true;
    const r = c.roles[role];
    return !!(r && r.games >= 3 && r.share >= 0.12);
  }

  candidates(player, role, used, banned = new Set()) {
    const out = [];
    for (const name of this._eligible(player, role)) {
      if (used.has(name) || banned.has(name)) continue;
      out.push(name);
    }
    return out;
  }

  teamRate(teamName) {
    const t = this.teams[teamName];
    return shrunkRate(t.games_won, t.games_played, PRIOR_TEAM);
  }

  baseGameProb(ourTeam, oppTeam, ourSide) {
    const diff = logit(this.teamRate(ourTeam))
      - logit(this.teamRate(oppTeam));
    const side = ourSide === "blue" ? SIDE_LOGIT : -SIDE_LOGIT;
    return sigmoid(TEAM_DAMPEN * diff + side);
  }

  reachProbs(winsNeeded, scoreUs, scoreOpp, pGame) {
    let dist = new Map([[scoreUs + "," + scoreOpp, 1.0]]);
    const reach = {};
    let game = scoreUs + scoreOpp + 1;
    const maxGame = 2 * winsNeeded - 1;
    while (game <= maxGame) {
      let total = 0;
      for (const v of dist.values()) total += v;
      reach[game] = total;
      const nxt = new Map();
      for (const [k, prob] of dist.entries()) {
        const [wu, wo] = k.split(",").map(Number);
        const p = pGame(game, wu, wo);
        const states = [[[wu + 1, wo], p], [[wu, wo + 1], 1 - p]];
        for (const [[a, b], pp] of states) {
          if (a >= winsNeeded || b >= winsNeeded) continue;
          const kk = a + "," + b;
          nxt.set(kk, (nxt.get(kk) || 0) + prob * pp);
        }
      }
      dist = nxt;
      game += 1;
    }
    return reach;
  }

  _poolSet(player, role, game, used, maxGames) {
    const cands = [];
    const futs = {};
    for (const name of this._eligible(player, role)) {
      if (used.has(name)) continue;
      let m = -Infinity;
      for (let g = game; g <= maxGames; g++) {
        m = Math.max(m, this.pickValueNow(player, name, role, g));
      }
      futs[name] = m;
      cands.push(name);
    }
    cands.sort((a, b) => {
      const d = futs[b] - futs[a];
      return d !== 0 ? d : (a < b ? -1 : 1);
    });
    return cands.slice(0, 12);
  }

  _poolValue(player, role, game, poolArr, mask, reach, maxGames,
             cache) {
    if (game > maxGames || mask === 0) return 0.0;
    const key = game * 4096 + mask;
    if (key in cache) return cache[key];
    const w = reach[game] || 0.0;
    let best = 0.0;
    for (let i = 0; i < poolArr.length; i++) {
      if (!(mask & (1 << i))) continue;
      const v = w * this.pickValueNow(player, poolArr[i], role, game)
        + this._poolValue(player, role, game + 1, poolArr,
          mask & ~(1 << i), reach, maxGames, cache);
      if (v > best) best = v;
    }
    cache[key] = best;
    return best;
  }

  _futureLosses(player, role, game, reach, used, maxGames) {
    const reachKey = [];
    for (let g = game; g <= maxGames; g++) {
      reachKey.push(round4(reach[g] || 0));
    }
    const key = [player, role, game, this._sig(used),
      reachKey.join(",")].join("|");
    if (key in this._lossCache) return this._lossCache[key];
    const losses = {};
    if (game < maxGames) {
      const poolArr = this._poolSet(player, role, game, used,
        maxGames);
      const fullMask = (1 << poolArr.length) - 1;
      const cache = {};
      const withAll = this._poolValue(player, role, game + 1,
        poolArr, fullMask, reach, maxGames, cache);
      for (let i = 0; i < poolArr.length; i++) {
        const without = this._poolValue(player, role, game + 1,
          poolArr, fullMask & ~(1 << i), reach, maxGames, cache);
        losses[poolArr[i]] = Math.max(0.0, withAll - without);
      }
    }
    this._lossCache[key] = losses;
    return losses;
  }

  futureLoss(player, champ, role, game, reach, used, maxGames) {
    return this._futureLosses(player, role, game, reach, used,
      maxGames)[champ] || 0.0;
  }

  opportunityCost(player, champ, role, game, reach, used = new Set()) {
    const games = Object.keys(reach).map(Number);
    const maxGames = games.length ? Math.max(...games) : game;
    return this.futureLoss(player, champ, role, game, reach, used,
      maxGames);
  }

  _roster(teamName) {
    if (!(teamName in this._rosterCache)) {
      const t = this.teams[teamName];
      const out = {};
      for (const role of ROLES) {
        if (t.roster[role]) out[role] = t.roster[role].player;
      }
      this._rosterCache[teamName] = out;
    }
    return this._rosterCache[teamName];
  }

  _banTargets(oppRoster, game, reach, used, n = 5) {
    const scored = [];
    for (const [role, player] of Object.entries(oppRoster)) {
      for (const champ of Object.keys(this.playerPool(player))) {
        if (used.has(champ)) continue;
        if (!this.roleEligible(player, champ, role)) continue;
        const total = this.pickValueNow(player, champ, role, game)
          + this.opportunityCost(player, champ, role, game, reach, used);
        scored.push([total, champ]);
      }
    }
    scored.sort((a, b) => (b[0] - a[0])
      || (a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0));
    const seen = new Set();
    const out = [];
    for (const [, champ] of scored) {
      if (!seen.has(champ)) {
        seen.add(champ);
        out.push(champ);
      }
      if (out.length >= n) break;
    }
    return out;
  }

  _draftTeam(roster, game, reach, used, banned, lam) {
    const cand = {};
    for (const [role, player] of Object.entries(roster)) {
      cand[role] = this.candidates(player, role, used, banned);
    }
    const order = Object.keys(roster).sort((a, b) =>
      (cand[a].length - cand[b].length) || (a < b ? -1 : 1));
    const picks = {};
    let value = 0.0;
    const taken = new Set([...used, ...banned]);
    for (const role of order) {
      const player = roster[role];
      let best = null;
      let bestKey = null;
      for (const champ of cand[role]) {
        if (taken.has(champ)) continue;
        const net = this.pickValueNow(player, champ, role, game)
          - lam * this.opportunityCost(player, champ, role, game,
            reach, used);
        const key = [net,
          this.champions[champ].picks + this.champions[champ].bans];
        if (bestKey === null || key[0] > bestKey[0]
          || (key[0] === bestKey[0] && key[1] > bestKey[1])
          || (key[0] === bestKey[0] && key[1] === bestKey[1]
            && champ < best)) {
          best = champ;
          bestKey = key;
        }
      }
      if (best === null) {
        const rest = Object.keys(this.champions).filter(
          (c) => !taken.has(c) && this.champions[c].picks > 0);
        if (rest.length) {
          best = rest.reduce((a, b) =>
            this.pickValueNow(player, b, role, game)
            > this.pickValueNow(player, a, role, game) ? b : a);
        }
      }
      if (best !== null) {
        picks[role] = best;
        taken.add(best);
        value += this.pickValueNow(player, best, role, game);
      }
    }
    return [picks, value];
  }

  simulateGame(ctx, game, used, lam, reach) {
    const ourRoster = this._roster(ctx.our_team);
    const oppRoster = this._roster(ctx.opp_team);
    const ourBans = this._banTargets(oppRoster, game, reach, used);
    const oppBans = this._banTargets(ourRoster, game, reach, used);
    const banned = new Set([...ourBans, ...oppBans]);
    const [ourPicks, ourValue] = this._draftTeam(
      ourRoster, game, reach, used, banned, lam);
    const usedPlus = new Set([...used, ...Object.values(ourPicks)]);
    const [oppPicks, oppValue] = this._draftTeam(
      oppRoster, game, reach, usedPlus, banned, OPP_LAMBDA);
    const side = ctx.side_for_game(game);
    const diff = logit(this.teamRate(ctx.our_team))
      - logit(this.teamRate(ctx.opp_team));
    const sideLogit = side === "blue" ? SIDE_LOGIT : -SIDE_LOGIT;
    const p = sigmoid(TEAM_DAMPEN * diff
      + DRAFT_K * (ourValue - oppValue) + sideLogit);
    const newUsed = new Set([...used, ...Object.values(ourPicks),
      ...Object.values(oppPicks)]);
    return {
      game, side, lambda: lam,
      our_bans: ourBans, opp_bans: oppBans,
      our_picks: ourPicks, opp_picks: oppPicks,
      our_draft_value: round4(ourValue),
      opp_draft_value: round4(oppValue),
      win_prob: p, used_after: newUsed,
    };
  }

  planSeries(ourTeam, oppTeam, formatGames = 5, scoreUs = 0,
             scoreOpp = 0, usedPicks = [], ourSideNext = "blue") {
    const winsNeeded = Math.floor(formatGames / 2) + 1;
    const startGame = scoreUs + scoreOpp + 1;
    const sideForGame = (game) => {
      if ((game - startGame) % 2 === 0) return ourSideNext;
      return ourSideNext === "blue" ? "red" : "blue";
    };
    const ctx = {
      our_team: ourTeam, opp_team: oppTeam,
      side_for_game: sideForGame
    };
    const reachCache = new Map();
    const reachFor = (game, wu, wo) => {
      const k = game + "|" + wu + "|" + wo;
      if (!reachCache.has(k)) {
        reachCache.set(k, this.reachProbs(
          winsNeeded, wu, wo,
          (g) => this.baseGameProb(ourTeam, oppTeam,
            sideForGame(g))));
      }
      return reachCache.get(k);
    };

    const simCache = new Map();
    const sim = (game, wu, wo, used, lam) => {
      const k = [game, wu, wo, lam, this._sig(used)].join("|");
      if (!simCache.has(k)) {
        simCache.set(k, this.simulateGame(ctx, game, used, lam,
          reachFor(game, wu, wo)));
      }
      return simCache.get(k);
    };

    const memo = new Map();
    let nodes = 0;
    const value = (game, wu, wo, used) => {
      if (wu >= winsNeeded) return 1.0;
      if (wo >= winsNeeded) return 0.0;
      const key = [game, wu, wo, this._sig(used)].join("|");
      if (memo.has(key)) return memo.get(key);
      nodes += 1;
      let best = -1.0;
      for (const lam of LAMBDAS) {
        const s = sim(game, wu, wo, used, lam);
        const v = s.win_prob * value(game + 1, wu + 1, wo,
            s.used_after)
          + (1 - s.win_prob) * value(game + 1, wu, wo + 1,
            s.used_after);
        best = Math.max(best, v);
      }
      memo.set(key, best);
      return best;
    };

    const fixedPolicyValue = (lamFixed) => {
      const memo2 = new Map();
      const v2 = (game, wu, wo, used) => {
        if (wu >= winsNeeded) return 1.0;
        if (wo >= winsNeeded) return 0.0;
        const key = [game, wu, wo, this._sig(used)].join("|");
        if (memo2.has(key)) return memo2.get(key);
        const s = sim(game, wu, wo, used, lamFixed);
        const v = s.win_prob * v2(game + 1, wu + 1, wo, s.used_after)
          + (1 - s.win_prob) * v2(game + 1, wu, wo + 1, s.used_after);
        memo2.set(key, v);
        return v;
      };
      return v2(startGame, scoreUs, scoreOpp, new Set(usedPicks));
    };

    const used0 = new Set(usedPicks);
    const optimal = value(startGame, scoreUs, scoreOpp, used0);
    const baseline = fixedPolicyValue(0.0);

    const games = [];
    let wu = scoreUs;
    let wo = scoreOpp;
    let used = used0;
    let game = startGame;
    while (wu < winsNeeded && wo < winsNeeded) {
      let bestV = -1.0;
      let bestSim = null;
      for (const lam of LAMBDAS) {
        const s = sim(game, wu, wo, used, lam);
        const v = s.win_prob * value(game + 1, wu + 1, wo,
            s.used_after)
          + (1 - s.win_prob) * value(game + 1, wu, wo + 1,
            s.used_after);
        if (v > bestV) {
          bestV = v;
          bestSim = s;
        }
      }
      const simOut = {...bestSim};
      simOut.win_prob = round4(simOut.win_prob);
      simOut.series_win_prob_from_here = round4(bestV);
      delete simOut.used_after;
      games.push(simOut);
      if (bestSim.win_prob >= 0.5) wu += 1; else wo += 1;
      used = bestSim.used_after;
      game += 1;
    }

    return {
      our_team: ourTeam, opp_team: oppTeam,
      format: formatGames,
      score: [scoreUs, scoreOpp],
      series_win_prob: round4(optimal),
      baseline_series_win_prob: round4(baseline),
      planning_edge: round4(optimal - baseline),
      search_nodes: nodes,
      games,
      next_game_advice: this._nextGameAdvice(
        ctx, startGame, scoreUs, scoreOpp, used0, winsNeeded),
      collapse_risk: this._collapseRisk(
        ctx, startGame, scoreUs, scoreOpp, used0, winsNeeded),
    };
  }

  _nextGameAdvice(ctx, game, wu, wo, used, winsNeeded) {
    const reach = this.reachProbs(winsNeeded, wu, wo,
      (g) => this.baseGameProb(ctx.our_team, ctx.opp_team,
        ctx.side_for_game(g)));
    const roster = this._roster(ctx.our_team);
    const oppRoster = this._roster(ctx.opp_team);
    const picks = {};
    const curves = {};
    for (const [role, player] of Object.entries(roster)) {
      const rows = [];
      for (const champ of this.candidates(player, role, used)) {
        const vNow = this.pickValueNow(player, champ, role, game);
        const oc = this.opportunityCost(player, champ, role, game,
          reach, used);
        rows.push({
          champion: champ,
          value_now: round4(vNow),
          opportunity_cost: round4(oc),
          net: round4(vNow - oc),
          in_comfort_pool: champ in this.playerPool(player),
          advice: (vNow - oc) >= 0 ? "spend_now" : "hold",
        });
      }
      rows.sort((a, b) => (b.net - a.net)
        || (b.value_now - a.value_now)
        || (a.champion < b.champion ? -1 : 1));
      const top = rows.slice(0, 5);
      const shown = new Set(top.map((r) => r.champion));
      for (const r of rows) {
        if (top.length >= 9) break;
        if (r.in_comfort_pool && !shown.has(r.champion)) top.push(r);
      }
      picks[role] = {player, candidates: top};
      for (const r of top) {
        if (r.in_comfort_pool) {
          curves[r.champion] = Object.keys(reach).map(Number)
            .filter((g) => g >= game).sort((a, b) => a - b)
            .map((g) => ({
              game: g,
              net_if_spent: round4(
                this.pickValueNow(player, r.champion, role, g)
                - this.opportunityCost(player, r.champion, role, g,
                  reach, used)),
            }));
        }
      }
    }
    const bans = [];
    for (const [role, player] of Object.entries(oppRoster)) {
      for (const champ of Object.keys(this.playerPool(player))) {
        if (used.has(champ)
          || !this.roleEligible(player, champ, role)) continue;
        const total = this.pickValueNow(player, champ, role, game)
          + this.opportunityCost(player, champ, role, game, reach, used);
        bans.push({
          champion: champ, threatens: player, role,
          series_value: round4(total)
        });
      }
    }
    bans.sort((a, b) => (b.series_value - a.series_value)
      || (a.champion < b.champion ? -1 : 1));
    return {
      game, picks, bans: bans.slice(0, 5),
      opportunity_curves: curves
    };
  }

  _allocationPath(player, role, game, used, reach, maxGames) {
    let pool = this._poolSet(player, role, game, used, maxGames);
    const cache = {};
    const path = {};
    let g = game;
    while (g <= maxGames && pool.size > 0) {
      const w = reach[g] || 0.0;
      let best = null;
      let bestV = -Infinity;
      for (const champ of pool) {
        const rest = new Set(pool);
        rest.delete(champ);
        const v = w * this.pickValueNow(player, champ, role, g)
          + this._poolValue(player, role, g + 1, rest, reach,
            maxGames, cache);
        if (v > bestV || (v === bestV && champ < best)) {
          best = champ;
          bestV = v;
        }
      }
      path[g] = best;
      pool = new Set(pool);
      pool.delete(best);
      g += 1;
    }
    return path;
  }

  _collapseRisk(ctx, game, wu, wo, used, winsNeeded) {
    const reach = this.reachProbs(winsNeeded, wu, wo,
      (g) => this.baseGameProb(ctx.our_team, ctx.opp_team,
        ctx.side_for_game(g)));
    const maxGames = Math.max(...Object.keys(reach).map(Number));
    const expectedNeed = Object.values(reach).reduce((a, b) => a + b, 0);
    const out = [];
    for (const [side, team] of [["us", ctx.our_team],
      ["opp", ctx.opp_team]]) {
      for (const [role, player] of Object.entries(this._roster(team))) {
        const pool = this.playerPool(player);
        const comfort = Object.entries(pool)
          .filter(([c, e]) => e.games >= 2 && !used.has(c))
          .map(([c]) => c);
        const path = this._allocationPath(player, role, game, used,
          reach, maxGames);
        let offPoolGame = null;
        for (const g of Object.keys(path).map(Number)
          .sort((a, b) => a - b)) {
          if (this.comfortDelta(player, path[g], g) <= 0) {
            offPoolGame = g;
            break;
          }
        }
        const atRisk = comfort.length < expectedNeed
          || (offPoolGame !== null && (reach[offPoolGame] || 0) >= 0.25);
        out.push({
          side, player, role,
          comfort_left: comfort.length,
          expected_games_needed: Math.round(expectedNeed * 100) / 100,
          off_pool_game: offPoolGame,
          at_risk: atRisk,
        });
      }
    }
    return out;
  }
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {Engine, ROLES};
}
if (typeof window !== "undefined") {
  window.Engine = Engine;
}
