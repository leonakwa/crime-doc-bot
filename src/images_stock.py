import json
import random
import re
import time
from pathlib import Path

import requests

STOCK_DIR = Path("output/stock")
POOL = 48
HEADERS = {"User-Agent": "crime-doc-bot/0.1 (https://github.com/leonakwa/crime-doc-bot)"}
COMMONS = "https://commons.wikimedia.org/w/api.php"
OPENVERSE = "https://api.openverse.org/v1/images/"
QUERIES = [
    "dark alley night", "police tape", "foggy street night",
    "abandoned building", "interrogation room", "rain window night",
    "courthouse", "dark forest fog", "empty corridor",
    "prison cell", "empty road night", "old house night",
    "street lamp fog", "handcuffs", "evidence",
]
BAD = ("icon", "logo", "flag", "symbol", "svg", "map of", "diagram", "portrait")


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def ok_license(lic):
    l = (lic or "").lower().replace("-", " ")
    if re.search(r"\b(nc|nd)\b", l):
        return False
    return l.startswith("cc by") or "cc0" in l or "public domain" in l or l.startswith("pd")


def save_img(url, path):
    try:
        data = requests.get(url, headers=HEADERS, timeout=60).content
    except Exception:
        return False
    if len(data) < 30000:
        return False
    path.write_bytes(data)
    return True


def from_commons(q, meta, need):
    added = 0
    try:
        r = requests.get(COMMONS, headers=HEADERS, timeout=30, params={
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 15,
            "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1600})
        pages = r.json().get("query", {}).get("pages", {}).values()
    except Exception as e:
        print("  Commons failed:", str(e)[:100])
        return 0
    for p in pages:
        if added >= need:
            break
        title = p.get("title", "")
        info = (p.get("imageinfo") or [{}])[0]
        meta_info = info.get("extmetadata", {})
        lic = strip_html(meta_info.get("LicenseShortName", {}).get("value", ""))
        name = f"cm_{p['pageid']}.jpg"
        if name in meta or any(b in title.lower() for b in BAD):
            continue
        if info.get("width", 0) < 1200 or not ok_license(lic):
            continue
        if save_img(info.get("thumburl") or info.get("url"), STOCK_DIR / name):
            artist = strip_html(meta_info.get("Artist", {}).get("value", "unknown"))
            meta[name] = f"{title} | {artist} | {lic} | Wikimedia Commons"
            added += 1
    return added


def from_openverse(q, meta, need):
    added = 0
    try:
        r = requests.get(OPENVERSE, headers=HEADERS, timeout=30, params={
            "q": q, "license_type": "commercial", "page_size": 15, "extension": "jpg"})
        if r.status_code != 200:
            print("  Openverse status", r.status_code)
            return 0
        results = r.json().get("results", [])
    except Exception as e:
        print("  Openverse failed:", str(e)[:100])
        return 0
    for item in results:
        if added >= need:
            break
        name = f"ov_{item['id']}.jpg"
        if name in meta or not ok_license(item.get("license", "") and "cc " + item["license"]
                                          if item.get("license") not in ("cc0", "pdm") else item["license"]):
            continue
        if save_img(item["url"], STOCK_DIR / name):
            meta[name] = item.get("attribution") or "{} by {} ({}) | Openverse".format(
                item.get("title"), item.get("creator"), item.get("license"))
            added += 1
    return added


def fetch_stock(count=30):
    STOCK_DIR.mkdir(parents=True, exist_ok=True)
    meta_file = STOCK_DIR / "credits.json"
    meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}

    for q in QUERIES:
        if len(meta) >= POOL:
            break
        n = from_commons(q, meta, 4)
        print(f"  {q}: +{n} from Commons", flush=True)
        meta_file.write_text(json.dumps(meta))
        time.sleep(0.5)

    if len([n for n in meta if (STOCK_DIR / n).exists()]) < count:
        for q in QUERIES[:6]:
            n = from_openverse(q, meta, 5)
            print(f"  {q}: +{n} from Openverse", flush=True)
            meta_file.write_text(json.dumps(meta))
            time.sleep(1)

    names = [n for n in meta if (STOCK_DIR / n).exists()]
    names.sort()
    sp = Path("output/story.json")
    seed = json.loads(sp.read_text())["title"] if sp.exists() else "default"
    random.Random(seed).shuffle(names)
    names = names[:count]
    return [STOCK_DIR / n for n in names], [meta[n] for n in names]
