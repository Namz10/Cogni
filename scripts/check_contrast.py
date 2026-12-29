"""WCAG contrast of every colour pair the interface uses, read from the stylesheet, in light and dark."""

import re
import sys
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "frontend" / "src" / "styles" / "base.css").read_text(encoding="utf-8")
PAIRS = r"--(\w+): light-dark\((#\w{6}), (#\w{6})\)"
TOKENS = {n: v for n, *v in reversed(re.findall(PAIRS, CSS.split("/* Whose screen this is */")[0]))}
WORLDS = {"home": TOKENS} | {name: TOKENS | {n: v for n, *v in re.findall(PAIRS, block)} for name, block in re.findall(r'data-world="(\w+)"\][^{]*\{(.*?)\n\}', CSS, re.S)}
FLAT = dict(re.findall(r"--(\w+): (#\w{6});", CSS))
# Full blocks of colour, a little quieter by night: words on them, and the button with its label.
SOLID = [("#2f1a4d", shade) for c in ("coral", "teal", "marigold") for shade in TOKENS[c]] + [("#ffffff", FLAT["indigo"]), ("#ffffff", FLAT["grape"]), ("#ffffff", "#2f1a4d"), ("#e0d0ff", "#45208f"), ("#2f1a4d", "#fffdf8"), ("#62527a", "#fffdf8")]
TEXT = [(t, b, 4.5) for b in ("paper", "leaf") for t in ("ink", "pencil", "violet", "kept", "mixed")] + [("ink", "field", 4.5), ("ink", "well", 4.5), ("ink", "mark", 4.5), ("paper", "violet", 4.5)]
SHAPES = [("edge", "paper", 3.0), ("edge", "leaf", 3.0), ("violet", "field", 3.0), ("violet", "well", 3.0)]  # borders, progress and the microphone


def luminance(colour: str) -> float:
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


checks = [(f"{world:5} {name:5} {front} on {back}", ratio(tokens[front][mode], tokens[back][mode]), needed)
          for world, tokens in WORLDS.items() for mode, name in enumerate(("light", "dark")) for front, back, needed in TEXT + SHAPES]
checks += [(f"block       {front} on {back}", ratio(front, back), 4.5) for front, back in SOLID]
for what, found, needed in checks:
    print(f"{'ok  ' if found >= needed else 'FAIL'} {what}: {found:.2f}")
print(f"{sum(found >= needed for _, found, needed in checks)} of {len(checks)} pass")
sys.exit(any(found < needed for _, found, needed in checks))
