"""Command line: ``python -m tools.test_management``.

Reads the run log of the last test run and writes the test-management documents next to the
catalogue of requirements. Run the tests first (``pytest --demo-app``); the log is
``reports/results.json``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools.test_management.defects import (
    DEFECTS_PATH,
    DETECTION_PATH,
    defect_report,
    load_defects,
    load_detection,
)
from tools.test_management.markdown import (
    PLAYWRIGHT_RESULTS_PATH,
    RESULTS_PATH,
    execution_report,
    summary_report,
)
from tools.test_management.model import ResultsError, load_results
from tools.test_management.playwright import with_playwright
from tools.test_management.workbook import write_test_cases, write_traceability

ROOT = Path(__file__).resolve().parent.parent.parent
OUTPUT = "docs/test-management"


def main(argv: list[str] | None = None) -> int:
    """Generate the documents; exit code 0 on success, 2 when the inputs cannot be used."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("--results", type=Path, default=ROOT / RESULTS_PATH)
    parser.add_argument("--output", type=Path, default=ROOT / OUTPUT)
    parser.add_argument(
        "--playwright",
        nargs="?",
        type=Path,
        const=ROOT / PLAYWRIGHT_RESULTS_PATH,
        help=f"also include the Playwright results (JSON reporter; default file: "
        f"{PLAYWRIGHT_RESULTS_PATH})",
    )
    parser.add_argument(
        "--defects",
        nargs="?",
        type=Path,
        const=ROOT / DETECTION_PATH,
        help=f"also write defect-report-examples.md from a defect-injection run "
        f"(default file: {DETECTION_PATH})",
    )
    arguments = parser.parse_args(argv)
    try:
        results = load_results(arguments.results)
        if arguments.playwright:
            results = with_playwright(results, arguments.playwright)
        output: Path = arguments.output
        output.mkdir(parents=True, exist_ok=True)
        (output / "test-execution-report.md").write_text(execution_report(results), "utf-8")
        (output / "test-summary.md").write_text(summary_report(results), "utf-8")
        write_test_cases(results, output / "test-cases.xlsx")
        write_traceability(results, output / "requirements-traceability.xlsx")
        written = [
            "test-execution-report.md", "test-summary.md", "test-cases.xlsx",
            "requirements-traceability.xlsx",
        ]  # fmt: skip
        if arguments.defects:
            report = defect_report(
                results,
                load_defects(ROOT / DEFECTS_PATH),
                load_detection(arguments.defects),
            )
            (output / "defect-report-examples.md").write_text(report, "utf-8")
            written.append("defect-report-examples.md")
    except ResultsError as error:
        print(error, file=sys.stderr)
        return 2
    print(f"Wrote {', '.join(written)} to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
