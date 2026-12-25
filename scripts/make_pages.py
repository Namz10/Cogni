"""Typeset eval passages as page images, using headless Edge/Chrome because it shapes Devanagari correctly.

Pillow wheels without Raqm cannot. Usage: python scripts/make_pages.py
"""

import html
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from _common import PAGES, PASSAGES
from PIL import Image, ImageChops, ImageFilter

BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe", "google-chrome", "chromium"]
W, H = 1000, 1400


def render(txt: Path, browser: str) -> str:
    paras = "".join(f"<p>{html.escape(p)}</p>" for p in txt.read_text(encoding="utf-8").strip().split("\n\n"))
    css = (f"body{{margin:0;width:{W}px;height:{H}px;background:#f4efe3;color:#1c1a17;font:23px/1.5 Georgia,'Nirmala UI',serif}}"
           "main{padding:80px 90px}p{margin:0 0 14px;text-align:justify}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page, png = Path(tmp, "p.html"), Path(tmp, "p.png")
        page.write_text(f"<!doctype html><meta charset=utf-8><style>{css}</style><main>{paras}</main>", encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/u",
                        f"--window-size={W},{H}", f"--screenshot={png}", page.as_uri()],
                       check=True, capture_output=True, timeout=40)
        img = Image.open(png).convert("RGB")
        img.load()
    # Mild camera-like damage: tilt, soft focus, light falling off to one side.
    img = img.rotate(1.1, expand=False, fillcolor=(90, 84, 76), resample=Image.Resampling.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    shade = Image.linear_gradient("L").rotate(90).resize(img.size).point(lambda v: 185 + v * 70 // 255)
    img = ImageChops.multiply(img, Image.merge("RGB", (shade,) * 3))
    out = PAGES / f"{txt.stem}.jpg"
    img.save(out, quality=82)
    return f"{out.name} {out.stat().st_size // 1024} KB"


if __name__ == "__main__":
    exe = next(b for b in BROWSERS if Path(b).exists() or shutil.which(b))
    PAGES.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        print(*pool.map(lambda t: render(t, exe), sorted(PASSAGES.glob("0*.txt"))), sep="\n")
