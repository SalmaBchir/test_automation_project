"""Turn the figures of a campaign (``runs.csv``, ``measures.csv``, ``campaign.json``) into text.

The summary is generated, never edited by hand: a test regenerates it from the committed figures
and fails when the committed text differs.
"""

from __future__ import annotations

import csv
import json
import statistics
from dataclasses import dataclass
from pathlib import Path

from tools.performance.jtl import ALL_REQUESTS
from tools.performance.profiles import (
    JOURNEYS,
    MAX_ERROR_PERCENT,
    MAX_P95_MS,
    REQUESTS,
    STRESS_MAX_P95_MS,
)

Row = dict[str, str]


@dataclass(frozen=True)
class Figures:
    """Everything a campaign measured."""

    runs: list[Row]
    measures: list[Row]
    meta: dict[str, object]


def read_figures(directory: Path) -> Figures:
    """Load the three files of a results directory."""

    def table(name: str) -> list[Row]:
        with (directory / name).open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    meta = json.loads((directory / "campaign.json").read_text(encoding="utf-8"))
    return Figures(table("runs.csv"), table("measures.csv"), meta)


def _number(row: Row, column: str) -> float:
    return float(row[column])


def _profiles(figures: Figures) -> list[str]:
    """Profile names in the order they appear in ``runs.csv`` (smoke profiles last)."""
    seen: list[str] = []
    for row in figures.runs:
        if row["profile"] not in seen:
            seen.append(row["profile"])
    return sorted(seen, key=lambda n: (n.startswith("smoke"), _first_index(figures, n)))


def _first_index(figures: Figures, profile: str) -> int:
    return next(i for i, row in enumerate(figures.runs) if row["profile"] == profile)


def _rows(figures: Figures, profile: str, scope: str, label: str) -> list[Row]:
    return [
        r
        for r in figures.measures
        if r["profile"] == profile and r["scope"] == scope and r["label"] == label
    ]


def _median(rows: list[Row], column: str) -> float:
    return statistics.median(_number(r, column) for r in rows)


def _ms(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ")


def _kind(figures: Figures, profile: str) -> str:
    return next(r["kind"] for r in figures.runs if r["profile"] == profile)


def verdict(figures: Figures, profile: str) -> str:
    """PASS or FAIL against the criteria; OK or DEGRADED for a stress step."""
    rows = _rows(figures, profile, "all", ALL_REQUESTS)
    errors, samples = (
        sum(_number(r, "errors") for r in rows),
        sum(_number(r, "samples") for r in rows),
    )
    error_percent = 100.0 * errors / samples
    p95 = _median(rows, "p95_ms")
    if _kind(figures, profile) == "stress":
        return "DEGRADED" if error_percent > MAX_ERROR_PERCENT or p95 > STRESS_MAX_P95_MS else "OK"
    return "PASS" if error_percent <= MAX_ERROR_PERCENT and p95 <= MAX_P95_MS else "FAIL"


def _profile_table(figures: Figures) -> list[str]:
    lines = [
        "| Profile | Virtual users | Runs | HTTP requests | Errors | Average (ms) | P95 (ms) | "
        "P95 range over the runs (ms) | P99 (ms) | Throughput (requests/s) | Result |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for profile in _profiles(figures):
        rows = _rows(figures, profile, "all", ALL_REQUESTS)
        samples = sum(_number(r, "samples") for r in rows)
        errors = sum(_number(r, "errors") for r in rows)
        p95s = [_number(r, "p95_ms") for r in rows]
        lines.append(
            f"| {profile} | {rows[0]['virtual_users']} | {len(rows)} | {_ms(samples)} | "
            f"{errors:.0f} ({100 * errors / samples:.2f} %) | {_ms(_median(rows, 'average_ms'))} | "
            f"{_ms(statistics.median(p95s))} | {_ms(min(p95s))} to {_ms(max(p95s))} | "
            f"{_ms(_median(rows, 'p99_ms'))} | {_median(rows, 'throughput_per_s'):.1f} | "
            f"{verdict(figures, profile)} |"
        )
    return lines


def _label_table(figures: Figures, scope: str, labels: tuple[str, ...], column: str) -> list[str]:
    profiles = [p for p in _profiles(figures) if not p.startswith("smoke")] or _profiles(figures)
    lines = [
        "| "
        + ("Journey" if scope == "journey" else "Request")
        + " | "
        + " | ".join(profiles)
        + " |",
        "|---|" + "---:|" * len(profiles),
    ]
    for label in labels:
        cells = []
        for profile in profiles:
            rows = _rows(figures, profile, scope, label)
            cells.append(_ms(_median(rows, column)) if rows else "-")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    return lines


def _resources_table(figures: Figures) -> list[str]:
    lines = [
        "| Profile | Application CPU, average (% of one core) | Application CPU, peak | "
        "JMeter CPU, average (% of one core) | Machine CPU, average (% of all cores) | "
        "Machine CPU, peak | Application memory, peak (MB) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    columns = (
        "server_cpu_avg_percent",
        "server_cpu_max_percent",
        "jmeter_cpu_avg_percent",
        "machine_cpu_avg_percent",
        "machine_cpu_max_percent",
        "server_memory_max_mb",
    )
    for profile in _profiles(figures):
        runs = [r for r in figures.runs if r["profile"] == profile]
        cells = [
            f"{statistics.median(_number(r, c) for r in runs):.0f}" if runs[0][c] != "" else "-"
            for c in columns
        ]
        lines.append(f"| {profile} | " + " | ".join(cells) + " |")
    return lines


def _stress_conclusion(figures: Figures) -> list[str]:
    steps = [p for p in _profiles(figures) if _kind(figures, p) == "stress"]
    if not steps:
        return []
    degraded = [p for p in steps if verdict(figures, p) == "DEGRADED"]
    users = {p: next(r["virtual_users"] for r in figures.runs if r["profile"] == p) for p in steps}
    if degraded:
        last_ok = [p for p in steps if p < degraded[0] and verdict(figures, p) == "OK"]
        text = (
            f"The first degraded step is **{degraded[0]}** ({users[degraded[0]]} virtual users)"
            + (
                f"; the last step before it that stayed within the limits is {last_ok[-1]}."
                if last_ok
                else "."
            )
        )
    else:
        text = f"No step was degraded, up to {users[steps[-1]]} virtual users."
    return [text]


def render_summary(figures: Figures) -> str:
    """The text of ``docs/performance/results/summary.md``."""
    meta, machine = figures.meta, figures.meta["machine"]
    tools, server = figures.meta["tools"], figures.meta["server"]
    assert isinstance(machine, dict)  # noqa: S101  # the file is written by this package
    assert isinstance(tools, dict)  # noqa: S101
    assert isinstance(server, dict)  # noqa: S101
    run = (
        f"[{meta['workflow_run']}]({meta['workflow_run']})"
        if meta["workflow_run"]
        else "run on a workstation"
    )
    lines = [
        f"# Results of {meta['campaign']}",
        "",
        "> Generated by `python -m tools.performance report` from `runs.csv`, `measures.csv` and "
        "`campaign.json` in this folder: do not edit by hand. The figures describe the demo "
        "application on the machine below, not a real CRM and not a production capacity.",
        "",
        "## Where and how it ran",
        "",
        "| | |",
        "|---|---|",
        f"| Campaign | {meta['started_at']} to {meta['finished_at']} |",
        f"| Workflow run | {run} |",
        f"| Commit | `{meta['commit']}` |",
        f"| Machine | {machine['system']}, {machine['cpu_cores']} CPU cores, "
        f"{machine['memory_gb']} GB memory "
        f"({machine['runner_image'] or 'not a GitHub-hosted runner'}) |",
        f"| Load generator | Apache JMeter {tools['jmeter']}, {tools['java']} |",
        f"| Application | `{server['command']}` (gunicorn {server['gunicorn']}, "
        f"Flask {server['flask']}), started again before every run |",
        f"| Think time | {meta['think_time_ms']} ms before every request |",
        "",
        "JMeter and the application share the machine: the generator takes part of the CPU the "
        "application could use, and the network between them is the loopback interface.",
        "",
        "## Criteria, decided before the first run",
        "",
        f"* baseline and load profiles: at most {MAX_ERROR_PERCENT:g} % of the HTTP requests fail "
        f"**and** the 95th percentile of all HTTP requests stays at or under {_ms(MAX_P95_MS)} ms "
        "(PASS or FAIL);",
        f"* stress steps: a step is DEGRADED when more than {MAX_ERROR_PERCENT:g} % of the "
        f"requests fail or the 95th percentile exceeds {_ms(STRESS_MAX_P95_MS)} ms "
        "(OK otherwise).",
        "",
        "## Results by profile",
        "",
        "Every figure is computed from the raw JMeter samples of the measured window (the warm-up "
        "of each run is left out; see `test-plan.md`). Average, P95 and P99 are the median of the "
        "values of the runs; requests and errors are totals over the runs.",
        "",
        *_profile_table(figures),
        "",
        *_stress_conclusion(figures),
        "",
        "## 95th percentile by journey (ms)",
        "",
        *_label_table(figures, "journey", JOURNEYS, "p95_ms"),
        "",
        "## 95th percentile by request (ms)",
        "",
        *_label_table(figures, "request", REQUESTS, "p95_ms"),
        "",
        "## Average by request (ms)",
        "",
        *_label_table(figures, "request", REQUESTS, "average_ms"),
        "",
        "## Resources during the measured window",
        "",
        "CPU figures are medians over the runs; 100 % of one core means one core fully used.",
        "",
        *_resources_table(figures),
        "",
    ]
    return (
        "\n".join(line for line in lines if line is not None).replace("\n\n\n", "\n\n").rstrip()
        + "\n"
    )
