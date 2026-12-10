"""Read the raw results file of Apache JMeter (JTL, CSV format) and compute the statistics.

Every number of the campaign is computed here from the raw samples, never typed by hand.

Definitions (also written in ``docs/performance/test-plan.md``):

* an *HTTP request* is a sample that is not a transaction; a *journey* is a Transaction Controller
  of the plan (the sum of the requests it contains, without the think time);
* the *measured window* starts ``warm-up`` seconds after the first sample (ramp-up and first
  requests excluded) and ends with the last sample;
* percentiles use the nearest-rank method: the P95 of ``n`` samples is the value of rank
  ``ceil(0.95 * n)`` once sorted (JMeter's own HTML dashboard interpolates slightly differently);
* the error rate is the share of samples that JMeter marks as failed (HTTP status, assertion);
* the throughput is ``samples / (end of the last sample - start of the first one)``, as JMeter
  defines it, per label.
"""

from __future__ import annotations

import csv
import math
import statistics
from dataclasses import dataclass
from pathlib import Path

from tools.performance.profiles import JOURNEYS

TRANSACTION_MESSAGE = "Number of samples in transaction"
ALL_REQUESTS = "All HTTP requests"


@dataclass(frozen=True)
class Sample:
    """One line of the JTL file."""

    start_ms: int
    elapsed_ms: int
    label: str
    success: bool
    is_transaction: bool


@dataclass(frozen=True)
class Stats:
    """The figures of one label over the measured window."""

    label: str
    samples: int
    errors: int
    average_ms: float
    median_ms: float
    p90_ms: float
    p95_ms: float
    p99_ms: float
    min_ms: int
    max_ms: int
    throughput_per_s: float

    @property
    def error_percent(self) -> float:
        """Share of failed samples, in percent."""
        return 100.0 * self.errors / self.samples if self.samples else 0.0


def read_jtl(path: Path) -> list[Sample]:
    """Parse a JTL file written in CSV format (JMeter's default)."""
    with path.open(newline="", encoding="utf-8") as handle:
        return [
            Sample(
                start_ms=int(row["timeStamp"]),
                elapsed_ms=int(row["elapsed"]),
                label=row["label"],
                success=row["success"].lower() == "true",
                is_transaction=row["responseMessage"].startswith(TRANSACTION_MESSAGE)
                or row["label"] in JOURNEYS,
            )
            for row in csv.DictReader(handle)
        ]


def measured_window(samples: list[Sample], warmup_s: float) -> list[Sample]:
    """The samples that started ``warmup_s`` seconds or more after the first one."""
    if not samples:
        return []
    first = min(s.start_ms for s in samples)
    return [s for s in samples if s.start_ms >= first + warmup_s * 1000]


def percentile(sorted_values: list[int], percent: float) -> int:
    """Nearest-rank percentile of an already sorted, non-empty list."""
    rank = math.ceil(percent / 100.0 * len(sorted_values))
    return sorted_values[max(rank, 1) - 1]


def compute_stats(label: str, samples: list[Sample]) -> Stats:
    """The figures of the samples of one label."""
    durations = sorted(s.elapsed_ms for s in samples)
    span_s = (
        max(s.start_ms + s.elapsed_ms for s in samples) - min(s.start_ms for s in samples)
    ) / 1000
    return Stats(
        label=label,
        samples=len(samples),
        errors=sum(1 for s in samples if not s.success),
        average_ms=statistics.fmean(durations),
        median_ms=statistics.median(durations),
        p90_ms=percentile(durations, 90),
        p95_ms=percentile(durations, 95),
        p99_ms=percentile(durations, 99),
        min_ms=durations[0],
        max_ms=durations[-1],
        throughput_per_s=len(samples) / span_s if span_s > 0 else 0.0,
    )


def summarise(samples: list[Sample]) -> tuple[Stats, list[Stats], list[Stats]]:
    """Figures of all HTTP requests together, of each journey and of each request."""
    requests = [s for s in samples if not s.is_transaction]
    journeys = [s for s in samples if s.is_transaction]
    by_journey = _by_label(journeys)
    by_request = _by_label(requests)
    return (
        compute_stats(ALL_REQUESTS, requests),
        [compute_stats(label, group) for label, group in by_journey.items()],
        [compute_stats(label, group) for label, group in by_request.items()],
    )


def _by_label(samples: list[Sample]) -> dict[str, list[Sample]]:
    groups: dict[str, list[Sample]] = {}
    for sample in samples:
        groups.setdefault(sample.label, []).append(sample)
    return dict(sorted(groups.items()))
