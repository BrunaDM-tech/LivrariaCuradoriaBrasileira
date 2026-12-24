"""The documentation stays in step with the repository.

Every relative link in README.md, docs/ and specs/ points to a file that
exists (and to a heading that exists, when it has a #anchor), and every
test is described in docs/testes.md.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOCS = sorted([ROOT / "README.md", *ROOT.glob("docs/**/*.md"), *ROOT.glob("specs/**/*.md")])
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def heading_anchors(path: Path) -> set[str]:
    """The anchors GitHub gives to the headings of a Markdown file."""
    anchors = set()
    in_code = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if in_code or not line.startswith("#"):
            continue
        title = line.lstrip("#").strip().lower()
        # GitHub keeps letters (accents too), digits, spaces and hyphens
        anchors.add(re.sub(r"[^\w\- ]", "", title).replace(" ", "-"))
    return anchors


def relative_links(path: Path):
    text = re.sub(r"(?s)```.*?```", "", path.read_text(encoding="utf-8"))
    for target in LINK.findall(text):
        if not re.match(r"^(https?:|mailto:)", target):
            yield target


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_relative_links_point_to_existing_files(doc):
    broken = []
    for target in relative_links(doc):
        file_part, _, anchor = target.partition("#")
        destination = (doc.parent / file_part).resolve() if file_part else doc
        if not destination.exists():
            broken.append(target)
        elif anchor and destination.suffix == ".md" and anchor not in heading_anchors(destination):
            broken.append(target)
    assert broken == [], f"{doc.relative_to(ROOT)} has broken links: {broken}"


def test_every_test_is_described_in_docs():
    described = (ROOT / "docs" / "testes.md").read_text(encoding="utf-8")
    tests = {
        match
        for path in ROOT.glob("tests/test_*.py")
        for match in re.findall(r"(?m)^def (test_\w+)", path.read_text(encoding="utf-8"))
    }
    missing = sorted(name for name in tests if f"`{name}`" not in described)
    assert missing == [], f"Describe these tests in docs/testes.md: {missing}"
