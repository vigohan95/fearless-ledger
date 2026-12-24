# Demo video script — Fearless Ledger (2–3 min)

Format: screen recording of `web/index.html` + English TTS narration
+ burned-in subtitles. No live voice. Target 150 s.

| # | Time | On screen | Narration |
|---|------|-----------|-----------|
| 1 | 0:00–0:12 | Hero + stat strip | "In Fearless, every champion you pick is gone for the rest of the series. Fearless Ledger prices that cost — before you spend it." |
| 2 | 0:12–0:28 | Stat strip close-up; scroll to controls | "Built on the official GRID dataset: 1,697 games. The data proves the premise — first-ever picks climb from 4 percent in game 1 to 30 percent by game 5. Pools run out." |
| 3 | 0:28–0:48 | Plan C9 vs T1 Bo5; headline + trajectory | "Pick two teams and plan the whole series. Cloud9 versus T1: 51.9 percent series win probability — against 51.8 for single-game greedy. The bars are each game's win chance; the line is the series probability from that game onward." |
| 4 | 0:48–1:08 | Game cards G1–G5 | "Every game is drafted by both teams inside the search. Game 1 spends Ashe; Varus is held to game 2. Each card shows bans, picks, draft value, and the planning intensity the search chose." |
| 5 | 1:08–1:32 | Advice tables | "For the next game, every candidate is priced: value now, future loss, net. Spend now — or hold. Ban targets are ranked by series value, not single-game strength." |
| 6 | 1:32–1:50 | Opportunity-cost curve | "The curve shows what a comfort pick is worth if spent in each remaining game. When it peaks late, you hold it — the model prices scarcity from the measured comfort-decay curve." |
| 7 | 1:50–2:08 | Mid-series: set 1–1, fill pool, re-plan | "Mid-series, update the score and the Fearless pool, and re-plan in under a second. The advice tightens as pools empty." |
| 8 | 2:08–2:26 | Collapse risk table, Los Ratones vs Gen.G Esports at fresh state (Bo5, 0–0, empty Fearless pool) | "And the warning coaches actually need: whose comfort pool collapses, and in which game — flagged before it happens, not after." |
| 9 | 2:26–2:42 | Footer boundaries + repo files | "Every number is reproducible from published aggregates; the model boundaries are stated in the app. Built with Junie and IntelliJ IDEA — evidence in the repo." |
| 10 | 2:42–2:50 | Hero again | "Fearless Ledger. Spend picks like assets, not habits." |

## Production notes

- Record at 1920×1080, browser zoom 110%, dark UI as-is.
- Pre-stage states: (a) default C9 vs T1 Bo5; (b) 1–1 with 20 pool
  champions pre-clicked; (c) Los Ratones vs Gen.G Esports at fresh
  state (Bo5, 0–0, empty Fearless pool) for the collapse shot — no
  staged pool needed. Verify headline numbers on screen match
  narration before recording (51.9% / +0.002 edge; five Los Ratones
  "At risk" rows present in the collapse table).
- TTS: English, neutral pace ~150 wpm; subtitles from narration text
  verbatim.
- Export MP4 (H.264), upload unlisted/public per Devpost rules;
  embed link in submission.
