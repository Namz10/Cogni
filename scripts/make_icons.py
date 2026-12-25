"""Draw the app icon: two lines of a page, one of them highlighted."""

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "frontend" / "public"
SHAPES = (((104, 176, 408, 256), "#f2d45c"), ((136, 208, 376, 224), "#1b1d22"), ((136, 304, 296, 320), "#1b1d22"))  # on a 512 px page

big = Image.new("RGB", (2048, 2048), "#f6f3ec")
for box, colour in SHAPES:
    ImageDraw.Draw(big).rectangle([v * 4 for v in box], fill=colour)
for size in (180, 192, 512):
    big.resize((size, size), Image.Resampling.LANCZOS).save(OUT / f"icon-{size}.png", optimize=True)
rects = "".join(f'<path fill="{c}" d="M{a} {b}H{x}V{y}H{a}z"/>' for (a, b, x, y), c in SHAPES)
(OUT / "icon.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><path fill="#f6f3ec" d="M0 0h512v512H0z"/>{rects}</svg>\n', encoding="utf-8")
