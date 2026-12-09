"""Requirement catalogue: selectors, validation, the pytest plugin, and the real catalogue."""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from framework.errors import ConfigError
from framework.plugins import traceability
from framework.plugins.traceability import (
    REQUIREMENTS_KEY,
    pytest_collection_modifyitems,
    pytest_configure,
)
from framework.traceability import (
    Requirement,
    load_requirements,
    requirements_for,
    selector_matches,
    unmatched_selectors,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = PROJECT_ROOT / "docs" / "test-management" / "requirements.toml"
NODE = "tests/functional/login/test_login_invalid.py::TestLoginInvalid::test_login_wrong_password"


def _requirement(**changes: Any) -> Requirement:  # noqa: ANN401
    fields: dict[str, Any] = {
        "id": "REQ-AUTH-01",
        "area": "Authentication",
        "title": "Login",
        "type": "functional",
        "risk": 6,
        "source": "test",
        "acceptance": "works",
        "tests": ("tests/functional/login",),
    }
    return Requirement(**{**fields, **changes})


@pytest.mark.parametrize(
    ("selector", "expected"),
    [
        ("tests/functional/login", True),  # a folder
        ("tests/functional/login/", True),
        ("tests/functional/login/test_login_invalid.py", True),  # a file
        ("tests/functional/log", False),  # a folder name is matched whole, not as a prefix
        ("tests/functional/login/test_login_invalid.py::test_login_wrong_password", True),
        ("tests/functional/login/test_login_invalid.py::TestLoginInvalid", True),  # a class
        (NODE, True),  # the complete node id
        ("tests/functional/login/test_login_invalid.py::test_login_wrong", False),
        ("tests/functional/login/test_login_valid.py::test_login_wrong_password", False),
    ],
)
def test_selectors_match_folders_files_classes_and_functions(
    selector: str,
    *,
    expected: bool,
) -> None:
    assert selector_matches(selector, NODE) is expected


def test_a_selector_covers_every_parameter_of_a_test() -> None:
    parametrized = "tests/a/test_b.py::test_c[1-chars]"
    assert selector_matches("tests/a/test_b.py::test_c", parametrized)
    assert selector_matches("tests/a/test_b.py::test_c", "tests/a/test_b.py::test_c[x::y]")


def test_priority_and_severity_follow_the_risk() -> None:
    assert [_requirement(risk=risk).priority for risk in (9, 6, 4, 2, 1)] == [
        "High", "High", "Medium", "Low", "Low",
    ]  # fmt: skip
    assert _requirement(risk=6).severity == "critical"
    assert _requirement(risk=4).severity == "normal"
    assert _requirement(risk=2).severity == "minor"


def test_requirements_for_returns_every_requirement_that_selects_the_test() -> None:
    one = _requirement()
    other = _requirement(id="REQ-AUTH-02", tests=(NODE,))
    unrelated = _requirement(id="REQ-REG-01", tests=("tests/functional/register_user",))

    assert requirements_for(NODE, [one, other, unrelated]) == (one, other)


def test_selectors_that_select_nothing_are_reported() -> None:
    requirement = _requirement(tests=("tests/functional/login", "tests/functional/lgoin"))

    assert unmatched_selectors([requirement], [NODE]) == [("REQ-AUTH-01", "tests/functional/lgoin")]


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "requirements.toml"
    path.write_text(textwrap.dedent(body), encoding="utf-8")
    return path


VALID = """
    [[requirement]]
    id = "REQ-AUTH-01"
    area = "Authentication"
    title = "Login"
    type = "functional"
    risk = 6
    source = "test"
    acceptance = "works"
    tests = ["tests/functional/login"]
"""


def test_a_valid_catalogue_is_loaded(tmp_path: Path) -> None:
    (requirement,) = load_requirements(_write(tmp_path, VALID))

    assert requirement == _requirement()
    assert requirement.gap == ""


@pytest.mark.parametrize(
    ("valid", "invalid", "message"),
    [
        ('id = "REQ-AUTH-01"', 'id = "AUTH-1"', "must look like"),
        ('type = "functional"', 'type = "manual"', "type must be one of"),
        ("risk = 6", "risk = 12", "risk must be"),
        ('tests = ["tests/functional/login"]', "tests = []", "lists no test"),
        ('tests = ["tests/functional/login"]', "playwright = []", "lists no test"),
    ],
)
def test_an_invalid_requirement_is_rejected_with_the_reason(
    tmp_path: Path, valid: str, invalid: str, message: str
) -> None:
    with pytest.raises(ConfigError, match=message):
        load_requirements(_write(tmp_path, VALID.replace(valid, invalid)))


def test_a_misspelled_or_missing_field_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="unknown"):
        load_requirements(_write(tmp_path, VALID + 'sourcee = "typo"\n'))
    with pytest.raises(ConfigError, match="missing"):
        load_requirements(_write(tmp_path, VALID.replace('area = "Authentication"\n', "")))


def test_duplicate_ids_and_unreadable_files_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="Duplicate"):
        load_requirements(_write(tmp_path, VALID + VALID))
    with pytest.raises(ConfigError, match=r"invalid TOML"):
        load_requirements(_write(tmp_path, "[[requirement"))
    with pytest.raises(ConfigError, match="Cannot read"):
        load_requirements(tmp_path / "missing.toml")


# -- the pytest plugin ---------------------------------------------------------------------------


class _Item:
    def __init__(self, nodeid: str) -> None:
        self.nodeid = nodeid
        self.marks: list[pytest.MarkDecorator] = []

    def add_marker(self, marker: pytest.MarkDecorator) -> None:
        self.marks.append(marker)


def _config(requirements: list[Requirement], *, strict: bool, exclude: tuple[str, ...]) -> Any:  # noqa: ANN401
    stash = pytest.Stash()
    stash[REQUIREMENTS_KEY] = requirements
    ini = {"traceability_exclude": exclude, "strict_traceability": strict, "requirements_file": "r"}
    return SimpleNamespace(stash=stash, getini=ini.__getitem__)


def test_every_test_is_marked_with_its_requirements() -> None:
    items = [_Item(NODE), _Item("tests/unit/test_x.py::test_y")]
    config = _config([_requirement()], strict=True, exclude=("tests/unit/",))

    pytest_collection_modifyitems(config, cast(list[pytest.Item], items))

    assert [mark.args for mark in items[0].marks] == [("REQ-AUTH-01",)]
    assert items[1].marks == []  # excluded: the framework's own unit test


def test_a_test_without_requirement_stops_the_run_in_strict_mode() -> None:
    orphan = _Item("tests/functional/new_area/test_new.py::test_new[a]")
    config = _config([_requirement()], strict=True, exclude=())

    with pytest.raises(pytest.UsageError, match=r"new_area/test_new.py::test_new\b"):
        pytest_collection_modifyitems(config, cast(list[pytest.Item], [orphan]))


def test_an_orphan_is_tolerated_when_strict_mode_is_off() -> None:
    orphan = _Item("tests/functional/new_area/test_new.py::test_new")

    pytest_collection_modifyitems(
        _config([_requirement()], strict=False, exclude=()), cast(list[pytest.Item], [orphan])
    )

    assert orphan.marks == []


def test_the_plugin_is_idle_without_a_catalogue() -> None:
    config = SimpleNamespace(stash=pytest.Stash(), getini=lambda _name: "")
    orphan = _Item("tests/anything.py::test_it")

    pytest_collection_modifyitems(cast(pytest.Config, config), cast(list[pytest.Item], [orphan]))

    assert orphan.marks == []


def test_configure_loads_the_catalogue_named_by_the_ini_option(tmp_path: Path) -> None:
    _write(tmp_path, VALID)
    lines: list[str] = []
    config = SimpleNamespace(
        stash=pytest.Stash(),
        rootpath=tmp_path,
        getini=lambda _name: "requirements.toml",
        addinivalue_line=lambda _name, line: lines.append(line),
    )

    pytest_configure(cast(pytest.Config, config))

    assert [one.id for one in config.stash[REQUIREMENTS_KEY]] == ["REQ-AUTH-01"]
    assert any(line.startswith("requirement(") for line in lines)
    assert (
        traceability.catalogue_path(cast(pytest.Config, config)) == tmp_path / "requirements.toml"
    )


# -- the real catalogue against the real suite ---------------------------------------------------


@pytest.fixture(scope="module")
def collected_node_ids() -> list[str]:
    """Node ids of every test, as pytest collects them (also proves strict traceability holds)."""
    result = subprocess.run(  # nosec B603
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
        cwd=PROJECT_ROOT, capture_output=True, text=True, check=False, timeout=120,
    )  # fmt: skip
    assert result.returncode == 0, result.stdout + result.stderr
    return [line for line in result.stdout.splitlines() if "::" in line]


def test_every_selector_of_the_catalogue_still_selects_a_test(
    collected_node_ids: list[str],
) -> None:
    dead = unmatched_selectors(load_requirements(CATALOGUE), collected_node_ids)

    assert not dead, f"Selectors that select no test (renamed or deleted?): {dead}"


def test_the_catalogue_covers_every_functional_and_non_functional_test(
    collected_node_ids: list[str],
) -> None:
    requirements = load_requirements(CATALOGUE)
    orphans = {
        nodeid.split("[", 1)[0]
        for nodeid in collected_node_ids
        if not nodeid.startswith("tests/unit/") and not requirements_for(nodeid, requirements)
    }

    assert not orphans, f"Tests that verify no requirement: {sorted(orphans)}"


def test_every_requirement_has_an_acceptance_criterion_and_a_source() -> None:
    for requirement in load_requirements(CATALOGUE):
        assert requirement.acceptance.endswith("."), requirement.id
        assert len(requirement.source) > 5, requirement.id
