import base64
import signal
import sys
import time
import wave
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(http_options=types.HttpOptions(api_version="v1beta"))

MODEL = "gemini-3.8-flash-tts"
VOICE = "Charon"
STYLE = "calm, serious documentary narrator"
CHUNK_DIR = Path("output/chunks")
LIMIT = 600
HARD_TIMEOUT = 90


class Stuck(Exception):
    pass


def _on_alarm(signum, frame):
    raise Stuck("request stuck for %d seconds" % HARD_TIMEOUT)


signal.signal(signal.SIGALRM, _on_alarm)


def chunk_text(text, limit=LIMIT):
    chunks, current = [], ""
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue
        if len(current) + len(para) > limit and current:
            chunks.append(current)
            current = ""
        current += para + "\n"
    if current:
        chunks.append(current)
    return chunks


def tts(text):
    interaction = client.interactions.create(
        model=MODEL,
        input=[{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{"type": "speech_metadata", "style": STYLE}],
            }],
        }],
        generation_config={"speech_config": [{"voice": VOICE}]},
    )
    return base64.b64decode(interaction.output_audio.data)


def narrate(test=False):
    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    chunks = chunk_text(Path("output/script.txt").read_text())
    if test:
        chunks = chunks[:2]

    for i, c in enumerate(chunks, 1):
        path = CHUNK_DIR / f"chunk_{i:03d}.wav"
        if path.exists():
            print(f"Chunk {i}/{len(chunks)} done already, skipping", flush=True)
            continue
        for attempt in range(1, 5):
            print(f"Chunk {i}/{len(chunks)} (try {attempt})...", flush=True)
            start = time.time()
            signal.alarm(HARD_TIMEOUT)
            try:
                path.write_bytes(tts(c))
                signal.alarm(0)
                print(f"  ok in {time.time() - start:.0f}s", flush=True)
                break
            except Exception as e:
                signal.alarm(0)
                print("  error:", str(e)[:250], flush=True)
                time.sleep(10)
        else:
            raise SystemExit(f"Giving up on chunk {i}. Re-run to resume.")

    out = "output/narration_test.wav" if test else "output/narration.wav"
    writer, frames, rate = None, 0, 24000
    for i in range(1, len(chunks) + 1):
        with wave.open(str(CHUNK_DIR / f"chunk_{i:03d}.wav"), "rb") as r:
            if writer is None:
                writer = wave.open(out, "wb")
                writer.setparams(r.getparams())
            writer.writeframes(r.readframes(r.getnframes()))
            frames += r.getnframes()
            rate = r.getframerate()
    writer.close()
    print("Saved", out, "-", round(frames / rate / 60, 2), "minutes")


if __name__ == "__main__":
    narrate(test="test" in sys.argv)
