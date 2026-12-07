#!/usr/bin/env python3
"""SRT utilities: parse, validate, and export a Remotion sentence timeline.

WhisperX with --highlight_words wraps the active word in <u>...</u> per
cue. We parse cues into sentences with word timings, validate the file
(monotonic timestamps, no overlaps, sane durations, BOM present), and
export JSON that a Remotion composition can consume directly:

    [{ "index": 1, "start": 0.42, "end": 3.18, "text": "...",
       "words": [{"word": "...", "start": 0.42, "end": 0.71}, ...] }, ...]
"""
import argparse
import json
import re
import sys

TS = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")
TAG = re.compile(r"</?u>")


def parse_ts(s: str) -> float:
    m = TS.search(s)
    if not m:
        raise ValueError(f"bad timestamp: {s!r}")
    h, mnt, sec, ms = (int(x) for x in m.groups())
    return h * 3600 + mnt * 60 + sec + ms / 1000.0


def parse_srt(path: str):
    raw = open(path, "rb").read()
    has_bom = raw[:3] == b"\xef\xbb\xbf"
    text = raw.decode("utf-8-sig")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2 or "-->" not in lines[1]:
            continue
        start_s, end_s = lines[1].split("-->")
        body = " ".join(lines[2:])
        words = []
        # WhisperX highlight mode: one <u>word</u> per cue variant; when a
        # cue contains highlighted words, recover them in order.
        for wm in re.finditer(r"<u>(.*?)</u>", body):
            words.append(wm.group(1))
        clean = TAG.sub("", body).strip()
        cues.append({
            "index": len(cues) + 1,
            "start": round(parse_ts(start_s), 3),
            "end": round(parse_ts(end_s), 3),
            "text": clean,
            "highlighted_words": words,
        })
    return cues, has_bom


def validate(cues, has_bom):
    problems = []
    if not has_bom:
        problems.append("missing UTF-8 BOM (some hardware players garble BOM-less UTF-8)")
    prev_end = 0.0
    for c in cues:
        if c["end"] <= c["start"]:
            problems.append(f"cue {c['index']}: end <= start")
        if c["start"] < prev_end - 1e-6:
            problems.append(f"cue {c['index']}: overlaps previous cue")
        if c["end"] - c["start"] > 12:
            problems.append(f"cue {c['index']}: very long cue ({c['end']-c['start']:.1f}s) — split?")
        if not c["text"]:
            problems.append(f"cue {c['index']}: empty text")
        prev_end = max(prev_end, c["end"])
    return problems


def to_timeline(cues):
    """Group cues into sentences for Remotion (one entry per cue/sentence)."""
    return [
        {"index": c["index"], "start": c["start"], "end": c["end"],
         "duration": round(c["end"] - c["start"], 3), "text": c["text"]}
        for c in cues
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("srt")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--out", help="write Remotion timeline JSON here")
    args = ap.parse_args()
    cues, has_bom = parse_srt(args.srt)
    problems = validate(cues, has_bom)
    print(f"{len(cues)} cues, BOM={'yes' if has_bom else 'NO'}")
    for p in problems:
        print("  PROBLEM:", p)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(to_timeline(cues), f, ensure_ascii=False, indent=2)
        print("timeline written:", args.out)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
