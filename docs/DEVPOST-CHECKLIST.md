# Devpost submission-day checklist — Fearless Ledger

Deadline: **2027-01-12 12:00 PT** (Beijing 2027-01-13 03:00).
Submit by **2027-01-10 PT**, from the main chat. Source text:
`docs/SUBMISSION.md`. Account: Devpost `hanwg666` (Google login
vigohan95@gmail.com). Category 2.

## Pre-submit verification (run all, in order)

1. `nice -n 15 python3 engine/test_engine.py` → `ALL TESTS PASS`
   (47 checks, incl. Junie run #3 boundary tests).
2. `nice -n 15 python3 engine/test_parity.py` → `PARITY OK`.
3. `nice -n 15 python3 data/validate_aggregates.py` →
   `VALIDATION OK` (Junie run #1 artifact).
4. `nice -n 15 python3 web/build_web.py` then
   `nice -n 15 node web/smoke_test.js` → `SMOKE OK`.
5. Open `web/index.html` in the browser: headline 51.9%, trajectory,
   5 game cards, advice, curve, risk table all render; 1–1 +
   20-champion pool re-plan works; Los Ratones vs Gen.G Esports at
   fresh state (Bo5, 0–0, empty pool) shows five "At risk" rows.
6. GitHub repo public, latest push matches `docs/PUSH-MANIFEST.md`,
   `.idea/` present, no raw Junie captures (check
   `evidence/junie-run-*/` contains only TASK.md +
   SESSION-SUMMARY.md).
7. Video MP4 uploaded (YouTube), link plays, subtitles legible,
   runtime ~1:52.

## Field-by-field paste map

| Devpost field | Content |
|---|---|
| Project name | Fearless Ledger — series draft planning for Fearless play |
| Elevator pitch | SUBMISSION.md "Tagline" |
| About the project | SUBMISSION.md sections Inspiration → What's next, in order |
| Built with | Python, JavaScript, GRID dataset, Junie, IntelliJ IDEA |
| Try it out | GitHub repo URL (primary); note "open web/index.html — single file, works offline" |
| Video | YouTube URL |
| Image gallery | video/shots/shot-03.png (headline+trajectory), shot-04.png (game cards), shot-08.png (collapse risk) |
| Judge test instructions (wherever the form asks) | SUBMISSION.md "Try it out / judge test instructions" verbatim — point at the repo + `web/index.html`, never at a field judges cannot reach |
| JetBrains-tools evidence (Additional info / category questions) | SUBMISSION.md "JetBrains tools — how they were used" |
| Bonus AI-workflow story (if the form has the field) | SUBMISSION.md "Bonus: AI-workflow story" |

## Pitfalls (learned from Codegeist)

- Test instructions must point at the field judges actually open;
  after pasting, re-read the saved form and confirm every pointer.
- Long URLs: Try-it-out fields can truncate; the repo URL is short,
  the offline-file instruction goes in the text field, not a URL
  field.
- Eligibility declarations and rules acceptance are Vigo's own
  clicks (confirm with him in the main chat at submit time).
- After submitting, verify the project page shows SUBMITTED and
  open it logged-out to confirm video, gallery, and links render.
- Participant-code trial (AI Ultimate) is unrelated to submission;
  redeem whenever the code email lands (~2026-12-28 estimate).
