import json
import random
from pathlib import Path

import requests

API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "crime-doc-bot/0.1 (personal project)"}
USED_FILE = Path("data/used.json")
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


def count_images(title):
    bad = ("icon", "logo", "flag", "symbol", "question_book", "commons-", "disambig", "edit-")
    params = {"action": "query", "format": "json", "titles": title,
              "prop": "images", "imlimit": 50}
    r = requests.get(API, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    page = next(iter(r.json()["query"]["pages"].values()))
    files = [i["title"].lower() for i in page.get("images", [])]
    return len([f for f in files
                if f.endswith((".jpg", ".jpeg", ".png")) and not any(b in f for b in bad)])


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
        if len(text) < 6000:
            continue
        if count_images(title) < 4:
            continue
        story = {
            "title": title,
            "text": text,
            "source": "https://en.wikipedia.org/wiki/" + title.replace(" ", "_"),
        }
        Path("output").mkdir(exist_ok=True)
        USED_FILE.parent.mkdir(exist_ok=True)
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
