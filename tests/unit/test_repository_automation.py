"""The automation of the repository itself: workflows and Dependabot.

Both are configuration that nobody runs by hand, so a mistake stays unseen for weeks.
These tests read the files and fail when a rule that was decided is no longer true.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
SKIPPED_FOLDERS = {"node_modules", ".venv", "venv", ".git"}


def _steps(workflow: Path) -> list[dict[str, Any]]:
    jobs = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]
    return [step for job in jobs.values() for step in job.get("steps", [])]


def _dependabot() -> dict[str, Any]:
    loaded = yaml.safe_load((ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _folders_with(*patterns: str) -> set[str]:
    folders = set()
    for pattern in patterns:
        for found in ROOT.rglob(pattern):
            if SKIPPED_FOLDERS.isdisjoint(found.relative_to(ROOT).parts):
                folders.add("/" + found.parent.relative_to(ROOT).as_posix().replace(".", ""))
    return {folder.rstrip("/") or "/" for folder in folders}


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda path: path.name)
def test_no_workflow_keeps_the_token_after_checkout(workflow: Path) -> None:
    """No job pushes, so no job needs the token to stay in the checked-out repository."""
    for step in _steps(workflow):
        if str(step.get("uses", "")).startswith("actions/checkout@"):
            assert step.get("with", {}).get("persist-credentials") is False, workflow.name


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda path: path.name)
def test_no_workflow_pushes_to_the_repository(workflow: Path) -> None:
    """The rule above holds because nothing pushes; this fails first if that changes."""
    assert "git push" not in workflow.read_text(encoding="utf-8")


def test_dependabot_ignores_the_major_versions_of_typescript() -> None:
    """typescript-eslint accepts TypeScript up to 6.0, so TypeScript 7 breaks the install."""
    npm = next(u for u in _dependabot()["updates"] if u["package-ecosystem"] == "npm")
    rule = {"dependency-name": "typescript", "update-types": ["version-update:semver-major"]}
    assert rule in npm["ignore"]


def test_dependabot_watches_every_folder_with_a_manifest() -> None:
    watched: dict[str, set[str]] = {}
    for update in _dependabot()["updates"]:
        folders = update.get("directories") or [update["directory"]]
        watched[update["package-ecosystem"]] = set(folders)

    assert _folders_with("package.json") <= watched["npm"]
    assert _folders_with("requirements*.txt", "pyproject.toml") <= watched["pip"]
    assert {"/", "/.github/actions/setup-playwright"} <= watched["github-actions"]
    for ecosystem, folders in watched.items():
        for folder in folders:
            assert (ROOT / folder.lstrip("/")).is_dir(), f"{ecosystem}: {folder} does not exist"


def test_the_browser_job_leaves_the_unit_tests_to_their_own_jobs() -> None:
    """Its last log line is then the figure of the README, without the unit tests added."""
    steps = _steps(ROOT / ".github" / "workflows" / "ci.yml")
    run = next(step["run"] for step in steps if step.get("name") == "Run the browser suite")
    assert "--ignore=tests/unit" in run


def test_dependabot_auto_merge_only_touches_patch_and_minor_updates() -> None:
    """A major update is reviewed by a person; nothing but Dependabot's own pull requests merge."""
    path = ROOT / ".github" / "workflows" / "dependabot-auto-merge.yml"
    job = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]["auto-merge"]
    assert job["if"] == "github.actor == 'dependabot[bot]'"
    merge = next(step for step in job["steps"] if "gh pr merge" in step.get("run", ""))
    assert "semver-patch" in merge["if"]
    assert "semver-minor" in merge["if"]
    assert "semver-major" not in merge["if"]
    assert "--auto" in merge["run"]
