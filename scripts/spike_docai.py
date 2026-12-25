"""Spike 1: doc_ai.parse on a 2-page English PDF and a Hindi image; get_results() vs ZIP; language and model."""

import io
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import img2pdf
from _common import PAGES, PASSAGES, attempt, client, save
from rapidfuzz import fuzz

TERMINAL = {"completed", "partially_completed", "failed", "rejected"}


def norm(s: str) -> str:
    return " ".join(s.split())


def main() -> None:
    c = client()
    en = [PAGES / "01_meditations_en.jpg", PAGES / "02_walden_en.jpg"]
    pdf = img2pdf.convert([p.read_bytes() for p in en])
    hi = (PAGES / "05_hindi_essay_hi.jpg").read_bytes()
    truth_en = [norm((PASSAGES / f"{p.stem}.txt").read_text(encoding="utf-8")) for p in en]
    truth_hi = [norm((PASSAGES / "05_hindi_essay_hi.txt").read_text(encoding="utf-8"))]
    jobs = {
        "en_pdf_json": (("pages.pdf", pdf, "application/pdf"), {"language": "en-IN", "output_format": "json"}, truth_en),
        "hi_image_md": (("page.jpg", hi, "image/jpeg"), {"language": "hi-IN", "output_format": "md"}, truth_hi),
        "hi_no_language": (("page.jpg", hi, "image/jpeg"), {"output_format": "md"}, truth_hi),
        "model_sarvam-vision": (("page.jpg", hi, "image/jpeg"), {"language": "hi-IN", "output_format": "md", "model": "sarvam-vision"}, truth_hi),
        "model_sarvam-vision-v1": (("page.jpg", hi, "image/jpeg"), {"language": "hi-IN", "output_format": "md", "model": "sarvam-vision-v1"}, truth_hi),
    }

    def run(job) -> dict:
        file, opts, truth = job
        started = time.perf_counter()
        accepted, submit_ms, err = attempt(lambda: c.doc_ai.parse(file=[file], **opts))
        if err:
            return {"submit_ms": submit_ms, "error": err}
        early = attempt(lambda: c.doc_ai.get_results(job_id=accepted.job_id))[2]
        while (st := c.doc_ai.get_status(job_id=accepted.job_id)).status not in TERMINAL:
            if time.perf_counter() - started > 60:
                return {"submit_ms": submit_ms, "error": f"still {st.status} after 60 s"}
            time.sleep(1.5)
        total_ms = round((time.perf_counter() - started) * 1000)
        if st.status not in ("completed", "partially_completed"):
            return {"submit_ms": submit_ms, "error": f"{st.status}: {st.error}"}
        res, results_ms, rerr = attempt(lambda: c.doc_ai.get_results(job_id=accepted.job_id))
        if rerr:
            return {"submit_ms": submit_ms, "error": rerr}
        pages = [norm(" ".join(b.text for b in sorted(p.blocks, key=lambda b: b.reading_order) if b.text)) for p in res.documents[0].pages]
        zipped = time.perf_counter()
        url = c.doc_ai.get_download_url(job_id=accepted.job_id).url
        with urllib.request.urlopen(url, timeout=30) as r, zipfile.ZipFile(io.BytesIO(r.read())) as z:
            names = z.namelist()
        return {"submit_ms": submit_ms, "total_ms": total_ms, "status": st.status, "usage": st.usage.model_dump() if st.usage else None,
                "results_before_done": (early or "no error")[:120],
                "get_results_ms": results_ms, "zip_ms": round((time.perf_counter() - zipped) * 1000), "zip_files": names,
                "language_read_as": res.documents[0].language,
                "layout_tags": sorted({b.layout_tag for p in res.documents[0].pages for b in p.blocks}),
                "char_similarity": [round(fuzz.ratio(a, b), 2) for a, b in zip(pages, truth)], "text_start": [p[:160] for p in pages]}

    with ThreadPoolExecutor(5) as pool:
        results = dict(zip(jobs, pool.map(run, jobs.values())))
    pages_billed = sum((r.get("usage") or {}).get("pages_succeeded") or 0 for r in results.values())
    save("docai", {
        "english_pdf_two_pages": len(results["en_pdf_json"].get("char_similarity", [])) == 2,
        "english_accurate": min(results["en_pdf_json"].get("char_similarity") or [0]) >= 95,
        "hindi_accurate": min(results["hi_image_md"].get("char_similarity") or [0]) >= 90,
    }, {"source": "typeset pages with mild simulated camera damage, not phone photos", "results": results, "est_inr": pages_billed * 0.5})


if __name__ == "__main__":
    main()
