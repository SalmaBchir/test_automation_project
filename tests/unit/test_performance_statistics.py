"""The figures of the performance campaign are computed, not typed: check the computation.

These tests use small hand-made JMeter result files whose statistics can be worked out on paper,
the report built from them, the resource probe on a real process and the workflow annotations
that carry the results out of a run.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

import pytest

from tools.performance import __main__ as cli
from tools.performance import campaign, jtl, probe, profiles, report

HEADER = (
    "timeStamp,elapsed,label,responseCode,responseMessage,threadName,dataType,success,"
    "failureMessage,bytes,sentBytes,grpThreads,allThreads,URL,Latency,IdleTime,Connect\n"
)


def _jtl(tmp_path: Path, lines: list[str]) -> Path:
    path = tmp_path / "results.jtl"
    path.write_text(HEADER + "".join(line + "\n" for line in lines), encoding="utf-8")
    return path


def _line(start: int, elapsed: int, label: str, *, ok: bool = True, message: str = "OK") -> str:
    return f'{start},{elapsed},{label},200,"{message}",t,text,{str(ok).lower()},,0,0,1,1,x,0,0,0'


def test_percentile_is_the_nearest_rank() -> None:
    values = list(range(1, 101))
    assert jtl.percentile(values, 95) == 95
    assert jtl.percentile(values, 99) == 99
    assert jtl.percentile([5, 9, 12], 95) == 12  # rank ceil(0.95 * 3) = 3
    assert jtl.percentile([7], 50) == 7


def test_statistics_of_a_label() -> None:
    samples = [
        jtl.Sample(
            start_ms=1000 + 100 * i,
            elapsed_ms=10 * (i + 1),
            label="x",
            success=i != 3,
            is_transaction=False,
        )
        for i in range(10)
    ]
    stats = jtl.compute_stats("x", samples)
    assert (stats.samples, stats.errors, stats.error_percent) == (10, 1, 10.0)
    assert (stats.min_ms, stats.max_ms, stats.median_ms, stats.average_ms) == (10, 100, 55, 55)
    assert (stats.p90_ms, stats.p95_ms, stats.p99_ms) == (90, 100, 100)
    # 10 samples between the start of the first (1000 ms) and the end of the last (1900 + 100 ms)
    assert stats.throughput_per_s == pytest.approx(10.0)


def test_a_result_file_is_read_with_quoted_messages(tmp_path: Path) -> None:
    transaction = "Number of samples in transaction : 2, number of failing samples : 0"
    path = _jtl(
        tmp_path,
        [
            _line(1000, 5, "GET /login"),
            _line(1010, 9, "J1 Consultation", message=transaction),
            _line(1020, 7, "POST /login", ok=False),
        ],
    )
    samples = jtl.read_jtl(path)
    assert [s.label for s in samples] == ["GET /login", "J1 Consultation", "POST /login"]
    assert [s.is_transaction for s in samples] == [False, True, False]
    assert [s.success for s in samples] == [True, True, False]


def test_a_journey_is_recognised_by_its_name_even_without_the_message(tmp_path: Path) -> None:
    path = _jtl(tmp_path, [_line(1000, 5, "J3 Navigation")])
    assert jtl.read_jtl(path)[0].is_transaction


def test_the_warm_up_is_left_out() -> None:
    samples = [
        jtl.Sample(1000 + 1000 * i, 5, "x", success=True, is_transaction=False) for i in range(10)
    ]
    kept = jtl.measured_window(samples, warmup_s=4)
    assert [s.start_ms for s in kept] == [5000 + 1000 * i for i in range(6)]
    assert jtl.measured_window([], warmup_s=4) == []


def test_requests_and_journeys_are_told_apart(tmp_path: Path) -> None:
    transaction = "Number of samples in transaction : 1, number of failing samples : 0"
    path = _jtl(
        tmp_path,
        [
            _line(1000, 10, "GET /login"),
            _line(1000, 10, "J2 Authentication", message=transaction),
            _line(2000, 30, "GET /login"),
        ],
    )
    overall, journeys, requests = jtl.summarise(jtl.read_jtl(path))
    assert overall.samples == 2
    assert [j.label for j in journeys] == ["J2 Authentication"]
    assert [(r.label, r.samples) for r in requests] == [("GET /login", 2)]


def test_profile_names_kinds_and_all_are_understood() -> None:
    assert [p.name for p in profiles.select("baseline")] == ["baseline"]
    assert {p.kind for p in profiles.select("all")} == {"baseline", "load", "stress"}
    assert [p.name for p in profiles.select("smoke,baseline,smoke-load")] == [
        "smoke-baseline",
        "smoke-load",
        "baseline",
    ]
    with pytest.raises(ValueError, match="Unknown profile"):
        profiles.select("typo")


def test_every_run_keeps_a_measured_window() -> None:
    for profile in profiles.PROFILES:
        assert profile.measured_s >= 10, profile.name
        assert profile.ramp_up_s <= profile.warmup_s or profile.ramp_up_s == profile.warmup_s


def _figures(rows: list[tuple[str, str, int, float, int]]) -> report.Figures:
    """Figures made of ``(profile, kind, virtual users, p95, errors)``, 100 requests each."""
    runs: list[dict[str, str]] = []
    measures: list[dict[str, str]] = []
    for profile, kind, users, p95, errors in rows:
        runs.append(
            {
                "profile": profile,
                "kind": kind,
                "virtual_users": str(users),
                "repetition": "1",
                "window_s": "60.0",
                "http_requests": "100",
                "iterations": "10",
                "server_cpu_avg_percent": "50.0",
                "server_cpu_max_percent": "80.0",
                "jmeter_cpu_avg_percent": "5.0",
                "machine_cpu_avg_percent": "30.0",
                "machine_cpu_max_percent": "40.0",
                "server_memory_max_mb": "300.0",
            }
        )
        for scope, labels in (
            ("all", [jtl.ALL_REQUESTS]),
            ("journey", list(profiles.JOURNEYS)),
            ("request", list(profiles.REQUESTS)),
        ):
            measures.extend(
                {
                    "profile": profile,
                    "virtual_users": str(users),
                    "repetition": "1",
                    "scope": scope,
                    "label": label,
                    "samples": "100",
                    "errors": str(errors),
                    "error_percent": str(errors),
                    "average_ms": "20.0",
                    "median_ms": "10.0",
                    "p90_ms": str(p95),
                    "p95_ms": str(p95),
                    "p99_ms": str(p95 + 10),
                    "min_ms": "2",
                    "max_ms": str(p95 + 50),
                    "throughput_per_s": "10.0",
                }
                for label in labels
            )
    meta = {
        "campaign": "PERF-TEST",
        "started_at": "2026-01-01 10:00 UTC",
        "finished_at": "2026-01-01 11:00 UTC",
        "commit": "abc",
        "workflow_run": "",
        "think_time_ms": 500,
        "server": {"command": "gunicorn", "gunicorn": "1", "flask": "3"},
        "machine": {"system": "Linux", "runner_image": "", "cpu_cores": 4, "memory_gb": 16},
        "tools": {"jmeter": "5.6.3", "java": "openjdk version 21", "python": "3.12"},
    }
    return report.Figures(runs, measures, meta)


def test_the_verdict_applies_the_criteria_decided_in_advance() -> None:
    figures = _figures(
        [
            ("baseline", "baseline", 1, 100, 0),
            ("load-5", "load", 5, profiles.MAX_P95_MS + 1, 0),
            ("load-10", "load", 10, 100, 2),  # 2 errors out of 100 requests: 2 %
            ("stress-25", "stress", 25, profiles.STRESS_MAX_P95_MS, 0),
            ("stress-50", "stress", 50, profiles.STRESS_MAX_P95_MS + 1, 0),
        ]
    )
    assert [report.verdict(figures, p) for p in ("baseline", "load-5", "load-10")] == [
        "PASS",
        "FAIL",
        "FAIL",
    ]
    assert [report.verdict(figures, p) for p in ("stress-25", "stress-50")] == ["OK", "DEGRADED"]


def test_the_summary_names_the_first_degraded_step() -> None:
    figures = _figures(
        [
            ("baseline", "baseline", 1, 100, 0),
            ("stress-25", "stress", 25, 100, 0),
            ("stress-50", "stress", 50, profiles.STRESS_MAX_P95_MS + 1, 0),
        ]
    )
    text = report.render_summary(figures)
    assert "The first degraded step is **stress-50** (50 virtual users)" in text
    assert "last step before it that stayed within the limits is stress-25" in text
    assert "PERF-TEST" in text


@pytest.mark.skipif(not probe.available(), reason="needs /proc (Linux)")
def test_the_process_tree_includes_the_children() -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(5)"])
    try:
        tree = probe.process_tree(os.getpid())
        assert os.getpid() in tree
        assert child.pid in tree
    finally:
        child.kill()
        child.wait()


@pytest.mark.skipif(not probe.available(), reason="needs /proc (Linux)")
def test_the_probe_sees_a_busy_process() -> None:
    busy = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import time\nend = time.time() + 2.5\nwhile time.time() < end: pass",
        ]
    )
    resource_probe = probe.ResourceProbe(busy.pid, os.getpid(), interval_s=0.4)
    resource_probe.start()
    busy.wait()
    time.sleep(0.5)
    samples = resource_probe.stop()
    assert samples
    assert max(s.server_cpu_percent for s in samples) > 50
    assert all(0 <= s.machine_cpu_percent <= 100 for s in samples)
    assert max(s.server_memory_mb for s in samples) > 0


def _annotations(commands: list[str]) -> list[dict[str, str]]:
    """What the GitHub API shows of workflow commands: the title and the unescaped message."""
    shown = []
    for command in commands:
        head, message = command.removeprefix("::notice title=").split("::", 1)
        shown.append({"title": head, "message": unquote(message)})
    return shown


def test_results_travel_through_the_annotations_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = "".join(f"row{i},{i * 7919 % 1009},100% of é\n" for i in range(600))
    files = {"runs.csv": "profile,label\n" + rows, "campaign.json": '{"a": 1}\n'}
    for name, content in files.items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    monkeypatch.setattr(cli, "ANNOTATION_LIMIT", 400)
    monkeypatch.setattr(cli, "MAX_ANNOTATIONS", 1000)
    commands = cli.workflow_annotations(cli.pack([tmp_path / n for n in files]))
    assert len(commands) > 1
    assert all("\n" not in command for command in commands)
    shown = _annotations(commands)
    assert all(len(a["message"]) <= 400 for a in shown)
    written = cli.unpack(list(reversed(shown)), tmp_path / "out")  # the order of arrival is free
    assert written == sorted(files)
    for name, content in files.items():
        assert (tmp_path / "out" / name).read_text(encoding="utf-8") == content


def test_incomplete_or_altered_results_are_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = "".join(f"{i},{i * 7919 % 1009}\n" for i in range(600))
    (tmp_path / "runs.csv").write_text("a,b\n" + rows, encoding="utf-8")
    monkeypatch.setattr(cli, "ANNOTATION_LIMIT", 100)
    monkeypatch.setattr(cli, "MAX_ANNOTATIONS", 1000)
    shown = _annotations(cli.workflow_annotations(cli.pack([tmp_path / "runs.csv"])))
    with pytest.raises(SystemExit, match="incomplete"):
        cli.unpack(shown[:-1], tmp_path / "out")
    shown[0] = {**shown[0], "message": "A" + shown[0]["message"][1:]}
    with pytest.raises(SystemExit, match="checksum"):
        cli.unpack(shown, tmp_path / "out")
    with pytest.raises(SystemExit, match="no results"):
        cli.unpack([], tmp_path / "out")


def test_too_many_annotations_are_an_error_not_a_silent_cut(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "runs.csv").write_text("x" * 5000, encoding="utf-8")
    monkeypatch.setattr(cli, "ANNOTATION_LIMIT", 5)
    with pytest.raises(SystemExit, match="annotations"):
        cli.workflow_annotations(cli.pack([tmp_path / "runs.csv"]))


@pytest.mark.skipif(not probe.available(), reason="needs /proc (Linux)")
def test_a_process_that_ends_does_not_make_the_cpu_figure_fall() -> None:
    assert probe._ticks_used({1: 100, 2: 50}, {1: 130}) == 30
    assert probe._ticks_used({}, {7: 4}) == 4  # a process that started in between


def test_the_version_of_jmeter_is_read_from_its_banner(tmp_path: Path) -> None:
    script = tmp_path / "jmeter"
    script.write_text(
        "#!/bin/sh\necho 'a drawing | | 5.6.3'\n"
        "echo 'Copyright (c) 1999-2024 The Apache Software Foundation'\n",
        encoding="utf-8",
    )
    script.chmod(0o755)
    assert campaign._jmeter_version(script) == "5.6.3"  # the one parsing rule
