# Fearless Ledger — model specification

Every number the app shows is computed from `data/aggregates.json`
(GRID-derived aggregates: 745 series / 1697 games) by the formulas
below. The Python engine (`engine/engine.py`) is the reference; the JS
port (`engine/engine.js`) is parity-tested against it.

## Inputs

- Champion aggregates: picks, bans, pick wins (all games), plus
  inferred role distribution (games/wins per role).
- Player aggregates: inferred role, comfort pool (games/wins per
  champion), derived from per-game rosters.
- Team aggregates: game win/loss, blue/red splits, derived roster
  (most-played player per role).
- Empirical curves: comfort decay by game number (top-3 share falls
  47.5% → 13.3% from game 1 to 5; first-ever picks rise 4.2% → 30.0%),
  ban economy by game number, blue-side win rate 52.68%.

## Role inference (data layer)

GRID meta tables have no role column. Roles are inferred by constrained
assignment: each team-game's five (player, champion) pairs must occupy
five distinct roles. Alternating assignment/affinity estimation with a
small seed set of unambiguous champions fixes the label permutation.
Validation: assigning roles from champion affinity alone (player
affinity disabled) still puts each player in one role 98.6% of their
games — the role structure is in the data, not imposed by the method.
A champion is eligible for a role if it has ≥3 inferred games there
and ≥12% share of its role games, or if the specific player has played
it (comfort evidence overrides thin global data).

## Strength model

- Shrunk win rate: `(wins + 0.5·W) / (games + W)`, edge = rate − 0.5.
- Champion strength: W = 100 (small samples stay near 0.5).
- Role strength: W = 40, shrunk toward the champion's global shrunk
  rate; used when the champion has ≥10 games in the role, else global.
- Comfort delta for (player, champion): player-champion shrunk rate
  (W = 6 toward the champion's shrunk rate) minus the champion's
  shrunk rate. Multiplied by a scarcity factor `1 + (1 − top3_share)`
  for the game number, from the empirical comfort-decay curve: comfort
  is worth more late in a series because it is scarcer then.
- Pick value now = role strength edge + comfort delta × scarcity.

## Opportunity cost and series reach

- Series-reach probabilities are computed by dynamic programming over
  score states from the per-game win probability (team-strength logit
  difference, dampened ×0.5, plus side logit ±0.107 from the empirical
  blue edge). Side alternates by game unless specified.
- Opportunity cost of spending champion c now is the *allocation
  loss* from a per-player pool-allocation DP. Let G_g(S) be the
  maximum reach-weighted draft value a player can still extract from
  pool S from game g onward:
  G_g(S) = max over c in S of [ reach_g · v_g(c) + G_{g+1}(S∖{c}) ],
  with G = 0 after the last game. S is the player's role-eligible
  champions outside the Fearless pool (top 12 by future value; weaker
  champions have ~zero allocation loss). The future loss of spending
  c at game g is L(c) = G_{g+1}(S) − G_{g+1}(S∖{c}) ≥ 0: the
  reach-weighted future value destroyed, including the cascade where
  the replacement pick is itself spent later. Pick score =
  v_g(c) − λ · L(c); λ = 1 reproduces the DP-optimal allocation,
  λ = 0 is single-game greedy. Future opponent bans are not modeled
  inside G (bans rotate; documented approximation).
- Net pick value = value now − λ × opportunity cost. λ is the policy
  parameter searched by the sequence optimizer (λ = 1 is the
  break-even price; λ = 0 is single-game greedy).

## Draft simulation (per game)

- Bans: each team bans the five opponent comfort picks with the
  highest series value (value now + opportunity cost, from the
  opponent's perspective). Champions already in the Fearless pool are
  never banned.
- Picks: roles are drafted in scarcity order (fewest viable candidates
  first). Each team picks the role-eligible champion maximizing
  value now − λ × opportunity cost, excluding Fearless-pool, banned,
  and already-picked champions.
- Game win probability: logistic with
  `logit = team_logit_diff + 1.0 × (our draft value − opp draft value)
  + side_logit`, where draft value = Σ pick values now.

## Sequence search

Expectimax over the remaining games. State: (game number, score,
Fearless pool). Our action each game: λ ∈ {0, 0.5, 1.0, 1.5}. The
opponent plays λ = 1.0. Terminal value: 1 if we win the series, else
0; internal value: P(win game) × V(win state) + P(lose) × V(lose
state). Memoized on the full state. Outputs: optimal λ per game on
the modal path, expected series win probability, and the planning
edge versus the λ = 0 (single-game greedy) baseline — the measured
value of sequence planning itself.

## Collapse risk

For each player: comfort picks remaining (pool champions with ≥2
career games in the dataset, not yet spent) versus expected games
still needed (reach-weighted). Flagged when remaining < expected
need. The empirical first-ever curve (4.2% → 30.0%) is shown as the
population-level anchor: pools do run out.

## Honest boundaries

- Strength is a win-rate edge, not a causal effect; player-champion
  rates confound team strength and opponent quality.
- No lane-matchup or counterpick modeling: the dataset's per-matchup
  samples are too thin to price counters honestly.
- Draft order is simplified to scarcity-ordered role picks with
  simultaneous ban sets; real drafts are sequential with counterpicks.
- No patch weighting: the dataset spans patches 15.x–26.x; strengths
  are series-era averages, not current-patch form.
- Role labels are inferred (98.6% champion-only purity), not official.
- Game win probability calibration (K = 1.0, team dampening ×0.5) is a
  modeling choice, stated here so every output can be recomputed.
