"""Live end-to-end check on a deployed Preview: demo login, one English and one Hindi page, checked ideas.

Usage: python scripts/e2e_capture.py <address>, where the address is http://127.0.0.1:8000 or a Preview. Costs about Rs 1.
On a local server it also prints the saved rows. A Preview has its own database, so look in `vercel logs` for the
Blob PUT and delete. Previews sit behind Vercel's login, so requests go through `vercel curl`.
"""

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
JAR = ROOT / "scratch" / f"e2e_cookies_{len(sys.argv[1])}.txt"  # so a local and a Preview run can overlap
BASE = sys.argv[1].rstrip("/") + "/api/v1"
LOCAL = "127.0.0.1" in BASE
VERCEL = shutil.which("vercel.cmd") or shutil.which("vercel") or sys.exit("vercel CLI not found")


def call(path: str, *args: str, body: dict | None = None) -> dict:
    extra: list[str] = []
    if body is not None:  # cmd.exe mangles quotes, so send JSON from a file
        f = JAR.with_suffix(".json")
        f.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
        extra = ["-H", "Content-Type: application/json", "--data-binary", f"@{f}"]
    start = ["curl", BASE + path, "-s"] if LOCAL else [VERCEL, "curl", BASE + path, "--yes", "--", "-s"]
    out = subprocess.run([*start, "-b", str(JAR), "-c", str(JAR), "-H", "X-Cogni-Request: 1", *extra, *args],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
    try:
        reply = json.loads(out[out.index("{"):])
    except ValueError:
        sys.exit(f"{path}: not JSON: {out[:300]!r}")
    if "error" in reply:
        sys.exit(f"{path}: {reply['error']}")
    return reply


def query(sql: str, *params):
    with psycopg.connect(dotenv_values(ROOT / ".env")["DATABASE_URL_DIRECT"], row_factory=dict_row) as conn:
        return conn.execute(sql, params).fetchall()


def capture(book: dict, page_from: int, page_to: int, image: str, page_no: int) -> None:
    session = call("/sessions", body={"book_id": book["id"], "page_from": page_from, "page_to": page_to})
    started = time.time()
    sent = call(f"/sessions/{session['id']}/pages", "-F", f"files=@{ROOT / 'eval' / 'pages' / image}", "-F", f"page_nos={page_no}")
    stored = "" if not LOCAL else query("SELECT path IS NOT NULL AS in_blob, remote_job_id IS NOT NULL AS has_job FROM page_assets WHERE session_id = %s", session["id"])
    print(f"\n## {image}\nafter upload ({time.time() - started:.1f} s):", sent["state"], sent["step"], stored)
    while (s := call(f"/sessions/{session['id']}/status"))["state"] == "capturing" and time.time() - started < 120:
        time.sleep(1.5)
    print(f"finished ({time.time() - started:.1f} s, including the CLI's own delay):", s)
    if not LOCAL:
        return
    print("pages:", query("SELECT page_no, status, path, ocr_text IS NOT NULL AS has_text, purge_after - created_at AS keep_for FROM page_assets WHERE session_id = %s", session["id"]))
    print("session:", query("SELECT pages_counted, verified_pages, keyterms FROM reading_sessions WHERE id = %s", session["id"]))
    for i in query("SELECT page_no, origin, importance, in_queue, text, quote, cue, verify_score FROM ideas WHERE session_id = %s", session["id"]):
        print("idea:", i)
    print("trace:", [t["summary"] for t in query("SELECT summary FROM agent_traces WHERE session_id = %s ORDER BY id", session["id"])])
    for c in query("""SELECT purpose, product, count(*) AS n, round(sum(est_inr)::numeric, 5) AS inr, percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms)::int AS ms,
                      array_agg(DISTINCT status) AS statuses FROM api_calls WHERE session_id = %s GROUP BY 1, 2 ORDER BY 1""", session["id"]):
        print("api:", c)


JAR.unlink(missing_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
print("health:", call("/health"))
print("demo:", call("/auth/demo", body={})["is_demo"])
english = call("/today")["active_book"]
capture(english, 41, 52, "01_meditations_en.jpg", 43)
hindi = call("/books", body={"title": "पढ़ना और याद रखना", "book_lang": "hi-IN"})
capture(hindi, 5, 9, "05_hindi_essay_hi.jpg", 7)
today = call("/today")
print("\ntoday:", today["streak"], "next page:", today["next_page"])
JAR.unlink(missing_ok=True)
