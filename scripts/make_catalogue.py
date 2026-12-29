"""Build the list of free English books that Cogni can find by name.

Usage: python scripts/make_catalogue.py <pg_catalog.csv.gz>, from https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv.gz
Each line of the result is: number, title, people, and the year the last of its writers died (empty if we can't tell), "s" for literature,
and the title, short title and writers as searches compare them (finder.searchable).
"""

import csv
import gzip
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.domain.titles import last_death, names  # noqa: E402
from app.services.finder import searchable  # noqa: E402

OUT = ROOT / "backend/app/catalogue/english.tsv.gz"


def main(source: Path) -> None:
    lines = []
    with gzip.open(source) as raw:
        for r in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8")):
            if r["Type"] == "Text" and r["Language"] == "en" and r["Title"].strip():
                year = last_death(r["Authors"])
                title, people = " ".join(r["Title"].split()), names(r["Authors"])
                lines.append("\t".join((r["Text#"], title, people, "" if year is None else str(year), "s" if r["LoCC"].startswith("P") else "", *searchable(title, people))))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(gzip.compress("\n".join(lines).encode(), mtime=0))
    print(len(lines), "books,", sum(line.split("\t")[3] != "" for line in lines), "with every writer's dates,", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
