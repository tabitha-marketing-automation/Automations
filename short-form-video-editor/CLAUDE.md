# My Edits: short-form video editing

This folder turns raw talking-head footage into captioned 9:16 shorts.

- `raw footage/`: the clips for the next video. They are joined in name order (clip_01, clip_02...).
- `references/`: videos to copy pacing or caption style from. Fill with `bash grab-reference.sh <url>`.
- `exports/`: finished videos, plus the captions (.ass) and transcript (.txt).

## When asked to "cut the silences, add captions, export 9:16" (or similar)
1. Check `raw footage/` has clips. If empty, say so and stop.
2. Run: `python3 edit.py --project . --keywords "<keywords>"`
   - Keywords: 3 to 6 words worth highlighting (tool names, numbers, the hook). Ask the user or pick them from the topic.
   - Too much cut, words clipped: add `--min-silence 0.7` or `--pad 0.15`.
   - Pauses left in: add `--noise -28`.
   - Non-English: add `--language <code>`.
   - The crop follows the speaker's face. If it picks the wrong face or drifts, add `--no-track` for a centre crop.
3. Read the transcript in `exports/` and report the before/after length and any likely mis-heard words.
   To fix a word, correct it in `exports/short-<time>.words.json` and re-run with
   `--words "exports/short-<time>.words.json"` (same clips, same silence settings, so timings still match).

Do not delete anything in `raw footage/`.
