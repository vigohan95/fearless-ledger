# Screenshot capture list (for the cloud browser)

Open `web/index.html` (1920×1080 viewport, zoom 100%). Save each
shot as `video/shots/shot-XX.png`. Verify on-screen numbers match
the narration before saving.

| File | State / scroll position |
|---|---|
| shot-01.png | Top of page: hero + stat strip visible |
| shot-02.png | Hero stat strip + controls panel |
| shot-03.png | Default plan (Cloud9 Kia vs T1, Bo5): headline 51.9% + trajectory chart |
| shot-04.png | Game cards G1–G3 (Ashe G1, Varus G2 visible) |
| shot-05.png | Pick advice tables + ban targets |
| shot-06.png | Opportunity-cost curve section |
| shot-07.png | Score set to 1–1, ~20 champions clicked into the Fearless pool, re-planned: controls + headline |
| shot-08.png | Los Ratones vs Gen.G Esports plan at fresh state (Bo5, 0–0, empty Fearless pool): collapse-risk table with depth bars and five Los Ratones "At risk" rows |
| shot-09.png | Footer model boundaries |
| shot-10.png | Hero again (same as shot-01 is fine) |

Then: `nice -n 15 python3 video/build_video.py` assembles
`video/fearless-ledger-demo.mp4` (~1:52) with narration and
burned-in subtitles.
