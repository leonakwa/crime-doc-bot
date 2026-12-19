import json
import math
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import requests

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
WIKI = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "crime-doc-bot/0.1 (personal project)"}
IMG_DIR = Path("output/images")
CLIP_DIR = Path("output/clips")
SEG = 10          # seconds per image
MAX_IMAGES = 12
BAD = ("icon", "logo", "flag", "symbol", "question_book", "commons-", "disambig", "edit-")


def audio_seconds(path):
    err = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def fetch_images(title):
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    credits, paths = [], []
    r = requests.get(WIKI, headers=HEADERS, timeout=30, params={
        "action": "query", "format": "json", "titles": title,
        "prop": "images", "imlimit": 50})
    page = next(iter(r.json()["query"]["pages"].values()))
    files = [i["title"] for i in page.get("images", [])
             if i["title"].lower().endswith((".jpg", ".jpeg", ".png"))]
    files = [f for f in files if not any(b in f.lower() for b in BAD)]
    if not files:
        return [], []
    r = requests.get(WIKI, headers=HEADERS, timeout=30, params={
        "action": "query", "format": "json", "titles": "|".join(files[:30]),
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1600})
    for p in r.json()["query"]["pages"].values():
        if len(paths) >= MAX_IMAGES:
            break
        info = (p.get("imageinfo") or [{}])[0]
        url = info.get("thumburl") or info.get("url")
        if not url:
            continue
        try:
            data = requests.get(url, headers=HEADERS, timeout=60).content
        except Exception:
            continue
        path = IMG_DIR / f"img_{len(paths):02d}.jpg"
        path.write_bytes(data)
        paths.append(path)
        meta = info.get("extmetadata", {})
        credits.append("{} | {} | {}".format(
            p["title"],
            strip_html(meta.get("Artist", {}).get("value", "unknown")),
            strip_html(meta.get("LicenseShortName", {}).get("value", "see file page")),
        ))
    return paths, credits


def title_card(title):
    from PIL import Image, ImageDraw, ImageFont
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1920, 1080), (15, 15, 20))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=80)
    except Exception:
        font = ImageFont.load_default()
    d.text((120, 480), title, fill=(230, 230, 230), font=font)
    path = IMG_DIR / "card.jpg"
    img.save(path)
    return [path]


def make_clip(img, out, idx):
    frames = SEG * 25
    if idx % 2 == 0:
        z = "min(zoom+0.0006,1.15)"
    else:
        z = "if(eq(on,0),1.15,max(zoom-0.0006,1.0))"
    vf = ("scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={frames}:s=1280x720:fps=25,format=yuv420p")
    cmd = [FFMPEG, "-y", "-loop", "1", "-i", str(img), "-vf", vf, "-t", str(SEG),
           "-c:v", "libx264", "-preset", "veryfast", "-r", "25", str(out)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.returncode == 0


def build(test=False):
    story = json.loads(Path("output/story.json").read_text())
    audio = "output/narration.mp3"
    if not Path(audio).exists():
        audio = "output/narration.wav"
    total = audio_seconds(audio)
    if test:
        total = min(total, 40)

    imgs, credits = fetch_images(story["title"])
    print("Images found:", len(imgs))
    if not imgs:
        imgs = title_card(story["title"])
    Path("output/credits.txt").write_text(
        "Source: {}\n\nImages (file | author | license):\n{}\n".format(
            story["source"], "\n".join(credits)))

    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, img in enumerate(imgs):
        out = CLIP_DIR / f"clip_{i:02d}.mp4"
        print(f"Rendering clip {i + 1}/{len(imgs)}...", flush=True)
        if make_clip(img, out, i):
            clips.append(out.resolve())
    if not clips:
        raise SystemExit("No clips could be rendered.")

    n = math.ceil(total / SEG)
    lst = Path("output/clips/list.txt")
    lst.write_text("\n".join(f"file '{clips[k % len(clips)]}'" for k in range(n)))

    final = "output/video_test.mp4" if test else "output/video.mp4"
    print("Joining with audio...", flush=True)
    cmd = [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", audio,
           "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
           "-t", str(total), final]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit("ffmpeg failed:\n" + res.stderr[-800:])
    print("Saved", final)


if __name__ == "__main__":
    build(test="test" in sys.argv)
