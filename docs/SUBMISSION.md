# Devpost submission draft — Fearless Ledger

Event: Cloud9 × JetBrains hackathon, Category 2 (LoL macro / draft).
Deadline 2027-01-12 12:00 PT. This draft is the source text for the
Devpost page; paste fields as-is at submission time (main chat).

## Title

Fearless Ledger — series draft planning for Fearless play

## Tagline

Every pick is an asset: price what spending it costs the rest of the
series, then search the whole series — both teams drafting — to
maximize series win probability.

## Inspiration

Single-game draft tools answer "what is strong now?" In Fearless
format that is the wrong question: every champion picked is gone for
the rest of the series, so a pick's real price is the future value it
destroys. The GRID dataset shows the cost is real — first-ever picks
rise from 4.2% of game-1 picks to 30.0% by game 5, and players' top-3
comfort share falls from 47.5% to 13.3%. Pools run out; coaches feel
it in game 4. We built the tool that prices it in game 1.

## What it does

Fearless Ledger plans a whole best-of series, not one draft:

- **Prices every pick** as value-now minus expected future loss,
  where future loss comes from an exact per-player pool-allocation DP
  (which comfort picks to reserve for which future games, weighted by
  the probability the series reaches them).
- **Searches the series**: expectimax over the remaining games with
  both teams drafting every game (bans targeted by series value,
  scarcity-ordered role picks), optimizing a per-game planning
  intensity λ ∈ {0, 0.5, 1.0, 1.5}.
- **Advises the next game**: spend-now vs hold calls per role with
  value/loss/net numbers, ban targets ranked by series value, and an
  opportunity-cost curve per comfort pick.
- **Warns about comfort-pool collapse**: per-player depth bars and
  the first game where the optimal allocation leaves their comfort
  pool.

Example (reproducible in the app): Cloud9 Kia vs T1, Bo5 — series win
probability 51.95% under the optimal plan vs 51.76% for single-game
greedy. The edge is honestly small between two deep, symmetric pools;
it concentrates where pools are thin or the series state is
asymmetric, which is exactly where coaches need the warning.

## How we built it

- **Data layer** (Python): GRID meta tables have no role column, so
  roles are inferred by constrained assignment (five distinct roles
  per team-game; seed anchors fix label permutation). Champion-only
  assignment still puts each player in one role 98.6% of their games
  — the structure is in the data, not imposed. Comfort pools and team
  rosters are derived from per-game rosters: 1,697 games, 44 teams,
  156 champions, 280 players. Aggregates only; no raw data is
  redistributed.
- **Engine** (Python reference + JS port, parity-tested): shrunk
  win-rate strengths, comfort deltas scaled by empirical scarcity,
  score-aware series-reach DP, pool-allocation DP, two-team draft
  simulation, expectimax search. 47 engine tests cover data
  integrity, the Fearless invariant (zero repeat picks across the 556
  multi-game series in the source data), search dominance, and
  determinism.
- **Web app**: single-file, offline-capable coach UI (trajectory
  chart, per-game draft cards, advice tables, opportunity curves,
  collapse warnings), smoke-tested under a DOM stub.
- **JetBrains toolchain**: Junie (JetBrains AI agent) completed real
  coding tasks on this codebase (session records in `evidence/`);
  IntelliJ IDEA format and full-project inspect runs are committed
  (`.idea/`, `evidence/inspect-01/`). The JS engine was then
  optimized 2.7× (bitmask pool DP, memoized search) with parity
  unchanged.

## Challenges we ran into

- Role inference without labels: solved with constrained assignment
  and validated at 98.6% purity under a non-circular champion-only
  check.
- Honest pricing: win-rate edges are not causal, and per-matchup
  samples are too thin for counterpick pricing — we state the model
  boundaries in the app and in `docs/MODEL.md` instead of inventing
  precision.
- Performance: full two-team series search in the browser needed
  bitmask DP + memoization to plan a Bo5 in under a second.

## Accomplishments we're proud of

- Every number in the app is reproducible from the published
  aggregates by the formulas in `docs/MODEL.md`; the JS engine is
  parity-tested against the Python reference on three scenarios.
- The data itself validated the premise: 556 multi-game series in
  GRID contain zero repeat picks — the dataset is Fearless, and the
  comfort-decay curves are measured, not assumed.
- The planning edge is reported against an honest greedy baseline,
  including the states where it is ~0.

## What we learned

Comfort scarcity is the series' hidden currency: a pick's value
rises late in a series precisely because pools are emptying, and the
optimal λ (how much future to protect) is usually 1.0 early and
relaxes as the series state clarifies. Making that tradeoff explicit
— spend now or hold — is the coach-facing output that matters.

## What's next

- Sequential draft-order modeling (real pick/ban phases) once
  per-phase samples support it.
- Patch-weighted strengths and lane-matchup terms with shrinkage
  strong enough to stay honest.
- Junie-assisted test expansion for edge series states.

## Built with

Python, JavaScript, GRID dataset (aggregates), Junie (JetBrains AI),
IntelliJ IDEA.

## Try it out / judge test instructions

1. Open `web/index.html` from the repository (single file, works
   offline — no server, no install).
2. Defaults load Cloud9 Kia vs T1, Bo5: the headline should read
   51.9% series win probability, planning edge +0.002.
3. Set the score to 1–1 and add ~20 champions to the Fearless pool:
   re-plan and watch the trajectory, spend/hold calls, and collapse
   warnings update.
4. Reset the score to 0–0, clear the Fearless pool, and switch to
   Los Ratones vs Gen.G Esports (Bo5): at this fresh state all five
   Los Ratones players are flagged "At risk" in the comfort-pool
   collapse table (comfort left 2–4 vs 4.09 expected games).
5. Model formulas and boundaries: `docs/MODEL.md`. Tests:
   `engine/test_engine.py` (47 tests), `engine/test_parity.py`,
   `web/smoke_test.js`.

## JetBrains tools — how they were used (Stage One evidence)

- **Junie**: coding tasks executed by the Junie CLI agent on this
  repository (data validation, UI components); task specs and session
  outputs are retained under `evidence/junie-run-*/`.
- **IntelliJ IDEA 2026.3.2**: project formatted with IDEA's formatter
  (project code style in `.idea/codeStyles/`); full-project inspect
  run committed at `evidence/inspect-01/` (93 warnings, 0 errors,
  each assessed in `SUMMARY.md`). `.idea/` ships with the repo.
- Workflow note: IDEA format → parity re-check → inspect was the
  loop after every engine change.

## Bonus: AI-workflow story

The build ran as a two-agent loop: a planning agent owned the model
spec, tests, and parity gates, while Junie executed bounded coding
tasks against written specs (e.g. "implement
`data/validate_aggregates.py`, stdlib only, done when it prints
VALIDATION OK"). Every Junie artifact had to pass the same gates as
hand-written code — 47 engine tests, Python↔JS parity, DOM smoke
test — before it counted. The interesting failures were instructive:
an early evidence run was reported complete before its artifacts
existed on disk, which became a permanent rule — completion is
claimed only from on-disk artifacts, triple-checked. That rule, plus
parity testing, is what kept AI-written code honest at hackathon
speed.
