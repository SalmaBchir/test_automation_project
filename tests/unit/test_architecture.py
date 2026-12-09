"""Architecture guard: layers may only depend on the layers below them.

    tests  ->  crm  ->  framework          demo_app and tools stand alone

``framework`` is application-agnostic (it could test another web app), ``crm`` knows the
system under test, and the demo application must never import the test code that checks it.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# layer -> top-level packages it must NOT import
FORBIDDEN_IMPORTS = {
    "framework": {"crm", "tests", "demo_app", "tools"},
    "crm": {"tests", "demo_app", "tools"},
    "demo_app": {"framework", "crm", "tests", "tools"},
    "tools": {"framework", "crm", "tests"},
}


def _imported_packages(source: Path) -> set[str]:
    packages: set[str] = set()
    for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            packages.add(node.module.split(".")[0])
        elif isinstance(node, ast.Import):
            packages.update(alias.name.split(".")[0] for alias in node.names)
    return packages


@pytest.mark.parametrize("layer", sorted(FORBIDDEN_IMPORTS))
def test_a_layer_never_imports_the_layers_above_it(layer: str) -> None:
    violations = [
        f"{path.relative_to(PROJECT_ROOT)} imports {', '.join(sorted(bad))}"
        for path in sorted((PROJECT_ROOT / layer).rglob("*.py"))
        if (bad := _imported_packages(path) & FORBIDDEN_IMPORTS[layer])
    ]
    assert not violations, "\n".join(violations)


def test_the_guard_sees_forbidden_imports(tmp_path: Path) -> None:
    """The scanner itself is tested: a module importing upwards is reported."""
    module = tmp_path / "bad.py"
    module.write_text("from crm.urls import Urls\nimport tests.conftest\n", encoding="utf-8")

    assert _imported_packages(module) == {"crm", "tests"}


def test_no_stray_top_level_package_is_left_behind() -> None:
    """The old ``utils`` and ``pages`` packages must not come back."""
    assert not (PROJECT_ROOT / "utils").exists()
    assert not (PROJECT_ROOT / "pages").exists()
