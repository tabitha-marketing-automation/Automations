#!/usr/bin/env python3
"""Turn raw talking-head footage into a captioned 9:16 short.

Steps, in order:
  1. Join every clip in "raw footage" (sorted by name).
  2. Cut the silences (ffmpeg silencedetect).
  3. Transcribe the cut video with Whisper, word by word.
  4. Write bold 1-3 word captions, with keywords in an accent colour.
  5. Crop to 9:16 (1080x1920) following your face, burn the captions in,
     export to "exports".

Usage:
  python3 edit.py                       # uses ./My Edits
  python3 edit.py --project "My Edits" --keywords "ffmpeg,claude"
  python3 edit.py --words words.json    # skip Whisper, use your own word timings
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facetrack  # noqa: E402

VIDEO_EXT = {".mov", ".mp4", ".m4v", ".mkv", ".webm"}


def run(cmd, capture=False):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"Command failed: {' '.join(map(str, cmd))}\n{res.stderr[-2000:]}")
    return res.stderr if capture else None


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True).stdout.strip()
    return float(out)


# ---------- 1. join clips ----------
def join_clips(clips, out, tmp, track=True):
    """Reframe each clip to 9:16 (following the face if track is on), re-encode
    to the same format, then concat. Handles phone clips with different sizes/rotations."""
    parts = []
    for i, clip in enumerate(clips):
        part = tmp / f"part{i:03d}.mp4"
        if track:
            vf, msg = facetrack.tracked_filter(clip, tmp / f"track{i:03d}.txt", duration(clip))
        else:
            vf, msg = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", "centre crop"
        print(f"    {clip.name}: {msg}")
        run(["ffmpeg", "-y", "-v", "error", "-i", str(clip),
             "-vf", f"{vf},fps=30,setsar=1",
             "-ar", "48000", "-ac", "2",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac",
             str(part)])
        parts.append(part)
    if len(parts) == 1:
        shutil.copy(parts[0], out)
        return
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-c", "copy", str(out)])


# ---------- 2. cut silences ----------
def find_speech(path, noise_db, min_silence, pad):
    log = run(["ffmpeg", "-v", "info", "-i", str(path), "-af",
               f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"],
              capture=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    total = duration(path)
    if len(ends) < len(starts):  # silence runs to the end of the file
        ends.append(total)
    keep, cursor = [], 0.0
    for s, e in zip(starts, ends):
        if s - cursor > 0.05:
            keep.append((max(0.0, cursor - pad), min(total, s + pad)))
        cursor = e
    if total - cursor > 0.05:
        keep.append((max(0.0, cursor - pad), total))
    # merge segments that overlap after padding
    merged = []
    for a, b in keep:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged, total


def cut_silences(src, out, segments):
    sel = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in segments)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src),
         "-vf", f"select='{sel}',setpts=N/FRAME_RATE/TB",
         "-af", f"aselect='{sel}',asetpts=N/SR/TB",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac",
         str(out)])


# ---------- 3. transcribe ----------
def transcribe(path, model_name, language):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Whisper is not installed. Run setup.sh, or pass --words words.json.")
    model = WhisperModel(model_name, device="auto", compute_type="int8")
    segments, _ = model.transcribe(str(path), word_timestamps=True,
                                   language=language, vad_filter=True)
    words = []
    for seg in segments:
        for w in seg.words or []:
            words.append({"word": w.word.strip(), "start": w.start, "end": w.end})
    return words


# ---------- 4. captions ----------
def ass_time(t):
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def chunk_words(words, max_words=3, max_chars=18):
    """Group words into short caption chunks; break on punctuation."""
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        text = " ".join(x["word"] for x in cur)
        if (len(cur) >= max_words or len(text) >= max_chars
                or re.search(r"[.,!?;:]$", w["word"])):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def write_ass(words, out, keywords, font, accent_hex):
    # ASS colours are &HBBGGRR
    r, g, b = accent_hex[0:2], accent_hex[2:4], accent_hex[4:6]
    accent = f"&H00{b}{g}{r}".upper()
    kw = {k.strip().lower() for k in keywords if k.strip()}
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{font},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,3,2,60,60,620,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    chunks = chunk_words(words)
    for i, ch in enumerate(chunks):
        start = ch[0]["start"]
        # hold each caption until the next one starts (no flicker), max +0.6s
        end = ch[-1]["end"]
        if i + 1 < len(chunks):
            end = min(chunks[i + 1][0]["start"], end + 0.6)
        parts = []
        for w in ch:
            bare = re.sub(r"[^\w'$%-]", "", w["word"]).lower()
            word = w["word"].replace("{", "").replace("}", "")
            if bare in kw:
                parts.append(f"{{\\c{accent}}}{word}{{\\c&H00FFFFFF&}}")
            else:
                parts.append(word)
        # little pop-in: start at 85% and grow to 100% in 80ms
        text = "{\\fscx85\\fscy85\\t(0,80,\\fscx100\\fscy100)}" + " ".join(parts)
        lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Caption,,0,0,0,,{text}")
    out.write_text(header + "\n".join(lines) + "\n")
    return len(lines)


# ---------- 5. export ----------
def export(src, ass, out):
    # Escape for the ffmpeg filter graph
    ass_arg = str(ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src),
         "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass='{ass_arg}'",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default="My Edits", help="folder holding 'raw footage'")
    p.add_argument("--keywords", default="", help="comma-separated words to colour")
    p.add_argument("--noise", type=float, default=-32, help="silence threshold in dB")
    p.add_argument("--min-silence", type=float, default=0.45, help="shortest pause to cut, seconds")
    p.add_argument("--pad", type=float, default=0.08, help="seconds kept either side of speech")
    p.add_argument("--model", default="small", help="Whisper model: tiny, base, small, medium")
    p.add_argument("--language", default=None, help="e.g. en; default auto-detect")
    p.add_argument("--font", default="Arial Black")
    p.add_argument("--accent", default="5EEAD4", help="keyword colour, hex RRGGBB")
    p.add_argument("--words", help="JSON list of {word,start,end} for the CUT video; skips Whisper")
    p.add_argument("--no-captions", action="store_true")
    p.add_argument("--no-track", action="store_true", help="centre crop instead of following the face")
    a = p.parse_args()

    project = Path(a.project)
    raw = project / "raw footage"
    exports = project / "exports"
    exports.mkdir(parents=True, exist_ok=True)
    clips = sorted(f for f in raw.glob("*") if f.suffix.lower() in VIDEO_EXT)
    if not clips:
        sys.exit(f"No clips in '{raw}'. Drop .mov/.mp4 files there first.")

    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    final = exports / f"short-{stamp}.mp4"
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        joined, cut = tmp / "joined.mp4", tmp / "cut.mp4"
        print(f"1/5 Joining {len(clips)} clip(s), reframing to 9:16")
        join_clips(clips, joined, tmp, track=not a.no_track)

        print("2/5 Cutting silences")
        segs, before = find_speech(joined, a.noise, a.min_silence, a.pad)
        if not segs:
            sys.exit("Only silence found. Try a lower --noise, e.g. -40.")
        cut_silences(joined, cut, segs)
        after = duration(cut)
        print(f"    {before:.1f}s -> {after:.1f}s ({before - after:.1f}s of silence removed)")

        ass = tmp / "captions.ass"
        if a.no_captions:
            ass.write_text("[Script Info]\nScriptType: v4.00+\n")
        else:
            print("3/5 Transcribing" + (" (from --words)" if a.words else f" with Whisper '{a.model}'"))
            words = json.loads(Path(a.words).read_text()) if a.words else transcribe(cut, a.model, a.language)
            print("4/5 Writing captions")
            n = write_ass(words, ass, a.keywords.split(","), a.font, a.accent)
            shutil.copy(ass, exports / f"short-{stamp}.ass")
            (exports / f"short-{stamp}.txt").write_text(" ".join(w["word"] for w in words) + "\n")
            (exports / f"short-{stamp}.words.json").write_text(json.dumps(words, indent=1))
            print(f"    {n} captions")

        print("5/5 Exporting 9:16")
        export(cut, ass, final)
    print(f"Done: {final}")


if __name__ == "__main__":
    main()
