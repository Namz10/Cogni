"""Cut the logo to its circle, and make the app's icons from it."""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PUBLIC, BRAND = ROOT / "frontend" / "public", ROOT / "docs" / "brand"
FIELD = "#dfcdf2"  # the logo's own background, so an icon has no visible edge

source = Image.open(BRAND / "logo-source.webp").convert("RGB")
side = source.width
mask = Image.new("L", (side * 4, side * 4))
ImageDraw.Draw(mask).ellipse([14 * 4, 12 * 4, 1012 * 4, 1010 * 4], fill=255)  # just inside the drawn circle, so no white fringe
logo = source.convert("RGBA")
logo.putalpha(mask.resize((side, side), Image.Resampling.LANCZOS))
logo = logo.crop(logo.getbbox())

logo.resize((640, 640), Image.Resampling.LANCZOS).save(BRAND / "logo.png", optimize=True)
logo.resize((720, 720), Image.Resampling.LANCZOS).save(PUBLIC / "logo.webp", quality=86, method=6)
logo.resize((112, 112), Image.Resampling.LANCZOS).save(PUBLIC / "logo-small.webp", quality=88, method=6)
logo.resize((64, 64), Image.Resampling.LANCZOS).save(PUBLIC / "favicon.png", optimize=True)
for size in (180, 192, 512):  # square and opaque: phones cut their own shape
    icon = Image.new("RGB", (size, size), FIELD)
    small = logo.resize((size, size), Image.Resampling.LANCZOS)
    icon.paste(small, (0, 0), small)
    icon.save(PUBLIC / f"icon-{size}.png", optimize=True)
inner = logo.resize((410, 410), Image.Resampling.LANCZOS)  # inside the 80% that a mask always keeps
maskable = Image.new("RGB", (512, 512), FIELD)
maskable.paste(inner, (51, 51), inner)
maskable.save(PUBLIC / "icon-maskable.png", optimize=True)
print({p.name: f"{p.stat().st_size / 1024:.0f} KB" for p in (*PUBLIC.glob("*.png"), *PUBLIC.glob("*.webp"), BRAND / "logo.png")})
