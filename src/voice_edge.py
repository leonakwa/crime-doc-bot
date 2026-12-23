import asyncio
import json
from pathlib import Path

import edge_tts

VOICE = "en-US-ChristopherNeural"
RATE = "-5%"
N = 7  # words per caption


async def _speak(text, out):
    try:
        comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    except TypeError:
        comm = edge_tts.Communicate(text, VOICE, rate=RATE)
    audio, events = bytearray(), []
    async for ch in comm.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] in ("WordBoundary", "SentenceBoundary"):
            events.append({"kind": ch["type"], "start": ch["offset"] / 1e7,
                           "dur": ch["duration"] / 1e7, "text": ch["text"]})
    Path(out).write_bytes(bytes(audio))
    return events


def build_cues(events):
    cues = []
    words = [e for e in events if e["kind"] == "WordBoundary"]
    if words:
        for i in range(0, len(words), N):
            grp = words[i:i + N]
            if i + N < len(words):
                end = words[i + N]["start"]
            else:
                end = grp[-1]["start"] + grp[-1]["dur"]
            cues.append({"start": grp[0]["start"], "end": end,
                         "text": " ".join(w["text"] for w in grp)})
        return cues
    for e in events:
        ws = e["text"].split()
        total = sum(len(w) + 1 for w in ws) or 1
        t = e["start"]
        for i in range(0, len(ws), N):
            grp = ws[i:i + N]
            share = sum(len(w) + 1 for w in grp) / total * e["dur"]
            cues.append({"start": t, "end": t + share, "text": " ".join(grp)})
            t += share
    return cues


def narrate():
    text = Path("output/script.txt").read_text()
    events = asyncio.run(_speak(text, "output/narration.mp3"))
    cues = build_cues(events)
    Path("output/cues.json").write_text(json.dumps(cues))
    kind = events[0]["kind"] if events else "none"
    mins = cues[-1]["end"] / 60 if cues else 0
    print("Saved output/narration.mp3 and", len(cues), "captions",
          f"({kind}), about {mins:.1f} minutes")


if __name__ == "__main__":
    narrate()
