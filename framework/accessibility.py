"""Automated accessibility audit of the page shown in the browser (axe-core, WCAG 2.x A and AA)."""

from __future__ import annotations

from dataclasses import dataclass

from axe_selenium_python import Axe
from selenium.webdriver.remote.webdriver import WebDriver

WCAG_TAGS = ("wcag2a", "wcag2aa", "wcag21a", "wcag21aa")
BLOCKING_IMPACTS = frozenset({"serious", "critical"})


@dataclass(frozen=True)
class AxeViolation:
    """One violated accessibility rule and how many elements break it."""

    rule: str
    impact: str
    description: str
    elements: int

    def __str__(self) -> str:
        return f"[{self.impact}] {self.rule}: {self.description} ({self.elements} element(s))"


def find_violations(
    driver: WebDriver, *, blocking_only: bool = True, tags: tuple[str, ...] = WCAG_TAGS
) -> list[AxeViolation]:
    """Run axe-core on the current page and return the violations found."""
    axe = Axe(driver)
    axe.inject()
    results = axe.run(options={"runOnly": {"type": "tag", "values": list(tags)}})
    violations = [
        AxeViolation(
            rule=item["id"],
            impact=item.get("impact") or "unknown",
            description=item["help"],
            elements=len(item["nodes"]),
        )
        for item in results["violations"]
    ]
    if blocking_only:
        violations = [v for v in violations if v.impact in BLOCKING_IMPACTS]
    return violations
