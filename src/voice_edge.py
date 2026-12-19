import asyncio
from pathlib import Path

import edge_tts

VOICE = "en-US-ChristopherNeural"  # calm male; try en-GB-RyanNeural too
RATE = "-5%"                        # slightly slower, documentary pace


async def _speak(text, out):
    comm = edge_tts.Communicate(text, VOICE, rate=RATE)
    await comm.save(out)


def narrate():
    text = Path("output/script.txt").read_text()
    out = "output/narration.mp3"
    asyncio.run(_speak(text, out))
    try:
        try:
            from moviepy import AudioFileClip
        except ImportError:
            from moviepy.editor import AudioFileClip
        d = AudioFileClip(out).duration
        print("Saved", out, "-", round(d / 60, 2), "minutes")
    except Exception:
        print("Saved", out)


if __name__ == "__main__":
    narrate()
