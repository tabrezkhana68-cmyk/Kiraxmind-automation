# KIRAXMIND — YouTube Shorts Generator

A free-to-run Python + GitHub Actions workflow that creates one English motivational vertical video each day.

## What it does

- Selects an original motivational script.
- Downloads cinematic stock footage from Pixabay using `PIXABAY_API_KEY`.
- Generates English male narration with Edge TTS voice `en-US-GuyNeural`.
- Adds readable subtitles and an original locally generated ambient audio bed.
- Renders a 1080×1920 MP4 and metadata file.
- Runs daily at 18:00 India Standard Time (12:30 UTC).

## Setup

1. In GitHub, open **Settings → Secrets and variables → Actions**.
2. Confirm repository secret `PIXABAY_API_KEY` exists.
3. Open **Actions → KIRAXMIND Daily Automation → Run workflow** to test.
4. Download the generated MP4 artifact from the successful run.

## Important: publishing

This repository generates the MP4 artifact. It does **not** automatically upload or publish to YouTube. YouTube upload requires a separately configured Google Cloud project, YouTube Data API OAuth consent, and refresh-token credentials. Review each video before publishing.

## Local run

Requires Python 3.11+, FFmpeg, and `PIXABAY_API_KEY` in the environment.

```bash
pip install -r requirements.txt
python scripts/scripts/generate.py
```

Output: `output/KIRAXMIND-short.mp4` and `output/metadata.json`.
