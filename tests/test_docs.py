"""What the documents point to is there, and the tables have the columns that data/README.md explains."""

import csv
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
DOCS = [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), ROOT / "data" / "README.md"]


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name)
def test_links_inside_the_repository(doc: Path) -> None:
    for link in re.findall(r"\]\(([^)#]+)[^)]*\)", doc.read_text("utf-8")):
        if not re.match(r"https?:", link):
            assert (doc.parent / link).exists(), link


@pytest.mark.parametrize("table", ["days", "ships"])
def test_every_column_is_explained(table: str) -> None:
    said = (ROOT / "data" / "README.md").read_text("utf-8")
    for area in ("anchorage", "lakes"):
        with (ROOT / "data" / area / f"{table}.csv").open() as f:
            for column in next(csv.reader(f)):
                assert f"`{column}`" in said, column
