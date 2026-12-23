import json
import os
import random
import signal
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

load_dotenv()
W, H = 1280, 720
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FALLBACK = ["WHAT REALLY HAPPENED?", "THE TRUTH BEHIND THE CASE",
            "A CASE THAT STILL HAUNTS", "THE NIGHT EVERYTHING CHANGED"]


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except Exception:
        return ImageFont.load_default(size=size)


def make_hook(story):
    try:
        from google import genai

        def boom(s, f):
            raise TimeoutError("Gemini too slow")

        signal.signal(signal.SIGALRM, boom)
        signal.alarm(45)
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        prompt = (
            "Write a suspenseful 3 to 5 word caption for a true-crime YouTube "
            "thumbnail about this case. Rules: no accusations against named "
            "people, nothing graphic, no names. Output ONLY the caption.\n\n"
            "Case: " + story["title"] + "\n" + story["text"][:1500]
        )
        r = client.models.generate_content(model="gemini-3.8-flash", contents=prompt)
        signal.alarm(0)
        t = r.text.strip().strip('"').upper()
        if 2 <= len(t.split()) <= 6 and len(t) < 45:
            return t
    except Exception as e:
        signal.alarm(0)
        print("  hook fallback:", str(e)[:80])
    return random.choice(FALLBACK)


def background(title):
    files = sorted(Path("output/stock").glob("*.jpg"))
    if files:
        im = Image.open(random.Random(title + "thumb").choice(files)).convert("RGB")
    else:
        im = Image.new("RGB", (W, H), (20, 20, 25))
    w, h = im.size
    t = W / H
    if w / h > t:
        nw = int(h * t)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / t)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im = im.resize((W, H))
    im = ImageEnhance.Color(im).enhance(0.35)
    im = ImageEnhance.Brightness(im).enhance(0.6)
    im = ImageEnhance.Contrast(im).enhance(1.2)
    mask = Image.radial_gradient("L").resize((W, H))
    mask = mask.point(lambda v: int(min(255, max(0, v - 60) * 0.9)))
    return Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, mask)


def wrap(draw, text, fnt, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def build():
    story = json.loads(Path("output/story.json").read_text())
    hook = make_hook(story)
    print("Hook:", hook)
    im = background(story["title"])
    d = ImageDraw.Draw(im)

    # red TRUE CRIME tag
    f_tag = font(40)
    d.rectangle((50, 45, 50 + d.textlength("TRUE CRIME", font=f_tag) + 40, 110), fill=(200, 0, 0))
    d.text((70, 52), "TRUE CRIME", font=f_tag, fill=(255, 255, 255))

    # hook text
    for size in range(140, 60, -8):
        fh = font(size)
        lines = wrap(d, hook, fh, 1100)
        if len(lines) <= 3:
            break
    lh = size + 20
    y = 130 + (3 - len(lines)) * lh // 2
    for line in lines:
        d.text((60, y), line, font=fh, fill=(255, 221, 0),
               stroke_width=8, stroke_fill=(0, 0, 0))
        y += lh

    # bottom band with case name
    d.rectangle((0, 634, W, 640), fill=(200, 0, 0))
    d.rectangle((0, 640, W, H), fill=(0, 0, 0))
    name = story["title"].upper()
    fn = font(44)
    while d.textlength(name, font=fn) > W - 100 and len(name) > 10:
        name = name[:-2]
    d.text((50, 650), name, font=fn, fill=(255, 255, 255))

    out = Path("output/thumbnail.jpg")
    for q in (92, 85, 75, 65):
        im.save(out, quality=q)
        if out.stat().st_size < 1_900_000:
            break
    print("Saved", out, round(out.stat().st_size / 1024), "KB")


if __name__ == "__main__":
    build()
