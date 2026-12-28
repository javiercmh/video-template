# video-template

A template for making tutorial videos from screen recordings. You describe the cuts in a text file, and small scripts make the
tutorial, the subtitles, the thumbnail and a vertical clip.

It was made while editing [this tutorial](https://www.youtube.com/watch?v=gHzf0T3SzyY).

## What you need

- [ffmpeg](https://ffmpeg.org) and [uv](https://docs.astral.sh/uv/). uv installs the rest when a script runs for the first time.
- Recordings, for example from [OBS](https://obsproject.com): the whole screen in 16:9 (1920x1080), if you like with your webcam in a corner.

## How to make a video

1. Create a folder for it: `uv run scripts/new.py my-video`
2. Put the recordings in `videos/my-video/recordings/` and list them under `[clips]` in `videos/my-video/video.toml`.
3. Run the scripts, each with the folder, for example `uv run scripts/cut.py videos/my-video`:

| Script | What it does |
|---|---|
| `transcribe.py` | Writes what you say, with the time of each word, to `build/transcripts/`. Use it to choose the cuts. |
| `cut.py` | Makes `upload/tutorial.mp4` from the cuts in `video.toml`. `--list` shows when each cut starts, for the chapters. |
| `transcribe.py --final` | Writes `upload/subtitles/english.srt`. Read it and correct the names. It replaces the file when you run it again. |
| `subtitles.py ... spanish` | Subtitles in another language, with the same times. You translate a text file, line by line. |
| `thumbnail.py` | Makes `upload/thumbnail.png`. `--faces` shows webcam pictures to choose from. |
| `short.py` | Makes `upload/short.mp4`: vertical, with captions. |
| `check.py` | Looks for broken frames, wrong loudness and bad captions, and makes sheets with pictures of the whole video. |

4. Watch the whole video with sound, then follow the checklist in [publishing-guide.md](publishing-guide.md).

`video.toml` explains all settings. Only cuts that changed are made again.

## Folders

```
scripts/              the scripts
template/             copied for every new video
videos/my-video/
  video.toml          the cuts, crops, labels and texts
  recordings/         your recordings; the scripts never change them
  clips/              animations and other extra pictures
  build/              temporary files, can be deleted
  upload/             what you publish: videos, thumbnail, subtitles, texts
```

`videos/` is not in git, because recordings are large and can show private things. Keep your own backup.

## Working with an LLM

[AGENTS.md](AGENTS.md) tells a coding agent how to work here. For example: "Transcribe my recordings, suggest the cuts, and tell me
what to record again."

## Good to know

- The speech recognition runs on your computer. It downloads its model the first time (about 500 MB). For another language, add `--language de`;
  the file is still called `english.srt`, so rename it before uploading.
- Labels and texts need a bold font. Liberation Sans, DejaVu Sans or Arial is found by itself; otherwise set `font` in `video.toml`.
- The finished files are 1920x1080 at 60 fps and 1080x1920 at 30 fps, both at about -14 LUFS.

## License

[MIT](LICENSE)
