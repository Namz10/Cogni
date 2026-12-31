"""domain/ must import no framework, database or SDK."""

import ast
from pathlib import Path

DOMAIN = Path(__file__).parents[1] / "app" / "domain"
ALLOWED = {"__future__", "collections", "dataclasses", "datetime", "html", "difflib", "re", "typing", "unicodedata", "zoneinfo", "rapidfuzz", "fsrs", "math", "app"}


def test_domain_imports_only_pure_modules():
    for path in DOMAIN.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) else []
            for name in names:
                assert name.split(".")[0] in ALLOWED, f"{path.name} imports {name}"
                assert not name.startswith("app") or name.startswith("app.domain"), f"{path.name} imports {name}"
