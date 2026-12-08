#!/usr/bin/env bash
# Installs ffmpeg, Whisper (faster-whisper) and yt-dlp, then makes the "My Edits" folder.
# Mac (Homebrew) or Debian/Ubuntu. Run once: bash setup.sh
set -euo pipefail

if ! command -v ffmpeg >/dev/null; then
  if command -v brew >/dev/null; then brew install ffmpeg
  elif command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y ffmpeg
  else echo "Install ffmpeg from https://ffmpeg.org/download.html, then run this again."; exit 1; fi
fi
python3 -m pip install --user --upgrade faster-whisper yt-dlp opencv-python-headless

HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "My Edits/raw footage" "My Edits/references" "My Edits/exports"
cp "$HERE/edit.py" "$HERE/facetrack.py" "$HERE/grab-reference.sh" "$HERE/CLAUDE.md" "My Edits/"
echo
echo "Ready. Check:"
echo "  ffmpeg  $(ffmpeg -version | head -1 | cut -d' ' -f3)  cuts your timeline"
echo "  whisper $(python3 -c 'import faster_whisper; print(faster_whisper.__version__)')  writes captions"
echo "  yt-dlp  $(python3 -m yt_dlp --version)  grabs references"
echo "Next: drop clips into 'My Edits/raw footage', open Claude Code in 'My Edits' and ask:"
echo "  cut the silences, add captions, export 9:16"
