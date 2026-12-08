#!/usr/bin/env bash
# Downloads a reference video (a short you want to copy the pacing or caption style of)
# into references/. Only download videos you have the right to use as a reference.
# Usage: bash grab-reference.sh <url> [<url> ...]
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p references
python3 -m yt_dlp -f "mp4/best" -o "references/%(title).60s.%(ext)s" "$@"
