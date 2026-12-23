import re
from pathlib import Path

import requests

WIKI = "https://commons.wikimedia.org/w/api.php"
OPENVERSE = "https://api.openverse.org/v1/images/"
HEADERS = {"User-Agent": "crime-doc-bot/0.1 (https://github.com/leonakwa/crime-doc-bot)"}
IMG_DIR = Path("output/images")
OK_LICENSES = {"cc0", "pdm", "by", "by-sa"}
BAD = ("icon", "logo", "flag", "symbol", "svg", "map of")


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def clean(title):
    return re.sub(r"\s*\(.*?\)", "", title).strip()


def save(data, n):
    if len(data) < 30000:
        return None
    path = IMG_DIR / f"img_{n:02d}.jpg"
    path.write_bytes(data)
    return path


def from_commons(query, start, need):
    paths, credits = [], []
    try:
        r = requests.get(WIKI, headers=HEADERS, timeout=30, params={
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": query + " filetype:bitmap", "gsrnamespace": 6,
            "gsrlimit": 20, "prop": "imageinfo",
            "iiprop": "url|extmetadata|size", "iiurlwidth": 1600})
        pages = r.json().get("query", {}).get("pages", {}).values()
    except Exception as e:
        print("  Commons search failed:", str(e)[:100])
        return paths, credits
    for p in pages:
        if len(paths) >= need:
            break
        name = p.get("title", "")
        if any(b in name.lower() for b in BAD):
            continue
        info = (p.get("imageinfo") or [{}])[0]
        if info.get("width", 0) < 800:
            continue
        url = info.get("thumburl") or info.get("url")
        try:
            path = save(requests.get(url, headers=HEADERS, timeout=60).content,
                        start + len(paths))
        except Exception:
            continue
        if not path:
            continue
        meta = info.get("extmetadata", {})
        paths.append(path)
        credits.append("{} | {} | {}".format(
            name,
            strip_html(meta.get("Artist", {}).get("value", "unknown")),
            strip_html(meta.get("LicenseShortName", {}).get("value", "see file page"))))
    return paths, credits


def from_openverse(query, start, need):
    paths, credits = [], []
    try:
        r = requests.get(OPENVERSE, headers=HEADERS, timeout=30, params={
            "q": query, "license_type": "commercial", "page_size": 20,
            "extension": "jpg"})
        results = r.json().get("results", [])
    except Exception as e:
        print("  Openverse search failed:", str(e)[:100])
        return paths, credits
    for item in results:
        if len(paths) >= need:
            break
        if item.get("license") not in OK_LICENSES:
            continue
        try:
            path = save(requests.get(item["url"], headers=HEADERS, timeout=60).content,
                        start + len(paths))
        except Exception:
            continue
        if not path:
            continue
        paths.append(path)
        credits.append(item.get("attribution") or "{} by {} ({})".format(
            item.get("title"), item.get("creator"), item.get("license")))
    return paths, credits


def fetch_more(title, start, need):
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    q = clean(title)
    paths, credits = from_commons(q, start, need)
    print("  Commons search added:", len(paths))
    if len(paths) < need:
        p2, c2 = from_openverse(q, start + len(paths), need - len(paths))
        print("  Openverse added:", len(p2))
        paths += p2
        credits += c2
    return paths, credits
