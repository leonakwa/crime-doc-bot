import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL = "gemini-3.8-flash"

PROMPT = """You are writing the narration for a 9-minute true-crime documentary
for YouTube. Write about 1,350 words of spoken narration.

Rules:
- Use ONLY facts found in the source text below. Do not invent details,
  quotes, or dialogue.
- Use "alleged" or "suspected" for anyone not convicted.
- No graphic gore. Be respectful toward victims.
- Structure: gripping hook, background, timeline of events, the
  investigation, the outcome, and a thoughtful closing.
- Plain text only: no headings, stage directions, or bullet points.

Case title: {title}

Source text:
{text}
"""


def write_script(story):
    resp = client.models.generate_content(
        model=MODEL,
        contents=PROMPT.format(title=story["title"], text=story["text"][:30000]),
        config=types.GenerateContentConfig(max_output_tokens=8000),
    )
    script = resp.text.strip()
    Path("output/script.txt").write_text(script)
    return script


if __name__ == "__main__":
    story = json.loads(Path("output/story.json").read_text())
    script = write_script(story)
    print(script[:600])
    print("\nWords:", len(script.split()))
