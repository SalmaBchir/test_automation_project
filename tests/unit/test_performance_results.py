"""The documents of the performance campaign (docs/performance) agree with the code and the data.

A performance report is worth reading only if its figures were measured, not typed. The summary is
regenerated from the committed CSV files and must be identical; the test plan must describe the
profiles and criteria that the code really uses; the results must come from those profiles.
"""

from __future__ import annotations

import re
import statistics
from pathlib import Path

from tools.performance import profiles, report
from tools.performance.jtl import ALL_REQUESTS

DOCS = Path(__file__).resolve().parents[2] / "docs" / "performance"
RESULTS = DOCS / "results"


def _plan_rows() -> dict[str, list[str]]:
    """The cells of the profile table of the test plan, by profile name."""
    rows = {}
    for line in (DOCS / "test-plan.md").read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and cells[0] in {p.name for p in profiles.PROFILES}:
            rows[cells[0]] = cells[1:]
    return rows


def test_the_test_plan_describes_every_profile_of_the_code() -> None:
    rows = _plan_rows()
    assert list(rows) == [p.name for p in profiles.PROFILES]
    for profile in profiles.PROFILES:
        expected = [
            profile.kind,
            str(profile.virtual_users),
            str(profile.ramp_up_s),
            str(profile.duration_s),
            str(profile.warmup_s),
            str(profile.repetitions),
        ]
        assert rows[profile.name] == expected, profile.name


def test_the_test_plan_states_the_criteria_of_the_code() -> None:
    text = (DOCS / "test-plan.md").read_text(encoding="utf-8")
    assert f"at most **{profiles.MAX_ERROR_PERCENT:g} %**" in text
    assert f"at most **{profiles.MAX_P95_MS:.0f} ms**" in text
    assert f"more than **{profiles.MAX_ERROR_PERCENT:g} %**" in text
    assert f"exceeds **{report._ms(profiles.STRESS_MAX_P95_MS)} ms**" in text
    assert f"{profiles.THINK_TIME_MS} ms before every request" in text
    assert f"{profiles.SERVER_THREADS} threads" in text


def test_the_summary_is_the_one_generated_from_the_figures() -> None:
    figures = report.read_figures(RESULTS)
    assert (RESULTS / "summary.md").read_text(encoding="utf-8") == report.render_summary(figures)


def test_the_results_come_from_the_profiles_of_the_code() -> None:
    figures = report.read_figures(RESULTS)
    by_name = {p.name: p for p in profiles.PROFILES}
    recorded = {entry["name"]: entry for entry in figures.meta["profiles"]}  # type: ignore[attr-defined]
    assert recorded, "no profile in campaign.json"
    for name, entry in recorded.items():
        profile = by_name[name]
        assert (
            entry["virtual_users"],
            entry["ramp_up_s"],
            entry["duration_s"],
            entry["warmup_s"],
            entry["repetitions"],
        ) == (
            profile.virtual_users,
            profile.ramp_up_s,
            profile.duration_s,
            profile.warmup_s,
            profile.repetitions,
        ), f"{name} was measured with other settings than the ones of the code"
    runs: dict[str, list[int]] = {}
    for row in figures.runs:
        runs.setdefault(row["profile"], []).append(int(row["repetition"]))
    assert {name: sorted(reps) for name, reps in runs.items()} == {
        name: list(range(1, entry["repetitions"] + 1)) for name, entry in recorded.items()
    }


def test_the_results_say_where_they_come_from() -> None:
    meta = report.read_figures(RESULTS).meta
    assert re.fullmatch(r"[0-9a-f]{40}", str(meta["commit"]))
    assert re.fullmatch(
        r"https://github\.com/[\w.-]+/[\w.-]+/actions/runs/\d+", str(meta["workflow_run"])
    )


def test_the_measures_are_possible_ones() -> None:
    figures = report.read_figures(RESULTS)
    for run in figures.runs:
        assert int(run["http_requests"]) > 0, run["profile"]
        assert int(run["iterations"]) > 0, run["profile"]
        for column in (
            "server_cpu_avg_percent",
            "server_cpu_max_percent",
            "jmeter_cpu_avg_percent",
            "machine_cpu_avg_percent",
            "machine_cpu_max_percent",
            "server_memory_max_mb",
        ):
            assert float(run[column]) >= 0, f"{run['profile']} {column}"
        assert float(run["machine_cpu_max_percent"]) <= 100
    for row in figures.measures:
        assert float(row["min_ms"]) <= float(row["median_ms"]) <= float(row["max_ms"]), row["label"]
        assert float(row["p90_ms"]) <= float(row["p95_ms"]) <= float(row["p99_ms"]), row["label"]
        assert float(row["p99_ms"]) <= float(row["max_ms"]), row["label"]
        assert int(row["errors"]) <= int(row["samples"])


def test_the_baseline_has_no_error() -> None:
    """A baseline with a failed request would mean that the plan or the set-up is broken."""
    figures = report.read_figures(RESULTS)
    baseline = [m for m in figures.measures if m["profile"] == "baseline" and m["scope"] == "all"]
    assert baseline
    assert sum(int(m["errors"]) for m in baseline) == 0


def _report_rows(names: set[str], width: int) -> dict[str, list[str]]:
    """The cells of the rows of final-report.md that start with one of the names and have the
    given number of cells (the report has two tables whose rows start with a profile name)."""
    rows = {}
    for line in (DOCS / "final-report.md").read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and cells[0] in names and len(cells) == width:
            rows[cells[0]] = cells[1:]
    return rows


def _profile_names(figures: report.Figures) -> list[str]:
    return [p for p in report._profiles(figures) if not p.startswith("smoke")]


def test_the_final_report_table_matches_the_measures() -> None:
    figures = report.read_figures(RESULTS)
    names = _profile_names(figures)
    rows = _report_rows(set(names), width=6)
    assert list(rows) == names
    for name in names:
        stats = report._rows(figures, name, "all", ALL_REQUESTS)
        assert rows[name] == [
            stats[0]["virtual_users"],
            str(sum(int(r["errors"]) for r in stats)),
            report._ms(report._median(stats, "p95_ms")),
            f"{report._median(stats, 'throughput_per_s'):.1f}",
            report.verdict(figures, name),
        ], name


def test_the_final_report_cpu_cost_per_visit_matches_the_runs() -> None:
    figures = report.read_figures(RESULTS)
    names = _profile_names(figures)
    rows = _report_rows(set(names), width=3)
    assert list(rows) == names
    for name in names:
        runs = [r for r in figures.runs if r["profile"] == name]
        visits = [int(r["iterations"]) / float(r["window_s"]) for r in runs]
        cost_ms = [
            float(r["server_cpu_avg_percent"]) / 100 / v * 1000
            for r, v in zip(runs, visits, strict=True)
        ]
        assert rows[name] == [
            f"{statistics.median(visits):.1f}",
            f"{statistics.median(cost_ms):.0f}",
        ], name


def test_the_final_report_names_the_first_degraded_step_of_the_figures() -> None:
    figures = report.read_figures(RESULTS)
    text = (DOCS / "final-report.md").read_text(encoding="utf-8")
    degraded = [
        p
        for p in _profile_names(figures)
        if report._kind(figures, p) == "stress" and report.verdict(figures, p) == "DEGRADED"
    ]
    expected = degraded[0] if degraded else "none"
    assert f"First degraded step: {expected}" in text


def test_the_final_report_quotes_the_totals_and_the_run_of_the_figures() -> None:
    figures = report.read_figures(RESULTS)
    text = (DOCS / "final-report.md").read_text(encoding="utf-8")
    total = sum(int(m["samples"]) for m in figures.measures if m["scope"] == "all")
    errors = sum(int(m["errors"]) for m in figures.measures if m["scope"] == "all")
    assert errors == 0, "the final report says that no error happened"
    assert f"{report._ms(total)} HTTP requests over {len(figures.runs)} runs" in text
    assert str(figures.meta["workflow_run"]) in text
    assert f"commit `{str(figures.meta['commit'])[:7]}`" in text
