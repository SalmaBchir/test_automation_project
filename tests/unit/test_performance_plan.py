"""The JMeter plan, its data file and the way the campaign starts it agree with each other.

JMeter itself runs in the performance workflow, not here. What can be checked without it is
checked: the plan is well-formed, its transactions and requests carry the names the report
expects, every property it reads is passed on the command line, every request is verified by an
assertion, and (the strongest check) the visit described by the plan is replayed against the
real demo application with the plan's own paths, parameters, regular expression and assertions.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import requests

from tests.unit.conftest import StartApp
from tools.performance import profiles, seed
from tools.performance.campaign import jmeter_command

ROOT = ET.parse(profiles.PLAN_FILE).getroot()  # noqa: S314  # a file of this repository
_TOP = ROOT.find("hashTree")
assert _TOP is not None
PLAN: ET.Element = _TOP
STATUS_FIELD, TEXT_FIELD, HEADERS_FIELD = (
    "Assertion.response_code",
    "Assertion.response_data",
    "Assertion.response_headers",
)


def _prop(element: ET.Element, name: str) -> str:
    found = element.find(f"*[@name='{name}']")
    assert found is not None, f"{element.get('testname')} has no {name}"
    return found.text or ""


def _children(tree: ET.Element, element: ET.Element) -> ET.Element:
    """The ``hashTree`` that holds what is inside ``element``."""
    siblings = list(tree)
    return siblings[siblings.index(element) + 1]


def _walk(tree: ET.Element) -> Iterator[tuple[ET.Element, ET.Element]]:
    """Every ``(element, its hashTree)`` of the plan, depth first."""
    items = list(tree)
    for index, element in enumerate(items):
        if element.tag != "hashTree" and index + 1 < len(items):
            yield element, items[index + 1]
            yield from _walk(items[index + 1])


@dataclass
class Request:
    """A sampler of the plan with what verifies it."""

    name: str
    method: str
    path: str
    params: dict[str, str]
    extractors: list[str] = field(default_factory=list)
    assertions: list[tuple[str, str, str]] = field(default_factory=list)  # (field, type, text)


def _journeys() -> dict[str, list[Request]]:
    journeys: dict[str, list[Request]] = {}
    for element, inside in _walk(PLAN):
        if element.tag != "TransactionController":
            continue
        requests_: list[Request] = []
        for sampler, checks in zip(inside[::2], inside[1::2], strict=True):
            params = {
                _prop(a, "Argument.name"): _prop(a, "Argument.value")
                for a in sampler.iter("elementProp")
                if a.get("elementType") == "HTTPArgument"
            }
            request = Request(
                sampler.get("testname", ""),
                _prop(sampler, "HTTPSampler.method"),
                _prop(sampler, "HTTPSampler.path"),
                params,
            )
            for check in checks[::2]:
                if check.tag == "RegexExtractor":
                    request.extractors.append(_prop(check, "RegexExtractor.regex"))
                if check.tag == "ResponseAssertion":
                    strings = check.find("collectionProp")
                    assert strings is not None
                    request.assertions.append(
                        (
                            _prop(check, "Assertion.test_field"),
                            _prop(check, "Assertion.test_type"),
                            "".join(s.text or "" for s in strings),
                        )
                    )
            requests_.append(request)
        journeys[element.get("testname", "")] = requests_
    return journeys


JOURNEYS = _journeys()


def test_the_plan_has_the_journeys_and_requests_the_report_expects() -> None:
    assert list(JOURNEYS) == list(profiles.JOURNEYS)
    assert [r.name for journey in JOURNEYS.values() for r in journey] == list(profiles.REQUESTS)
    assert all(r.name == f"{r.method} {r.path}" for journey in JOURNEYS.values() for r in journey)


def test_every_request_checks_its_status_and_a_page_is_checked_for_its_content() -> None:
    for journey in JOURNEYS.values():
        for request in journey:
            fields = [a[0] for a in request.assertions]
            assert STATUS_FIELD in fields, f"{request.name} does not check its status"
            if request.method == "GET" and "/logout" not in request.path:
                assert TEXT_FIELD in fields, f"{request.name} does not check the page"
            if request.method == "POST" or "/logout" in request.path:
                assert HEADERS_FIELD in fields, f"{request.name} does not check its redirection"


def test_the_plan_has_no_listener_that_would_slow_the_generator_down() -> None:
    classes = {e.get("testclass") for e, _ in _walk(PLAN)}
    assert not {c for c in classes if c and ("Listener" in c or c == "ResultCollector")}


def test_a_new_visitor_starts_every_iteration() -> None:
    cookies = next(e for e, _ in _walk(PLAN) if e.tag == "CookieManager")
    assert _prop(cookies, "CookieManager.clearEachIteration") == "true"


def test_every_property_of_the_plan_is_passed_by_the_campaign() -> None:
    xml = ET.tostring(ROOT, encoding="unicode")
    read = set(re.findall(r"__P\((\w+),", xml))
    command = jmeter_command(Path("jmeter"), profiles.PROFILES[0], 8000, Path("a"), Path("b"))
    passed = {arg[2:].split("=")[0] for arg in command if arg.startswith("-J")}
    assert read <= passed, f"never passed: {read - passed}"
    assert read == {"host", "port", "threads", "rampup", "duration", "think_ms", "users_file"}


def test_the_default_think_time_of_the_plan_is_the_one_of_the_campaign() -> None:
    timer = next(e for e, _ in _walk(PLAN) if e.tag == "ConstantTimer")
    assert _prop(timer, "ConstantTimer.delay") == f"${{__P(think_ms,{profiles.THINK_TIME_MS})}}"


def test_the_data_file_matches_the_variables_of_the_plan() -> None:
    csv_set = next(e for e, _ in _walk(PLAN) if e.tag == "CSVDataSet")
    header, *rows = seed.DATA_FILE.read_text(encoding="utf-8").splitlines()
    assert header == _prop(csv_set, "variableNames")
    assert _prop(csv_set, "ignoreFirstLine") == "true"
    assert _prop(csv_set, "recycle") == "true"
    assert len(rows) == seed.USER_COUNT
    assert len({row.split(",")[0] for row in rows}) == seed.USER_COUNT


def test_the_committed_data_file_is_the_generated_one() -> None:
    assert seed.DATA_FILE.read_text(encoding="utf-8") == seed.render_csv(seed.generate_users())


def _fill(params: dict[str, str], values: dict[str, str]) -> dict[str, str]:
    """The parameters of a request with the ``${variables}`` of the plan replaced."""
    return {
        name: re.sub(r"\$\{(\w+)\}", lambda m: values[m.group(1)], value)
        for name, value in params.items()
    }


def _verify(request: Request, response: requests.Response) -> None:
    """Apply the assertions of the plan to a real response."""
    headers = "".join(f"{k}: {v}\n" for k, v in response.headers.items())
    for field_, kind, expected in request.assertions:
        if field_ == STATUS_FIELD:
            assert kind == "8"  # equals
            assert str(response.status_code) == expected, request.name
        else:
            assert kind == "16"  # substring
            haystack = headers if field_ == HEADERS_FIELD else response.text
            assert expected in haystack, f"{request.name}: {expected!r} not found"


def test_the_visit_of_the_plan_succeeds_on_the_real_application(start_app: StartApp) -> None:
    base = start_app().base_url
    users = seed.generate_users(3)
    seed.seed_users(base, users)
    for user in users:  # two visits per account, as the recycled CSV file does
        for _ in range(2):
            values = {"email": user.email, "password": user.password, "csrf": ""}
            with requests.Session() as visitor:  # cookies are cleared at every iteration
                for journey in JOURNEYS.values():
                    for request in journey:
                        data = _fill(request.params, values)
                        response = visitor.request(
                            request.method,
                            f"{base}{request.path}",
                            data=data or None,
                            allow_redirects=False,
                            timeout=30,
                        )
                        _verify(request, response)
                        for pattern in request.extractors:
                            found = re.search(pattern, response.text)
                            assert found, f"{request.name}: nothing matches {pattern}"
                            values["csrf"] = found.group(1)


def test_the_plan_detects_an_account_that_does_not_exist(start_app: StartApp) -> None:
    """A failed sign-in must fail an assertion: errors must not be counted as successes."""
    base = start_app().base_url
    login = JOURNEYS["J2 Authentication"]
    values = {"email": "nobody@example.com", "password": "Wrong-Password-1", "csrf": ""}
    with requests.Session() as visitor:
        page = visitor.get(f"{base}/login", timeout=30)
        values["csrf"] = re.search(login[0].extractors[0], page.text).group(1)  # type: ignore[union-attr]
        data = _fill(login[1].params, values)
        response = visitor.post(f"{base}/login", data=data, allow_redirects=False, timeout=30)
    with pytest.raises(AssertionError):
        _verify(login[1], response)
