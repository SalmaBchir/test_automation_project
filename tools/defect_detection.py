"""Check that the test suite detects deliberately injected defects (mutation testing of the SUT).

A passing suite only proves something if it would fail when the application is broken. For each
defect of the demo app (``demo_app.ALL_DEFECTS``) this script starts the application with that
single defect and runs the tests that are expected to catch it: at least one must fail. A baseline
run on the correct application must stay green, otherwise a "detection" could be a false alarm.

    python -m tools.defect_detection            # every defect
    python -m tools.defect_detection no-csrf-check password-min-7
    python -m tools.defect_detection --json reports/defect-detection.json   # evidence for reports
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess  # nosec B404
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from demo_app import ALL_DEFECTS

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIRST_PORT = 5100

# Defect -> tests that are expected to catch it.
DETECTORS: dict[str, tuple[str, ...]] = {
    "password-min-7": ("tests/functional/register_user/test_register_invalid.py",),
    "duplicate-email": ("tests/functional/register_user/test_already_registered.py",),
    "session-survives-logout": ("tests/functional/session",),
    "reset-link-reusable": ("tests/non_functional/security/test_password_reset_security.py",),
    "no-csrf-check": ("tests/non_functional/security/test_http_hardening.py",),
    "xss-reflected-name": ("tests/non_functional/security/test_injection.py",),
    "login-user-enumeration": (
        "tests/non_functional/security/test_injection.py::test_login_does_not_reveal_whether_an_email_is_registered",
    ),
    "no-cache-control": (
        "tests/non_functional/security/test_http_hardening.py::test_private_pages_are_never_cached",
    ),
    "open-dashboard": ("tests/non_functional/security/test_access_control.py",),
    # defects of the JSON API
    "api-mass-assignment": (
        "tests/api/test_accounts.py::test_fields_the_client_must_not_set_are_ignored",
    ),
    "api-password-hash-exposed": (
        "tests/api/test_response_hardening.py::test_the_account_resource_exposes_no_secret",
    ),
    "api-no-login-throttle": ("tests/api/test_rate_limit.py",),
    "api-reset-user-enumeration": (
        "tests/api/test_password_reset.py::test_a_known_and_an_unknown_address_get_the_same_answer",
    ),
    "api-accepts-any-content-type": (
        "tests/api/test_robustness.py::test_a_body_that_is_not_json_is_refused_with_415",
    ),
    "api-cookie-authentication": (
        "tests/api/test_authorization.py::test_the_session_cookie_of_the_website_does_not_open_the_api",
    ),
    "api-bola": ("tests/api/test_authorization.py",),
    "api-tokens-never-expire": (
        "tests/api/test_sessions.py::test_a_token_expires_after_fifteen_minutes",
        "tests/api/test_password_reset.py::test_a_reset_link_expires_after_one_hour",
    ),
    # Only tests that use both channels can see these two.
    "web-reset-keeps-api-tokens": (
        "tests/integration/api_selenium/test_login_flow.py::"
        "test_a_password_reset_on_the_website_signs_the_api_out",
    ),
    "api-delete-keeps-web-session": (
        "tests/integration/api_selenium/test_login_flow.py::"
        "test_a_new_account_does_not_inherit_the_browser_session_of_a_deleted_one",
    ),
}
# a response that breaks the contract can fail while a fixture prepares the data: pytest reports
# that as an ERROR of the test, which is as much a detection as a FAILED
# the test id may contain spaces (parametrized ids such as "[text-POST /accounts]"), so it runs up
# to pytest's " - " separator or to the end of the line
FAILED_LINE = re.compile(r"^(?:FAILED|ERROR) (.+?)(?: - (.*))?$", re.MULTILINE)


@dataclass(frozen=True)
class Outcome:
    """Result of running the expected detectors against one variant of the application."""

    defect: str
    detected: bool
    first_failure: str
    message: str = ""


def _run_pytest(selection: tuple[str, ...], port: int, defect: str | None) -> tuple[int, str]:
    # COLUMNS: wide enough for pytest to keep the failure message on the "FAILED ..." line
    env = {**os.environ, "BASE_URL": f"http://127.0.0.1:{port}", "COLUMNS": "400"}
    env.pop("DEMO_APP_DEFECTS", None)
    if defect:
        env["DEMO_APP_DEFECTS"] = defect
    env["REPORTS_DIR"] = tempfile.mkdtemp(prefix="defect-detection-")
    command = [
        sys.executable, "-m", "pytest", "--demo-app", "-x", "-q", "-rfE",
        "-p", "no:randomly", "-p", "no:cacheprovider", *selection,
    ]  # fmt: skip
    result = subprocess.run(  # noqa: S603  # nosec B603
        command, cwd=PROJECT_ROOT, env=env, capture_output=True, text=True, check=False
    )
    return result.returncode, result.stdout + result.stderr


def check_baseline(port: int) -> bool:
    """The correct application must pass every selected test."""
    selection = tuple(sorted({path for paths in DETECTORS.values() for path in paths}))
    code, output = _run_pytest(selection, port, defect=None)
    if code != 0:
        print(f"Baseline run failed (exit code {code}):\n{output}", file=sys.stderr)
    return code == 0


def check_defect(defect: str, port: int) -> Outcome:
    """Run the expected detectors against the application with ``defect`` switched on."""
    code, output = _run_pytest(DETECTORS[defect], port, defect)
    if code not in {0, 1}:
        raise RuntimeError(f"pytest could not run for {defect} (exit code {code}):\n{output}")
    failed = FAILED_LINE.search(output)
    if not failed:
        return Outcome(defect, code == 1, "")
    return Outcome(defect, code == 1, failed.group(1), (failed.group(2) or "").strip())


def markdown(outcomes: list[Outcome]) -> str:
    """Table of defects, whether they were caught, and by which test."""
    lines = [
        "| Injected defect | What is wrong | Caught | First failing test |",
        "|---|---|:-:|---|",
    ]
    for outcome in outcomes:
        mark = "yes" if outcome.detected else "**NO**"
        description = ALL_DEFECTS[outcome.defect]
        lines.append(f"| `{outcome.defect}` | {description} | {mark} | `{outcome.first_failure}` |")
    return "\n".join(lines) + "\n"


def to_json(outcomes: list[Outcome]) -> str:
    """Evidence for the defect reports of ``tools.test_management``: one entry per defect."""
    entries = [
        {
            "defect": o.defect, "description": ALL_DEFECTS[o.defect], "detected": o.detected,
            "first_failure": o.first_failure, "message": o.message,
        }
        for o in outcomes
    ]  # fmt: skip
    return json.dumps(entries, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Entry point: exit code 0 only if the baseline is green and every defect is caught."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("defects", nargs="*", choices=[*ALL_DEFECTS, []], default=[])
    parser.add_argument("--json", type=Path, help="also write the outcomes to this JSON file")
    arguments = parser.parse_args(argv)
    chosen = arguments.defects or list(ALL_DEFECTS)

    if not check_baseline(FIRST_PORT):
        return 2
    outcomes = [check_defect(defect, FIRST_PORT + 1 + i) for i, defect in enumerate(chosen)]
    report = markdown(outcomes)
    print(report)
    if arguments.json:
        arguments.json.parent.mkdir(parents=True, exist_ok=True)
        arguments.json.write_text(to_json(outcomes), encoding="utf-8")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(summary).open("a", encoding="utf-8") as handle:
            handle.write("### Defect detection\n\n" + report)
    return 0 if all(outcome.detected for outcome in outcomes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
