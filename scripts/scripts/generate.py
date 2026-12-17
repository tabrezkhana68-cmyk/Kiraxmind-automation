"""Generate one original KIRAXMIND motivational Short."""
from __future__ import annotations
import json, math, os, random, re, shutil, subprocess, sys, time, wave
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"
VOICE = "en-US-GuyNeural"
PIXABAY_API = "https://pixabay.com/api/videos/"
SCRIPTS = [
("KEEP MOVING", "Nobody is coming to build your future for you. The small choices you make when nobody is watching are shaping the person you become. Start where you are. Use what you have. Take one step today, and take another tomorrow. Your future is built by the work you refuse to quit."),
("DISCIPLINE WINS", "Motivation is a feeling. Discipline is a decision. Some days you will feel ready, and some days you will not. Show up anyway. Keep your promises to yourself, especially the small ones. Progress is quiet before it becomes visible. Stay consistent, and let your actions speak."),
("YOUR TIME IS NOW", "Stop waiting for the perfect moment. Perfect conditions do not create progress. Action does. You can learn while you move, improve while you try, and grow while you struggle. Make today count. One focused hour can change the direction of your entire week."),
("BUILT IN SILENCE", "You do not need to announce every goal. You do not need applause to make progress. Work quietly, learn patiently, and keep getting better. Let your habits become stronger than your excuses. One day the results will introduce you. Until then, keep building."),
("DON'T QUIT EARLY", "A difficult chapter does not mean the story is over. Slow progress is still progress. A setback is information, not your identity. Take a breath, adjust your plan, and begin again. You are allowed to move slowly. Just do not stop believing that growth is possible."),
("FOCUS ON YOU", "Your journey is not supposed to look like someone else's. Comparison steals attention from the work in front of you. Learn from others, but measure your progress against your own yesterday. Protect your focus. Keep your standards. Build a life that reflects your values."),
("ONE MORE STEP", "Big goals are reached through ordinary days. Read one more page. Practice one more time. Finish one task you have been avoiding. Small actions may feel invisible today, but repeated effort compounds. Do not underestimate what you can build by taking one more step.")
]

def run(args):
    subprocess.run(args, check=True)

def duration(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)], text=True).strip())

def download_video(path):
    key = os.getenv("PIXABAY_API_KEY")
    if not key:
        raise RuntimeError("PIXABAY_API_KEY secret is missing.")
    response = requests.get(PIXABAY_API, params={"key":key,"q":"cinematic nature landscape","video_type":"film","per_page":20,"safesearch":"true"}, timeout=30)
    response.raise_for_status()
    hits = response.json().get("hits", [])
    random.shuffle(hits)
    for hit in hits:
        variants = hit.get("videos", {})
        variant = variants.get("large") or variants.get("medium") or variants.get("small")
        if not variant or not variant.get("url"):
            continue
        try:
            with requests.get(variant["url"], stream=True, timeout=60) as r:
                r.raise_for_status()
                with path.open("wb") as f:
                    for chunk in r.iter_content(262144):
                        if chunk:
                            f.write(chunk)
            if path.stat().st_size > 100000:
                return
        except requests.RequestException:
            path.unlink(missing_ok=True)
    raise RuntimeError("No downloadable Pixabay video was returned.")

def make_srt(text, total, path):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    weights = [max(1, len(s.split())) for s in sentences]
    cursor, blocks = 0.0, []
    def stamp(value):
        ms = int(value * 1000)
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        sec, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{sec:02},{ms:03}"
    for i, (sentence, weight) in enumerate(zip(sentences, weights), 1):
        start = cursor
        cursor += total * weight / sum(weights)
        words, lines = sentence.split(), []
        while words:
            lines.append(" ".join(words[:6]))
            words = words[6:]
        blocks.append(f"{i}\n{stamp(start)} --> {stamp(cursor)}\n" + r"\N".join(lines))
    path.write_text("\n\n".join(blocks), encoding="utf-8")

def make_ambient(seconds, path):
    rate = 22050
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
        for start in range(0, int(seconds * rate), 8192):
            buf = bytearray()
            for n in range(start, min(start + 8192, int(seconds * rate))):
                t = n / rate
                fade = min(1.0, t / 2.5, max(0.0, (seconds - t) / 3.0))
                v = (0.24*math.sin(2*math.pi*55*t) + 0.12*math.sin(2*math.pi*82.41*t) + 0.06*math.sin(2*math.pi*110*t))*fade
                buf.extend(int(max(-1,min(1,v))*32767).to_bytes(2,"little",signed=True))
            wav.writeframes(buf)

def main():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing system tool: {tool}")
    out = OUT / "work"
    out.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    random.seed(os.getenv("SHORT_INDEX", time.strftime("%Y-%m-%d")))
    title, narration = SCRIPTS[random.randrange(len(SCRIPTS))]
    footage, voice, bed = out/"footage.mp4", out/"voice.mp3", out/"ambient.wav"
    srt, final = out/"captions.srt", OUT/"KIRAXMIND-short.mp4"
    print("Generating:", title)
    download_video(footage)
    run([sys.executable,"-m","edge_tts","--voice",VOICE,"--rate","-3%","--text",narration,"--write-media",str(voice)])
    voice_seconds = duration(voice)
    total = voice_seconds + 1.0
    make_srt(narration, voice_seconds, srt)
    make_ambient(total, bed)
    subtitle_path = str(srt.resolve()).replace("\\","/").replace(":","\\:")
    graph = (
      "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
      "setsar=1,fps=30,eq=contrast=1.12:saturation=0.82:brightness=-0.08,"
      "fade=t=in:st=0:d=0.8,subtitles='" + subtitle_path +
      "':force_style='FontName=DejaVu Sans,FontSize=18,Bold=1,PrimaryColour=&H00FFFFFF,"
      "OutlineColour=&H00101010,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=250'[v];"
      "[1:a]volume=1.0[voice];[2:a]volume=0.16[bed];"
      "[voice][bed]amix=inputs=2:duration=first:dropout_transition=2[a]"
    )
    run(["ffmpeg","-y","-stream_loop","-1","-i",str(footage),"-i",str(voice),"-i",str(bed),
         "-filter_complex",graph,"-map","[v]","-map","[a]","-t",f"{total:.2f}",
         "-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",
         "-c:a","aac","-b:a","160k","-movflags","+faststart",str(final)])
    meta = {"channel":"KIRAXMIND","title":title,"description":narration,"voice":VOICE,
            "resolution":"1080x1920","duration_seconds":round(duration(final),2),
            "created_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
            "video_file":final.name}
    (OUT/"metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    print(json.dumps(meta,indent=2))
    print("SUCCESS:", final)

if __name__ == "__main__":
    main()
