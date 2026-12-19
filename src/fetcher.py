import json
import random
from pathlib import Path

import requests

API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "crime-doc-bot/0.1 (personal project)"}
USED_FILE = Path("output/used.json")
OUT_FILE = Path("output/story.json")

CATEGORIES = [
    "Category:Unsolved murders in the United States",
    "Category:Bank robberies",
    "Category:Kidnappings in the United States",
    "Category:Serial killers",
]


def get_members(category):
    params = {
        "action": "query", "format": "json", "list": "categorymembers",
        "cmtitle": category, "cmlimit": 200, "cmnamespace": 0,
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return [m["title"] for m in r.json()["query"]["categorymembers"]]


def get_text(title):
    params = {
        "action": "query", "format": "json", "prop": "extracts",
        "explaintext": 1, "titles": title,
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    page = next(iter(r.json()["query"]["pages"].values()))
    return page.get("extract", "")


def load_used():
    return json.loads(USED_FILE.read_text()) if USED_FILE.exists() else []


def fetch_story():
    used = load_used()
    candidates = []
    for cat in CATEGORIES:
        candidates += [t for t in get_members(cat) if t not in used]
    random.shuffle(candidates)

    for title in candidates:
        text = get_text(title)
        if len(text) < 3000:
            continue
        story = {
            "title": title,
            "text": text,
            "source": "https://en.wikipedia.org/wiki/" + title.replace(" ", "_"),
        }
        Path("output").mkdir(exist_ok=True)
        OUT_FILE.write_text(json.dumps(story, indent=2))
        USED_FILE.write_text(json.dumps(used + [title]))
        return story
    return None


if __name__ == "__main__":
    s = fetch_story()
    print(s["title"] if s else "No story found")
    if s:
        print(s["source"])
        print(len(s["text"]), "characters")
