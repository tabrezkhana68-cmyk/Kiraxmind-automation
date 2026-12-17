"""Generate a multi-scene KIRAXMIND motivational Short."""
from __future__ import annotations

import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"
VOICE = "en-US-ChristopherNeural"
PIXABAY_API = "https://pixabay.com/api/videos/"

# Each narration sentence gets its own visual search, so the edit never
# stretches one stock clip across the whole Short.
SCRIPTS = [
    {
        "title": "KEEP MOVING",
        "narration": (
            "Nobody is coming to build your future for you. "
            "The small choices you make when nobody is watching are shaping the person you become. "
            "Start where you are. "
            "Use what you have. "
            "Take one step today, and take another tomorrow. "
            "Your future is built by the work you refuse to quit."
        ),
        "visuals": [
            "person walking alone cinematic sunrise",
            "person working at desk late night cinematic",
            "mountain sunrise landscape cinematic",
            "close up hands writing planning notebook",
            "runner climbing stairs city cinematic",
            "mountain summit sunrise inspirational"
        ]
    },
    {
        "title": "DISCIPLINE WINS",
        "narration": (
            "Motivation is a feeling. "
            "Discipline is a decision. "
            "Some days you will feel ready, and some days you will not. "
            "Show up anyway. "
            "Keep your promises to yourself, especially the small ones. "
            "Progress is quiet before it becomes visible. "
            "Stay consistent, and let your actions speak."
        ),
        "visuals": [
            "early morning alarm sunrise bedroom cinematic",
            "athlete tying running shoes close up",
            "person training gym cinematic",
            "person working focused desk cinematic",
            "writing daily goals journal close up",
            "seedling growing time lapse nature",
            "runner running road sunrise cinematic"
        ]
    },
    {
        "title": "YOUR TIME IS NOW",
        "narration": (
            "Stop waiting for the perfect moment. "
            "Perfect conditions do not create progress. "
            "Action does. "
            "You can learn while you move, improve while you try, and grow while you struggle. "
            "Make today count. "
            "One focused hour can change the direction of your entire week."
        ),
        "visuals": [
            "hourglass sand falling cinematic close up",
            "storm clouds clearing sunlight landscape",
            "person starting run city sunrise",
            "person studying books library cinematic",
            "city sunrise time lapse",
            "person focused working laptop cinematic"
        ]
    },
    {
        "title": "BUILT IN SILENCE",
        "narration": (
            "You do not need to announce every goal. "
            "You do not need applause to make progress. "
            "Work quietly, learn patiently, and keep getting better. "
            "Let your habits become stronger than your excuses. "
            "One day the results will introduce you. "
            "Until then, keep building."
        ),
        "visuals": [
            "empty city street dawn cinematic",
            "empty auditorium stage spotlight cinematic",
            "person studying alone desk night",
            "craftsperson working hands close up",
            "modern city skyline sunrise cinematic",
            "construction worker building structure time lapse"
        ]
    },
    {
        "title": "DON'T QUIT EARLY",
        "narration": (
            "A difficult chapter does not mean the story is over. "
            "Slow progress is still progress. "
            "A setback is information, not your identity. "
            "Take a breath, adjust your plan, and begin again. "
            "You are allowed to move slowly. "
            "Just do not stop believing that growth is possible."
        ),
        "visuals": [
            "rain on window cinematic moody",
            "small plant growing through soil time lapse",
            "winding mountain road cinematic",
            "person taking deep breath nature",
            "slow river flowing mountain landscape",
            "sunrise over mountain valley cinematic"
        ]
    },
    {
        "title": "FOCUS ON YOU",
        "narration": (
            "Your journey is not supposed to look like someone else's. "
            "Comparison steals attention from the work in front of you. "
            "Learn from others, but measure your progress against your own yesterday. "
            "Protect your focus. "
            "Keep your standards. "
            "Build a life that reflects your values."
        ),
        "visuals": [
            "person hiking alone mountain trail cinematic",
            "busy city crowd time lapse cinematic",
            "person reading book by window cinematic",
            "close up focused eyes cinematic portrait",
            "person climbing mountain trail",
            "beautiful peaceful cabin landscape sunrise"
        ]
    },
    {
        "title": "ONE MORE STEP",
        "narration": (
            "Big goals are reached through ordinary days. "
            "Read one more page. "
            "Practice one more time. "
            "Finish one task you have been avoiding. "
            "Small actions may feel invisible today, but repeated effort compounds. "
            "Do not underestimate what you can build by taking one more step."
        ),
        "visuals": [
            "long road stretching to horizon sunrise",
            "person reading book close up pages",
            "musician practicing piano hands close up",
            "person completing checklist notebook",
            "plant growth time lapse",
            "hiker walking toward mountain summit cinematic"
        ]
    }
]


def run(args):
    subprocess.run(args, check=True)


def duration(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True
    ).strip())


def sentence_parts(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def download_scene(query, destination, used_ids, api_key):
    params = {
        "key": api_key,
        "q": query,
        "video_type": "film",
        "per_page": 30,
        "safesearch": "true"
    }
    response = requests.get(PIXABAY_API, params=params, timeout=30)
    response.raise_for_status()
    hits = response.json().get("hits", [])
    random.shuffle(hits)

    for hit in hits:
        video_id = str(hit.get("id", ""))
        if not video_id or video_id in used_ids:
            continue
        variants = hit.get("videos", {})
        variant = variants.get("large") or variants.get("medium") or variants.get("small")
        if not variant or not variant.get("url"):
            continue
        try:
            with requests.get(variant["url"], stream=True, timeout=60) as r:
                r.raise_for_status()
                with destination.open("wb") as f:
                    for chunk in r.iter_content(262144):
                        if chunk:
                            f.write(chunk)
            if destination.stat().st_size > 100000:
                used_ids.add(video_id)
                print(f"Scene footage: {query} (Pixabay video {video_id})")
                return
        except requests.RequestException:
            destination.unlink(missing_ok=True)

    raise RuntimeError(
        f"No unique Pixabay footage found for scene '{query}'. "
        "Try another search phrase or check the Pixabay API quota."
    )


def make_ass(text, total, path):
    """Create clean, lower-middle karaoke captions with a gold active word."""
    sentences = sentence_parts(text)
    weights = [max(1, len(s.split())) for s in sentences]
    total_weight = sum(weights)
    cursor = 0.0
    events = []

    def stamp(value):
        centiseconds = max(0, int(round(value * 100)))
        hours, centiseconds = divmod(centiseconds, 360000)
        minutes, centiseconds = divmod(centiseconds, 6000)
        seconds, centiseconds = divmod(centiseconds, 100)
        return f"{hours}:{minutes:02}:{seconds:02}.{centiseconds:02}"

    for sentence, weight in zip(sentences, weights):
        start = cursor
        sentence_duration = total * weight / total_weight
        cursor += sentence_duration
        words = sentence.split()
        char_weights = [max(1, len(word)) for word in words]
        total_chars = sum(char_weights)
        total_cs = max(len(words), int(round(sentence_duration * 100)))
        durations = [max(1, int(total_cs * n / total_chars)) for n in char_weights]
        durations[-1] += total_cs - sum(durations)

        caption_parts = []
        for i, (word, word_cs) in enumerate(zip(words, durations)):
            if i and i % 4 == 0:
                caption_parts.append(r"\N")
            safe_word = word.replace("{", r"\{").replace("}", r"\}")
            caption_parts.append(f"{{\\kf{max(1, word_cs)}}}{safe_word} ")

        events.append(
            f"Dialogue: 0,{stamp(start)},{stamp(cursor)},Kira,,0,0,0,,"
            r"{\an2\pos(540,1450)}" + "".join(caption_parts)
        )

    header = """[Script Info]
Title: KIRAXMIND Captions
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kira,DejaVu Sans,60,&H00FFFFFF,&H0000B8FF,&H00000000,&H78000000,-1,0,0,0,100,100,1,0,1,5,3,2,90,90,360,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")

def make_music(seconds, path):
    """Create a quiet, original rhythmic bed; no copyrighted track is used."""
    rate = 22050
    bpm = 100
    beat = 60.0 / bpm
    total_samples = int(seconds * rate)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        for start in range(0, total_samples, 8192):
            buf = bytearray()
            for n in range(start, min(start + 8192, total_samples)):
                t = n / rate
                beat_pos = t % beat
                beat_num = int(t / beat)
                kick_env = math.exp(-beat_pos * 18) if beat_pos < 0.18 else 0.0
                kick = math.sin(2 * math.pi * (55 - 20 * min(beat_pos, 0.15) / 0.15) * t) * kick_env
                hat_pos = t % (beat / 2)
                hat_env = math.exp(-hat_pos * 65)
                hat = math.sin(2 * math.pi * 7200 * t) * hat_env * 0.08
                bass = math.sin(2 * math.pi * (55 if beat_num % 4 in (0, 2) else 65.4) * t) * 0.10
                fade = min(1.0, t / 1.5, max(0.0, (seconds - t) / 2.0))
                sample = (0.42 * kick + hat + bass) * fade
                buf.extend(int(max(-1, min(1, sample)) * 32767).to_bytes(2, "little", signed=True))
            wav.writeframes(buf)


def build_video(scene_paths, scene_durations, voice, music, srt, final):
    inputs = []
    for scene in scene_paths:
        inputs += ["-stream_loop", "-1", "-i", str(scene)]
    voice_index = len(scene_paths)
    music_index = voice_index + 1
    inputs += ["-i", str(voice), "-i", str(music)]

    filters = []
    labels = []
    for i, seconds in enumerate(scene_durations):
        label = f"v{i}"
        filters.append(
            f"[{i}:v]"
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,setsar=1,"
            "zoompan=z='min(zoom+0.0007,1.08)':"
            "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            "d=1:s=1080x1920:fps=30,"
            f"trim=duration={seconds:.3f},setpts=PTS-STARTPTS,"
            f"fade=t=in:st=0:d=0.25,"
            f"fade=t=out:st={max(0.0, seconds - 0.25):.3f}:d=0.25"
            f"[{label}]"
        )
        labels.append(f"[{label}]")

    filters.append(
        "".join(labels) +
        f"concat=n={len(scene_paths)}:v=1:a=0[basev]"
    )
    subtitle_path = str(srt.resolve()).replace("\\", "/").replace(":", "\\:")
    filters.append(
        "[basev]subtitles='" + subtitle_path + "'[v]"
    )
    filters.append(
        f"[{voice_index}:a]volume=1.0[voice];"
        f"[{music_index}:a]volume=0.22[music];"
        "[voice][music]amix=inputs=2:duration=first:dropout_transition=2[a]"
    )

    run([
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[v]", "-map", "[a]",
        "-t", f"{sum(scene_durations):.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", str(final)
    ])


def main():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing system tool: {tool}")

    api_key = os.getenv("PIXABAY_API_KEY")
    if not api_key:
        raise RuntimeError("PIXABAY_API_KEY secret is missing.")

    out = OUT / "work"
    out.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    random.seed(os.getenv("SHORT_INDEX", time.strftime("%Y-%m-%d")))
    script = random.choice(SCRIPTS)
    title = script["title"]
    narration = script["narration"]
    sentences = sentence_parts(narration)
    visuals = script["visuals"]

    if len(sentences) != len(visuals):
        raise RuntimeError("Every narration sentence must have one visual query.")

    print("Generating multi-scene Short:", title)
    voice = out / "voice.mp3"
    music = out / "music.wav"
    srt = out / "captions.ass"
    final = OUT / "KIRAXMIND-short.mp4"

    run([
        sys.executable, "-m", "edge_tts",
        "--voice", VOICE, "--rate=-5%", "--pitch=-18Hz",
        "--text", narration, "--write-media", str(voice)
    ])
    voice_seconds = duration(voice)
    total = voice_seconds + 0.6
    weights = [max(1, len(s.split())) for s in sentences]
    weight_total = sum(weights)
    scene_durations = [voice_seconds * w / weight_total for w in weights]
    scene_durations[-1] += 0.6

    used_ids = set()
    scene_paths = []
    for i, query in enumerate(visuals, 1):
        path = out / f"scene_{i:02d}.mp4"
        download_scene(query, path, used_ids, api_key)
        scene_paths.append(path)

    make_ass(narration, voice_seconds, srt)
    make_music(total, music)
    build_video(scene_paths, scene_durations, voice, music, srt, final)

    meta = {
        "channel": "KIRAXMIND",
        "title": title,
        "description": narration,
        "voice": VOICE,
        "resolution": "1080x1920",
        "duration_seconds": round(duration(final), 2),
        "scene_count": len(scene_paths),
        "visual_queries": visuals,
        "editing": ["unique footage per scene", "slow cinematic zoom",
                    "scene cuts", "timed subtitles", "original rhythmic music"],
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "video_file": final.name
    }
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print("SUCCESS:", final)


if __name__ == "__main__":
    main()
