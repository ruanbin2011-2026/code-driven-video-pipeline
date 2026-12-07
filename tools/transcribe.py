#!/usr/bin/env python3
"""Transcribe Chinese narration with WhisperX word-level timing -> SRT (UTF-8 BOM).

Pipeline position: narration audio in, sentence/word-timed SRT out; the SRT
then drives a Remotion timeline where text appears sentence by sentence.

Key settings (learned the hard way, kept as defaults):
  - Chinese alignment model: jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn
    (WhisperX built-in aligners cover EN/FR/DE/ES/IT only).
  - --highlight_words True so word timings are visible in the SRT.
  - NLTK punkt_tab must exist or alignment dies with LookupError AFTER
    transcription succeeded. We never call nltk.download (blocked in some
    environments); fetch the zip directly and set NLTK_DATA — see README.
  - Output SRT is rewritten as UTF-8 with BOM (utf-8-sig): some hardware
    players (e.g. OPPO UDP-205) read BOM-less UTF-8 as garbled text.
  - WhisperX may hang on shutdown after writing the SRT (non-daemon
    threads). If the SRT is complete, killing the process is safe.
"""
import argparse
import os
import pathlib
import subprocess
import sys

ALIGN_MODEL_ZH = "jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn"
MODEL_TIERS = {
    # name: (params, disk, note)
    "tiny": ("~39M", "~75MB", "fastest rough draft"),
    "base": ("~74M", "~145MB", "fast draft"),
    "small": ("~244M", "~466MB", "CPU default: accuracy/speed balance"),
    "medium": ("~769M", "~1.5GB", "slower, more RAM"),
    "large-v3": ("~1550M", "~3GB", "GPU recommended"),
}


def ensure_bom(srt_path: pathlib.Path) -> None:
    """Rewrite an SRT as UTF-8 with BOM and verify the EF BB BF prefix."""
    text = srt_path.read_text(encoding="utf-8")
    srt_path.write_text(text, encoding="utf-8-sig")
    head = srt_path.read_bytes()[:3]
    assert head == b"\xef\xbb\xbf", f"BOM missing in {srt_path}: {head!r}"


def check_nltk() -> None:
    """Fail fast if punkt_tab is missing (alignment would fail late)."""
    try:
        from nltk.data import load as nltk_load
        nltk_load("tokenizers/punkt_tab/english.pickle")
    except Exception as e:
        lines = [
            "NLTK punkt_tab not found (%s). Fix:" % e,
            "  mkdir -p ~/.cache/nltk_data/tokenizers",
            "  cd ~/.cache/nltk_data/tokenizers",
            "  curl -sSL -o punkt_tab.zip https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/tokenizers/punkt_tab.zip",
            "  unzip -o -q punkt_tab.zip && chmod -R go-w ~/.cache/nltk_data",
            "  export NLTK_DATA=$HOME/.cache/nltk_data",
        ]
        sys.exit(chr(10).join(lines))


def main():
    ap = argparse.ArgumentParser(description="WhisperX Chinese narration -> BOM SRT")
    ap.add_argument("audio", help="narration audio file (wav/mp3)")
    ap.add_argument("--model", default="small", choices=list(MODEL_TIERS),
                    help="Whisper model tier (default: small)")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    ap.add_argument("--out-dir", default="subtitles")
    ap.add_argument("--diarize", action="store_true",
                    help="speaker diarization (needs HF_TOKEN env + pyannote agreement)")
    args = ap.parse_args()

    check_nltk()
    os.makedirs(args.out_dir, exist_ok=True)
    compute = "int8" if args.device == "cpu" else "float16"
    batch = "4" if args.device == "cpu" else "16"
    cmd = [
        "whisperx", args.audio,
        "--model", args.model,
        "--language", args.language,
        "--device", args.device,
        "--compute_type", compute,
        "--batch_size", batch,
        "--align_model", ALIGN_MODEL_ZH,
        "--highlight_words", "True",
        "--output_format", "srt",
        "--output_dir", args.out_dir,
    ]
    if args.diarize:
        token = os.environ.get("HF_TOKEN")
        if not token:
            sys.exit("--diarize needs HF_TOKEN env var (Hugging Face read token)")
        cmd += ["--diarize", "--hf_token", token]
    print("Running:", " ".join(c if c != os.environ.get("HF_TOKEN") else "<HF_TOKEN>" for c in cmd))
    subprocess.run(cmd, check=True)

    stem = pathlib.Path(args.audio).stem
    srt = pathlib.Path(args.out_dir) / f"{stem}.srt"
    if not srt.exists():
        sys.exit(f"expected SRT not found: {srt}")
    ensure_bom(srt)
    print(f"Done: {srt} (UTF-8 BOM verified)")


if __name__ == "__main__":
    main()
