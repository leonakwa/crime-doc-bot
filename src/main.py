import json
import subprocess
import sys
from pathlib import Path

STEPS = [
    ("Finding a case", "src/fetcher.py"),
    ("Writing the script", "src/scriptwriter.py"),
    ("Narrating", "src/voice_edge.py"),
    ("Building the video", "src/video.py"),
    ("Making the thumbnail", "src/thumbnail.py"),
]


def run(label, script):
    print(f"\n=== {label} ===", flush=True)
    if subprocess.run([sys.executable, script]).returncode != 0:
        raise SystemExit(f"Stopped: '{label}' failed.")


def current_title():
    p = Path("output/story.json")
    return json.loads(p.read_text())["title"] if p.exists() else None


def write_metadata():
    story = json.loads(Path("output/story.json").read_text())
    credits = Path("output/credits.txt").read_text()
    title = f"{story['title']} | True Crime Documentary"[:100]
    desc = (
        f"{story['title']}: a true crime documentary.\n\n"
        "This video is a narrated summary based on public information. "
        "Anyone mentioned who has not been convicted is presumed innocent.\n\n"
        f"Main source: {story['source']}\n\n"
        f"Credits:\n{credits}\n"
        "Narration is AI-generated."
    )
    meta = {
        "title": title,
        "description": desc[:4900],
        "tags": ["true crime", "documentary", "crime story", "cold case"],
        "video": "output/video.mp4",
        "thumbnail": "output/thumbnail.jpg",
    }
    Path("output/metadata.json").write_text(json.dumps(meta, indent=2))
    print("\nTitle:", title)


if __name__ == "__main__":
    before = current_title()
    run(*STEPS[0])
    if current_title() == before:
        raise SystemExit("No new case found. Try again or widen the categories in fetcher.py.")
    for step in STEPS[1:]:
        run(*step)
    write_metadata()
    print("\nDone. Review output/video.mp4 before uploading.")
