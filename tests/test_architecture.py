"""Module boundaries for the top-level scripts.

import-linter (see .importlinter) checks the packages. main.py and app.py are
single files, which it cannot check, so this test reads their imports instead.
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INTERNALS = ("domain", "repository")


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
            yield from (f"{node.module}.{alias.name}" for alias in node.names)


@pytest.mark.parametrize("script", ["main.py", "app.py"])
def test_scripts_use_only_the_public_api_of_modules(script):
    for name in imported_modules(ROOT / script):
        parts = name.split(".")
        if parts[0] == "modules":
            assert not any(part in INTERNALS for part in parts), (
                f"{script} imports {name}; use the module's api.py instead"
            )
