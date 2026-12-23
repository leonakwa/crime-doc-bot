import json
from pathlib import Path

CUES = Path("output/cues.json")
ASS = Path("output/subs.ass")
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu"]

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,46,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,70,70,45,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t):
    cs = int(round(t * 100))
    return "%d:%02d:%02d.%02d" % (cs // 360000, (cs // 6000) % 60, (cs // 100) % 60, cs % 100)


def write_ass():
    if not CUES.exists():
        print("No output/cues.json - run voice_edge.py first. Skipping subtitles.")
        return None
    cues = json.loads(CUES.read_text())
    lines = []
    for c in cues:
        text = c["text"].replace("{", "(").replace("}", ")").replace("\n", " ")
        lines.append("Dialogue: 0,%s,%s,Default,,0,0,0,,%s" % (ts(c["start"]), ts(c["end"]), text))
    ASS.write_text(HEADER + "\n".join(lines) + "\n")
    vf = "subtitles=output/subs.ass"
    fonts = next((d for d in FONT_DIRS if Path(d).exists()), None)
    if fonts:
        vf += ":fontsdir=" + fonts
    return vf
