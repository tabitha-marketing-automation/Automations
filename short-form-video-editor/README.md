# Short-form video editor

Turns raw talking-head clips into a captioned 9:16 short, with the crop following your face, with one prompt in Claude Code, for founders and marketers who film their own content.

> Personal project, tested with generated clips (synthetic voice, test pattern). It has not been run on a real creator's footage yet.

## The problem
Editing a 40-second talking-head video by hand means cutting every pause, typing captions word by word and reframing for vertical. That is 30 to 60 minutes per video, which is why most founders stop posting.

## What it does
1. Joins every clip in `raw footage/`, in name order.
2. Cuts the silences between sentences.
3. Transcribes the cut video word by word with Whisper.
4. Writes bold 1 to 3 word captions with a small pop-in, and colours keywords you choose.
5. Reframes to 9:16 (1080x1920) with a crop that follows your face, burns the captions in and exports to `exports/`.

## Tools
| Tool | Why |
| --- | --- |
| ffmpeg | Free. Finds and cuts the silences, crops to 9:16, burns in the captions |
| OpenCV (headless) | Free. Finds your face 5 times a second so the vertical crop follows you. Its face model ships with it, nothing to download |
| Whisper (faster-whisper) | Free, runs on your own computer. Word-level timings so captions land on the beat |
| yt-dlp | Free. Saves reference videos into `references/` so you can match their pacing and caption style |
| Claude Code | Runs the steps from a plain-English prompt and checks the transcript for mis-heard words |

## How it works
```
My Edits/
  raw footage/   clip_01.mov, clip_02.mov ...   (you drop clips here)
  references/    videos to copy the style of    (grab-reference.sh)
  exports/       short-<time>.mp4 + captions, transcript, word timings
  edit.py        the pipeline
  facetrack.py   face tracking for the 9:16 crop
  CLAUDE.md      tells Claude Code what "cut the silences, add captions, export 9:16" means
```
Key rules:
- A pause is cut when it is quieter than -32 dB for 0.45 s or longer. 0.08 s is kept either side so words are not clipped.
- Silences are cut **before** transcribing, so caption timings match the final video.
- Captions break after 3 words, 18 characters or any punctuation, and each stays on screen until the next one starts.
- Face tracking: the camera holds still while your face is within 12% of the centre. Once you move further, it glides over (easing in and out) until you are centred again, then holds. One-off false detections are ignored. If no face is found, or the clip is already vertical, it uses a centre crop.
- Keywords are coloured teal (`#5EEAD4`, change with `--accent`).

## Results or test results
| Test | Result |
| --- | --- |
| 2 landscape clips, 9.7 s with long pauses (synthetic voice) | 5.4 s after cutting, 4.3 s of silence removed |
| Output format | 1080x1920 H.264 + AAC, plays on phones |
| Captions (from a hand-written word timing file) | 6 captions, keywords "ffmpeg" and "Claude" in teal. See `test-output.mp4` |
| Face tracking: "face" walks across a 16:9 frame (1000 px in 1.5 s) | Stays in the 9:16 frame the whole time (furthest 70% from the left), recentres to 51% within 0.5 s of stopping, still while it stands still |
| Face tracking with OpenCV's real face detector | Not tested here, for the same reason as Whisper. The test used the box's position in place of the detector. Without OpenCV it falls back to a centre crop and says so |
| Whisper transcription | Not tested here: the test machine could not install it. Runs on a normal Mac or PC after `setup.sh` |

## How to use it
1. Install Python 3 (and Homebrew on a Mac).
2. In the folder where you keep your videos, run `bash /path/to/short-form-video-editor/setup.sh`. It installs ffmpeg, Whisper and yt-dlp and creates `My Edits/`.
3. Optional: `cd "My Edits" && bash grab-reference.sh <url>` to save a video whose style you want to copy.
4. Record your video and drop the clips into `My Edits/raw footage/`.
5. Open Claude Code in `My Edits/` and type: `cut the silences, add captions, export 9:16`.
   Without Claude Code: `python3 edit.py --project . --keywords "ffmpeg,claude"`.
6. Watch the video in `exports/`. If a word is wrong, fix it in the `.words.json` file and run again with `--words exports/short-<time>.words.json`.

## Known limits
- Follows the biggest face. With two people on screen it picks the larger one and does not switch between speakers.
- Whisper can mis-hear names and product terms. Check the transcript before posting.
- No B-roll, music, zooms or sound effects. It does the first 80% of the edit, not the creative part.

## What I would improve next
- Active-speaker switching for two-person clips.
- Auto-pick keywords from the transcript (numbers, tool names, the hook line).
- Punch-in zooms on every second cut to keep motion on screen.
