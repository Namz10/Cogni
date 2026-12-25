"""Fail if any secret value from .env appears in staged changes, history or the built web app. Prints names only."""

import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


places = {"staged": git("diff", "--cached"), "history": git("log", "-p", "--all"),
          "dist": b"".join(p.read_bytes() for p in (ROOT / "frontend" / "dist").rglob("*") if p.is_file())}
secrets = {k: v for k, v in dotenv_values(ROOT / ".env").items() if v and any(t in k for t in ("KEY", "SECRET", "TOKEN", "DATABASE_URL"))}
if not secrets:
    sys.exit("no secrets found in .env, so nothing was checked")
found = [f"{name} in {place}" for name, value in secrets.items() for place, data in places.items() if value.encode() in data]
sys.exit(f"SECRET FOUND: {found}" if found else print(f"clean: {len(secrets)} secrets, {', '.join(places)}"))
