#!/usr/bin/env python3
"""Assemble the Fearless Ledger demo video.

Inputs:
  shots/shot-XX.png      real browser screenshots (see shots/README.md)
  narration/shot-XX.mp3  TTS narration per shot (already generated)

Output: fearless-ledger-demo.mp4 (1920x1080, H.264 + AAC, burned-in
subtitles from the narration text below).

Run: nice -n 15 python3 video/build_video.py
     nice -n 15 python3 video/build_video.py --dry-run
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAP = 0.6  # seconds of silence after each shot's narration

SHOTS = [
    "In Fearless, every champion you pick is gone for the rest of "
    "the series. Fearless Ledger prices that cost — before you "
    "spend it.",
    "Built on the official GRID dataset: 1,697 games. The data "
    "proves the premise — first-ever picks climb from 4 percent in "
    "game 1 to 30 percent by game 5. Pools run out.",
    "Pick two teams and plan the whole series. Cloud9 versus T1: "
    "51.9 percent series win probability — against 51.8 for "
    "single-game greedy. The bars are each game's win chance; the "
    "line is the series probability from that game onward.",
    "Every game is drafted by both teams inside the search. Game 1 "
    "spends Ashe; Varus is held to game 2. Each card shows bans, "
    "picks, draft value, and the planning intensity the search "
    "chose.",
    "For the next game, every candidate is priced: value now, "
    "future loss, net. Spend now — or hold. Ban targets are ranked "
    "by series value, not single-game strength.",
    "The curve shows what a comfort pick is worth if spent in each "
    "remaining game. When it peaks late, you hold it — the model "
    "prices scarcity from the measured comfort-decay curve.",
    "Mid-series, update the score and the Fearless pool, and "
    "re-plan in under a second. The advice tightens as pools empty.",
    "And the warning coaches actually need: whose comfort pool "
    "collapses, and in which game — flagged before it happens, "
    "not after.",
    "Every number is reproducible from published aggregates; the "
    "model boundaries are stated in the app. Built with Junie and "
    "IntelliJ IDEA — evidence in the repo.",
    "Fearless Ledger. Spend picks like assets, not habits.",
]


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    dry = "--dry-run" in sys.argv
    missing = []
    plan = []
    t = 0.0
    for i, text in enumerate(SHOTS, 1):
        img = HERE / "shots" / f"shot-{i:02d}.png"
        aud = HERE / "narration" / f"shot-{i:02d}.mp3"
        if not img.exists():
            missing.append(str(img))
        if not aud.exists():
            missing.append(str(aud))
            continue
        d = duration(aud)
        plan.append((i, img, aud, t, d, text))
        t += d + GAP
    print(f"total runtime ~{t:.1f}s across {len(plan)} shots")
    if missing:
        print("MISSING INPUTS:")
        for m in missing:
            print(" ", m)
        if not dry:
            sys.exit(1)
    if dry:
        for i, img, aud, start, d, _ in plan:
            print(f"shot {i:02d}: start {start:6.2f}s len {d:5.2f}s "
                  f"img={'ok' if img.exists() else 'MISSING'}")
        return

    # Subtitles
    srt = HERE / "subtitles.srt"
    with srt.open("w") as f:
        for i, _, _, start, d, text in plan:
            f.write(f"{i}\n{srt_time(start)} --> "
                    f"{srt_time(start + d)}\n{text}\n\n")

    # Per-shot segments: still image, slow zoom, narration + gap.
    segs = []
    for i, img, aud, start, d, _ in plan:
        seg = HERE / f"seg-{i:02d}.mp4"
        total = d + GAP
        frames = int(total * 30)
        vf = (
            "scale=1920:1080:force_original_aspect_ratio=increase,"
            "crop=1920:1080,"
            f"zoompan=z='min(zoom+0.00025,1.025)':d={frames}:"
            "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            "s=1920x1080:fps=30,format=yuv420p"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i",
             str(img), "-i", str(aud), "-vf", vf,
             "-af", f"apad=pad_dur={GAP}", "-t", f"{total:.3f}",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-b:a", "160k", str(seg)], check=True)
        segs.append(seg)

    concat = HERE / "concat.txt"
    concat.write_text("".join(f"file '{s.name}'\n" for s in segs))
    out = HERE / "fearless-ledger-demo.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(concat), "-vf",
         "subtitles=subtitles.srt:force_style='FontSize=18,"
         "PrimaryColour=&HFFFFFF,OutlineColour=&H80000000,"
         "BorderStyle=1,Outline=2,Alignment=2,MarginV=36'",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-c:a", "copy", str(out)], cwd=HERE, check=True)
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
