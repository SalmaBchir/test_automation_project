"""What the campaign runs and what it expects: load profiles, journeys, acceptance criteria.

The values below are decided *before* any measure is taken and are written, with the reasons, in
``docs/performance/test-plan.md``. A test keeps the two in step.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAN_FILE = REPO_ROOT / "performance" / "plans" / "crm-user-journey.jmx"
CAMPAIGN_ID = "PERF-001"

THINK_TIME_MS = 500  # pause before every request: a visitor reads before clicking
SERVER_THREADS = 16  # one Gunicorn worker (the data lives in its memory) with 16 threads

# The transactions of the plan, in the order of a visit, and the requests they contain.
JOURNEYS = (
    "J1 Consultation",
    "J2 Authentication",
    "J3 Navigation",
    "J4 Subscription",
    "J5 Logout",
)
REQUESTS = (
    "GET /register",
    "GET /forgot-password",
    "GET /login",
    "POST /login",
    "GET /dashboard",
    "GET /profil",
    "GET /historiques",
    "GET /change-forfait",
    "POST /change-forfait",
    "GET /logout",
)

# Acceptance criteria of the baseline and of the load profiles (illustrative: the demo application
# has no service-level agreement, so the thresholds are those of an ordinary web application).
MAX_ERROR_PERCENT = 1.0
MAX_P95_MS = 800.0
# A stress step is called *degraded* beyond these limits.
STRESS_MAX_P95_MS = 2000.0


@dataclass(frozen=True)
class Profile:
    """One load profile: how many virtual users, for how long, how many times it is repeated."""

    name: str
    kind: str  # smoke, baseline, load or stress
    virtual_users: int
    ramp_up_s: int
    duration_s: int
    warmup_s: int  # at the start of the run, left out of the figures
    repetitions: int

    @property
    def measured_s(self) -> int:
        """Seconds of the run that count in the figures."""
        return self.duration_s - self.warmup_s


PROFILES = (
    Profile("smoke-baseline", "smoke", 1, 0, 20, 3, 1),
    Profile("smoke-load", "smoke", 5, 5, 25, 7, 1),
    Profile("baseline", "baseline", 1, 0, 120, 10, 3),
    Profile("load-10", "load", 10, 10, 90, 15, 3),
    Profile("load-25", "load", 25, 10, 90, 15, 3),
    Profile("load-50", "load", 50, 10, 90, 15, 3),
    Profile("stress-100", "stress", 100, 15, 60, 20, 2),
    Profile("stress-125", "stress", 125, 15, 60, 20, 2),
    Profile("stress-150", "stress", 150, 15, 60, 20, 2),
    Profile("stress-200", "stress", 200, 15, 60, 20, 2),
    Profile("stress-300", "stress", 300, 15, 60, 20, 2),
)


def select(names: str) -> list[Profile]:
    """Profiles named in a comma-separated list; a kind, or ``all``, stands for several."""
    wanted = [n.strip() for n in names.split(",") if n.strip()]
    chosen: list[Profile] = []
    for name in wanted:
        if name == "all":
            matches = [p for p in PROFILES if p.kind != "smoke"]
        else:
            matches = [p for p in PROFILES if name in (p.name, p.kind)]
        if not matches:
            raise ValueError(f"Unknown profile or kind: {name!r}")
        chosen.extend(p for p in matches if p not in chosen)
    return chosen
