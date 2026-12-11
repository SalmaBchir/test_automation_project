"""Run the campaign: start the application, create the accounts, run JMeter, record the figures.

For every run the application is started again with an empty memory, so no run inherits the
sessions or the cache of the previous one. The runs of the repetitions are interleaved (profile A,
B, C, then A, B, C again) so that a slow moment of the machine does not hit one profile only.
"""

from __future__ import annotations

import csv
import json
import os
import platform
import re
import shutil
import statistics
import subprocess  # nosec B404 - the campaign starts the application and JMeter on purpose
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import requests

from tools.performance import jtl, probe
from tools.performance.profiles import (
    CAMPAIGN_ID,
    PLAN_FILE,
    REPO_ROOT,
    SERVER_THREADS,
    THINK_TIME_MS,
    Profile,
)
from tools.performance.seed import DATA_FILE, read_users, seed_users

RUN_COLUMNS = [
    "profile",
    "kind",
    "virtual_users",
    "repetition",
    "window_s",
    "http_requests",
    "iterations",
    "server_cpu_avg_percent",
    "server_cpu_max_percent",
    "jmeter_cpu_avg_percent",
    "machine_cpu_avg_percent",
    "machine_cpu_max_percent",
    "server_memory_max_mb",
]
MEASURE_COLUMNS = [
    "profile",
    "virtual_users",
    "repetition",
    "scope",
    "label",
    "samples",
    "errors",
    "error_percent",
    "average_ms",
    "median_ms",
    "p90_ms",
    "p95_ms",
    "p99_ms",
    "min_ms",
    "max_ms",
    "throughput_per_s",
]
LAST_JOURNEY = "J5 Logout"


@dataclass
class Results:
    """The rows written to ``runs.csv`` and ``measures.csv``."""

    runs: list[dict[str, str | int | float]] = field(default_factory=list)
    measures: list[dict[str, str | int | float]] = field(default_factory=list)

    def write(self, directory: Path) -> None:
        """Write both files (rewritten after every run, so a failure keeps what was measured)."""
        directory.mkdir(parents=True, exist_ok=True)
        for name, columns, rows in (
            ("runs.csv", RUN_COLUMNS, self.runs),
            ("measures.csv", MEASURE_COLUMNS, self.measures),
        ):
            with (directory / name).open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)


def log(message: str) -> None:
    """A progress line with the time, for the log of the workflow."""
    print(f"[{datetime.now(UTC):%H:%M:%S}] {message}", flush=True)


@contextmanager
def running_server(port: int, log_file: Path) -> Iterator[subprocess.Popen[bytes]]:
    """The demo application under Gunicorn: one worker (its data lives in memory), many threads."""
    command = [
        sys.executable,
        "-m",
        "gunicorn",
        "demo_app:create_app()",
        "--bind",
        f"127.0.0.1:{port}",
        "--workers",
        "1",
        "--threads",
        str(SERVER_THREADS),
        "--worker-class",
        "gthread",
        "--log-level",
        "warning",
    ]
    with log_file.open("wb") as output:
        server = subprocess.Popen(  # noqa: S603  # nosec B603 - fixed command, no user input
            command, cwd=REPO_ROOT, stdout=output, stderr=subprocess.STDOUT
        )
        try:
            _wait_until_ready(f"http://127.0.0.1:{port}/login", server)
            yield server
        finally:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def _wait_until_ready(url: str, server: subprocess.Popen[bytes], timeout_s: float = 30) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError(
                f"the application stopped at start-up (exit code {server.returncode})"
            )
        try:
            if requests.get(url, timeout=2).status_code == requests.codes.ok:
                return
        except requests.ConnectionError:
            time.sleep(0.3)
    raise RuntimeError(f"the application did not answer on {url} within {timeout_s:.0f} s")


def jmeter_command(
    jmeter: Path, profile: Profile, port: int, jtl_file: Path, log_file: Path
) -> list[str]:
    """The non-GUI JMeter command line of one run."""
    return [
        str(jmeter),
        "-n",
        "-t",
        str(PLAN_FILE),
        "-l",
        str(jtl_file),
        "-j",
        str(log_file),
        "-Jhost=127.0.0.1",
        f"-Jport={port}",
        f"-Jthreads={profile.virtual_users}",
        f"-Jrampup={profile.ramp_up_s}",
        f"-Jduration={profile.duration_s}",
        f"-Jthink_ms={THINK_TIME_MS}",
        f"-Jusers_file={DATA_FILE}",
        "-Jjmeter.save.saveservice.output_format=csv",
    ]


@dataclass(frozen=True)
class Settings:
    """How a campaign is run, whatever the profile."""

    jmeter: Path
    out_dir: Path
    port: int
    html: bool


def run_once(
    profile: Profile, repetition: int, settings: Settings
) -> tuple[list[dict[str, str | int | float]], dict[str, str | int | float]]:
    """One run of one profile: returns its measure rows and its run row."""
    jmeter, out_dir, port = settings.jmeter, settings.out_dir, settings.port
    run_dir = out_dir / "raw" / profile.name / f"rep-{repetition}"
    shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True)
    jtl_file = run_dir / "results.jtl"
    with running_server(port, run_dir / "application.log") as server:
        log(f"{profile.name} #{repetition}: creating the accounts")
        seed_users(f"http://127.0.0.1:{port}", read_users())
        log(f"{profile.name} #{repetition}: JMeter, {profile.virtual_users} virtual user(s)")
        command = jmeter_command(jmeter, profile, port, jtl_file, run_dir / "jmeter.log")
        with (run_dir / "jmeter-console.log").open("wb") as console:
            started = time.time()
            process = subprocess.Popen(  # noqa: S603  # nosec B603 - fixed command, no user input
                command, cwd=REPO_ROOT, stdout=console, stderr=subprocess.STDOUT
            )
            resource_probe = probe.ResourceProbe(server.pid, process.pid)
            resource_probe.start()
            try:
                process.wait(timeout=profile.duration_s + profile.ramp_up_s + 180)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            finally:
                resources = resource_probe.stop()
        log(
            f"{profile.name} #{repetition}: JMeter ended with code {process.returncode} "
            f"after {time.time() - started:.0f} s"
        )
    if process.returncode != 0:
        raise RuntimeError(f"JMeter failed with code {process.returncode}: see {run_dir}")
    if settings.html and repetition == 1:
        subprocess.run(  # noqa: S603  # nosec B603 - fixed command, no user input
            [str(jmeter), "-g", str(jtl_file), "-o", str(run_dir / "html-report")],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
        )
    return _figures(profile, repetition, jtl_file, resources)


def _figures(
    profile: Profile, repetition: int, jtl_file: Path, resources: list[probe.ResourceSample]
) -> tuple[list[dict[str, str | int | float]], dict[str, str | int | float]]:
    everything = jtl.read_jtl(jtl_file)
    if not everything:
        raise RuntimeError(f"JMeter recorded no sample in {jtl_file}")
    window = jtl.measured_window(everything, profile.warmup_s)
    overall, journeys, requests_ = jtl.summarise(window)
    start_s = min(s.start_ms for s in everything) / 1000
    measured = [r for r in resources if r.at >= start_s + profile.warmup_s]
    measures = [
        _measure_row(profile, repetition, scope, stats)
        for scope, group in (("all", [overall]), ("journey", journeys), ("request", requests_))
        for stats in group
    ]
    iterations = sum(s.samples for s in journeys if s.label == LAST_JOURNEY)
    run: dict[str, str | int | float] = {
        "profile": profile.name,
        "kind": profile.kind,
        "virtual_users": profile.virtual_users,
        "repetition": repetition,
        "window_s": round(
            (max(s.start_ms + s.elapsed_ms for s in window) - min(s.start_ms for s in window))
            / 1000,
            1,
        ),
        "http_requests": overall.samples,
        "iterations": iterations,
        "server_cpu_avg_percent": _stat(statistics.fmean, [r.server_cpu_percent for r in measured]),
        "server_cpu_max_percent": _stat(max, [r.server_cpu_percent for r in measured]),
        "jmeter_cpu_avg_percent": _stat(statistics.fmean, [r.jmeter_cpu_percent for r in measured]),
        "machine_cpu_avg_percent": _stat(
            statistics.fmean, [r.machine_cpu_percent for r in measured]
        ),
        "machine_cpu_max_percent": _stat(max, [r.machine_cpu_percent for r in measured]),
        "server_memory_max_mb": _stat(max, [r.server_memory_mb for r in measured]),
    }
    return measures, run


def _stat(function: Callable[[list[float]], float], values: list[float]) -> str | float:
    """``function`` of the values, rounded; empty when nothing was sampled."""
    return round(function(values), 1) if values else ""


def _measure_row(
    profile: Profile, repetition: int, scope: str, stats: jtl.Stats
) -> dict[str, str | int | float]:
    return {
        "profile": profile.name,
        "virtual_users": profile.virtual_users,
        "repetition": repetition,
        "scope": scope,
        "label": stats.label,
        "samples": stats.samples,
        "errors": stats.errors,
        "error_percent": round(stats.error_percent, 2),
        "average_ms": round(stats.average_ms, 1),
        "median_ms": round(stats.median_ms, 1),
        "p90_ms": stats.p90_ms,
        "p95_ms": stats.p95_ms,
        "p99_ms": stats.p99_ms,
        "min_ms": stats.min_ms,
        "max_ms": stats.max_ms,
        "throughput_per_s": round(stats.throughput_per_s, 2),
    }


def run_campaign(
    profiles: list[Profile], settings: Settings, repetitions: int | None = None
) -> Results:
    """Run every profile, round after round, and return all the figures."""
    results = Results()
    started = datetime.now(UTC)
    rounds = max((repetitions or p.repetitions) for p in profiles)
    try:
        for repetition in range(1, rounds + 1):
            for profile in profiles:
                if repetition > (repetitions or profile.repetitions):
                    continue
                measures, run = run_once(profile, repetition, settings)
                results.measures.extend(measures)
                results.runs.append(run)
                results.write(settings.out_dir)
    finally:  # what was measured before a failure is still described
        settings.out_dir.mkdir(parents=True, exist_ok=True)
        (settings.out_dir / "campaign.json").write_text(
            json.dumps(describe(profiles, settings.jmeter, started, repetitions), indent=2) + "\n",
            encoding="utf-8",
        )
    return results


def _runner_image() -> str:
    """The name and version of the GitHub-hosted runner image, empty elsewhere."""
    # the two variables are spelled like this by GitHub
    image = os.environ.get("ImageOS", ""), os.environ.get("ImageVersion", "")  # noqa: SIM112
    return " ".join(part for part in image if part)


def _output(command: list[str]) -> str:
    try:
        done = subprocess.run(  # noqa: S603  # nosec B603 - fixed, read-only version commands
            command, check=False, capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return (done.stdout + done.stderr).strip()


def _jmeter_version(jmeter: Path) -> str:
    banner = _output([str(jmeter), "--version"])
    # the banner is a drawing whose last line ends with the version number
    match = re.search(r"(\d+\.\d+\.\d+)\s*$", banner.split("Copyright")[0], re.MULTILINE)
    return match.group(1) if match else "unknown"


def _memory_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return round(int(line.split()[1]) / 1024 / 1024, 1)
    except OSError:
        return None
    return None


def describe(
    profiles: list[Profile], jmeter: Path, started: datetime, repetitions: int | None
) -> dict[str, object]:
    """Where and how the campaign ran (written to ``campaign.json``)."""
    server = os.environ.get("GITHUB_SERVER_URL", "")
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    java_lines = [
        line for line in _output(["java", "-version"]).splitlines() if " version " in line
    ]
    commit = os.environ.get("GITHUB_SHA") or _output(["git", "rev-parse", "HEAD"])
    return {
        "campaign": CAMPAIGN_ID,
        "started_at": started.strftime("%Y-%m-%d %H:%M UTC"),
        "finished_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "commit": commit,
        "workflow_run": f"{server}/{repository}/actions/runs/{run_id}" if run_id else "",
        "profiles": [
            {
                "name": p.name,
                "virtual_users": p.virtual_users,
                "ramp_up_s": p.ramp_up_s,
                "duration_s": p.duration_s,
                "warmup_s": p.warmup_s,
                "repetitions": repetitions or p.repetitions,
            }
            for p in profiles
        ],
        "think_time_ms": THINK_TIME_MS,
        "server": {
            "command": f"gunicorn demo_app:create_app() --workers 1 --threads {SERVER_THREADS} "
            "--worker-class gthread",
            "gunicorn": metadata.version("gunicorn"),
            "flask": metadata.version("flask"),
        },
        "machine": {
            "system": platform.platform(),
            "runner_image": _runner_image(),
            "cpu_cores": os.cpu_count(),
            "memory_gb": _memory_gb(),
        },
        "tools": {
            "jmeter": _jmeter_version(jmeter),
            "java": java_lines[0] if java_lines else "unknown",
            "python": platform.python_version(),
        },
    }
