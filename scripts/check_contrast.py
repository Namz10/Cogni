"""WCAG contrast of every colour pair the interface uses, read from the stylesheet, in light and dark."""

import re
import sys
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "frontend" / "src" / "styles" / "base.css").read_text(encoding="utf-8")
TOKENS = {n: v for n, *v in re.findall(r"--(\w+): light-dark\((#\w{6}), (#\w{6})\)", CSS)}
TEXT = [(t, b, 4.5) for b in ("paper", "leaf") for t in ("ink", "pencil", "violet", "kept", "mixed")] + [("ink", "field", 4.5), ("ink", "well", 4.5), ("ink", "mark", 4.5), ("paper", "violet", 4.5)]
SHAPES = [("edge", "paper", 3.0), ("edge", "leaf", 3.0), ("violet", "field", 3.0), ("violet", "well", 3.0)]  # borders, progress and the microphone


def luminance(colour: str) -> float:
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


failed = False
for mode, name in enumerate(("light", "dark")):
    for front, back, needed in TEXT + SHAPES:
        high, low = sorted((luminance(TOKENS[front][mode]), luminance(TOKENS[back][mode])), reverse=True)
        ratio = (high + 0.05) / (low + 0.05)
        failed |= ratio < needed
        print(f"{'ok  ' if ratio >= needed else 'FAIL'} {name:5} {front} on {back}: {ratio:.2f}")
sys.exit(failed)
