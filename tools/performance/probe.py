"""Sample the CPU and memory use of the application, of JMeter and of the machine (Linux only).

The generator of the load and the application run on the same machine, so the campaign must say
how busy that machine was: a latency figure means little when the machine itself is saturated.
The figures come from ``/proc``; on another system the probe records nothing.
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path

PROC = Path("/proc")
_TICKS_PER_S = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
_PAGE_BYTES = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096


@dataclass(frozen=True)
class ResourceSample:
    """One measure: ``at`` is a Unix time in seconds."""

    at: float
    server_cpu_percent: float  # of one core: 100 = one core fully used, may exceed 100
    jmeter_cpu_percent: float
    machine_cpu_percent: float  # of all cores together: 100 = every core fully used
    server_memory_mb: float


def available() -> bool:
    """Whether this system exposes the figures the probe needs."""
    return (PROC / "stat").exists()


def _stat_fields(pid: int) -> tuple[int, int] | None:
    """``(parent pid, CPU ticks used so far)`` of a process, ``None`` when it has ended."""
    try:
        text = (PROC / str(pid) / "stat").read_text(encoding="utf-8")
    except OSError:
        return None
    # the command name sits between parentheses and may itself contain spaces or parentheses
    fields = text.rsplit(")", 1)[1].split()
    return int(fields[1]), int(fields[11]) + int(fields[12])


def process_tree(root: int) -> list[int]:
    """The process ``root`` and all its descendants."""
    children: dict[int, list[int]] = {}
    for entry in PROC.iterdir():
        if entry.name.isdigit():
            found = _stat_fields(int(entry.name))
            if found is not None:
                children.setdefault(found[0], []).append(int(entry.name))
    tree, pending = [], [root]
    while pending:
        pid = pending.pop()
        tree.append(pid)
        pending.extend(children.get(pid, []))
    return tree


def _ticks_by_process(root: int) -> dict[int, int]:
    """CPU ticks used so far by each process of the tree of ``root``."""
    ticks = {}
    for pid in process_tree(root):
        found = _stat_fields(pid)
        if found is not None:
            ticks[pid] = found[1]
    return ticks


def _ticks_used(before: dict[int, int], after: dict[int, int]) -> int:
    """CPU ticks used between two readings.

    Counted process by process: a process that ended in between must not make the total fall.
    """
    return sum(max(0, ticks - before.get(pid, 0)) for pid, ticks in after.items())


def _tree_memory_mb(root: int) -> float:
    total = 0
    for pid in process_tree(root):
        try:
            resident_pages = int((PROC / str(pid) / "statm").read_text(encoding="utf-8").split()[1])
        except (OSError, IndexError):
            continue
        total += resident_pages * _PAGE_BYTES
    return total / (1024 * 1024)


def _machine_ticks() -> tuple[int, int]:
    """``(idle ticks, total ticks)`` of all cores since boot."""
    values = [
        int(v) for v in (PROC / "stat").read_text(encoding="utf-8").splitlines()[0].split()[1:]
    ]
    idle = values[3] + values[4]  # idle + iowait
    return idle, sum(values[:8])


class ResourceProbe:
    """Take a sample every ``interval_s`` seconds in a background thread until stopped."""

    def __init__(self, server_pid: int, jmeter_pid: int, interval_s: float = 1.0) -> None:
        self.samples: list[ResourceSample] = []
        self._server_pid = server_pid
        self._jmeter_pid = jmeter_pid
        self._interval_s = interval_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="resource-probe", daemon=True)

    def start(self) -> None:
        """Begin sampling (does nothing when the system has no ``/proc``)."""
        if available():
            self._thread.start()

    def stop(self) -> list[ResourceSample]:
        """Stop sampling and return what was recorded."""
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=5)
        return self.samples

    def _run(self) -> None:
        previous = self._read()
        while not self._stop.wait(self._interval_s):
            current = self._read()
            elapsed = current[0] - previous[0]
            if elapsed > 0:
                idle, total = current[3] - previous[3], current[4] - previous[4]
                server_ticks = _ticks_used(previous[1], current[1])
                jmeter_ticks = _ticks_used(previous[2], current[2])
                self.samples.append(
                    ResourceSample(
                        at=current[0],
                        server_cpu_percent=100.0 * server_ticks / _TICKS_PER_S / elapsed,
                        jmeter_cpu_percent=100.0 * jmeter_ticks / _TICKS_PER_S / elapsed,
                        machine_cpu_percent=100.0 * (1 - idle / total) if total else 0.0,
                        server_memory_mb=_tree_memory_mb(self._server_pid),
                    )
                )
            previous = current

    def _read(self) -> tuple[float, dict[int, int], dict[int, int], int, int]:
        idle, total = _machine_ticks()
        return (
            time.time(),
            _ticks_by_process(self._server_pid),
            _ticks_by_process(self._jmeter_pid),
            idle,
            total,
        )
