# Code-Driven Text-Video Pipeline 🎬

Academic-report-style videos built entirely in code: narration-synced
titles, sentence-by-sentence reveals, and a real visual layer for every
sentence. Text leads the timeline; visuals support it.

代码化文字视频管线：旁白驱动时间轴，标题逐句出现，每句配真实视觉层（照片、地图、画作、示意图——绝不用 AI 生成的场景）。

## Pipeline / 管线

```
narration.wav
   │  tools/transcribe.py   (WhisperX, word-level alignment, zh model)
   ▼
subtitles/narration.srt     (UTF-8 BOM, word timings)
   │  tools/srt_utils.py    (validate + export timeline JSON)
   ▼
timeline.json               (sentences with start/end)
   │  Remotion              (React timeline composition)
   ▼
video.mp4                   (1080p, platform exports via FFmpeg)
```

## Components

- **`tools/transcribe.py`** — WhisperX wrapper for Chinese narration:
  verified zh alignment model (`jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn`),
  `--highlight_words` for word timings, model tiers from `tiny` to
  `large-v3`, and a hard guarantee that the output SRT carries a UTF-8
  BOM (hardware players such as the OPPO UDP-205 garble BOM-less UTF-8).
- **`tools/srt_utils.py`** — SRT parser/validator (monotonic timestamps,
  overlap and duration checks, BOM check) and exporter to a Remotion
  sentence-timeline JSON.
- **`examples/SubtitleScene.example.tsx`** — Remotion scene: each
  sentence enters with a 0.45s cubic ease-out rise, timed exactly to the
  narration. Paper-layout aesthetic: big serif titles, generous margins,
  restrained palette.

## Motion principles / 动效原则

- Text appears sentence by sentence, locked to the narration — never ahead of it
- Ease-out entrances with slight stagger; no bounce, no gimmicks (academic tone)
- Every sentence gets a visual layer: real photos, maps, artworks, diagrams
- Proofread names/dates/terms in the transcript before rendering — a wrong
  word sits on screen for the whole sentence

## Quick start

```bash
pip install -r requirements.txt
# one-time: NLTK punkt_tab (alignment fails without it)
mkdir -p ~/.cache/nltk_data/tokenizers && cd ~/.cache/nltk_data/tokenizers
curl -sSL -o punkt_tab.zip https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/tokenizers/punkt_tab.zip
unzip -o -q punkt_tab.zip && chmod -R go-w ~/.cache/nltk_data
export NLTK_DATA=$HOME/.cache/nltk_data

python3 tools/transcribe.py narration.wav --model small
python3 tools/srt_utils.py subtitles/narration.srt --out timeline.json
# then render with Remotion (Node): npx remotion render ...
```

## Notes from production

- WhisperX may hang on shutdown after the SRT is written (stuck non-daemon
  threads). If the SRT is complete, killing the process is safe.
- CPU runs: `--device cpu --compute_type int8 --batch_size 4` (default here).
  `small` balances accuracy and speed; `large-v3` wants a GPU.
- Diarization (`--diarize`) needs a Hugging Face read token in `HF_TOKEN`
  and acceptance of the pyannote speaker-diarization agreement.
- Transcripts are never silently edited: doubtful lines are flagged for
  the speaker's own ear before composing.

## License

MIT. Built by [Bin Ruan](https://github.com/ruanbin2011-2026) for a
series of art-history and cultural-memory video essays.
