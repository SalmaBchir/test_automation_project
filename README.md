# test_automation_project

[![CI](https://github.com/SalmaBchir/test_automation_project/actions/workflows/ci.yml/badge.svg)](https://github.com/SalmaBchir/test_automation_project/actions/workflows/ci.yml)
[![Playwright](https://github.com/SalmaBchir/test_automation_project/actions/workflows/playwright.yml/badge.svg)](https://github.com/SalmaBchir/test_automation_project/actions/workflows/playwright.yml)
[![CodeQL](https://github.com/SalmaBchir/test_automation_project/actions/workflows/codeql.yml/badge.svg)](https://github.com/SalmaBchir/test_automation_project/actions/workflows/codeql.yml)
[![Performance (JMeter)](https://github.com/SalmaBchir/test_automation_project/actions/workflows/performance.yml/badge.svg)](https://github.com/SalmaBchir/test_automation_project/actions/workflows/performance.yml)

A QA portfolio built on a CRM web application: **automated tests** (Selenium, Playwright, API) tied to a catalogue of requirements, **test-management documents** generated from real runs, and two documented campaigns, **accessibility** (WCAG 2.2 AA) and **performance** (JMeter). The automated suites and the performance campaign run in CI, and every figure below comes from a committed run.

> **Where the results come from.** The original application (RapidoCRM) is retired, so every result in this repository comes from the bundled **demo app** (`demo_app/`), which mirrors its screens and rules. The figures describe the demo app, not RapidoCRM and not a production system; what carries over is the method, the tests and the tooling. Set `BASE_URL` to test another environment. Approach: [docs/test-strategy.md](docs/test-strategy.md).

## Results

| Area | What was done | Result | Details |
|---|---|---|---|
| **Automated tests** | Selenium, Playwright (Chromium) and API suites; every test belongs to one of 41 requirements | **537 test cases: 535 passed**, 0 failed, 0 blocked, 1 known defect, 1 not run | [Test summary](docs/test-management/test-summary.md) |
| **Do the tests catch bugs?** | 19 defects switched on in the demo app, one at a time; the suite must fail for each | **19 of 19 caught**; CI fails if one is missed | [Test strategy](docs/test-strategy.md) |
| **Accessibility** | 31 manual test cases on 5 pages against WCAG 2.2 AA | 20 passed, 5 failed, 1 blocked, 5 not tested (screen reader, left to a person); **6 defects** (3 major, 3 minor), 4 of them not found by axe-core | [Final report](docs/accessibility/final-report.md) |
| **Performance** | One visit of ten requests replayed by 1 to 300 virtual users with JMeter, on a GitHub runner | **157 945 requests, 0 errors**; 95th percentile 63-64 ms up to 50 users (limit 800 ms); response times start to climb between 150 and 200 users; the CPU saturates at 300 users (about 390 requests/s) | [Final report](docs/performance/final-report.md) |

* Each figure is read from a committed file; a unit test (`tests/unit/test_readme.py`) fails when this table and those files disagree.
* **Not claimed:** conformance to WCAG or RGAA, results with a screen reader, the capacity of any real system.

## Architecture

```mermaid
flowchart LR
    REQ["Requirements<br/>41, in requirements.toml"]
    subgraph SUITES["Automated suites"]
        SEL["Selenium + pytest<br/>Page Objects, Gherkin"]
        PW["Playwright + TypeScript<br/>3 browsers"]
        API["API tests<br/>OpenAPI contract"]
    end
    APP["Demo app (Flask)<br/>defects can be switched on"]
    REP["Results<br/>Allure, JUnit, JSON"]
    DOC["Test-management documents<br/>traceability, execution report, summary"]
    JM["Performance campaign<br/>JMeter, load and stress"]
    A11Y["Accessibility campaign<br/>manual, WCAG 2.2 AA"]
    CI["GitHub Actions<br/>lint, types, tests, security, quality gate"]

    REQ --> SUITES
    SUITES -->|"browser and HTTP"| APP
    JM -->|"HTTP"| APP
    A11Y -.->|"keyboard, zoom, contrast"| APP
    SUITES --> REP --> DOC
    CI --> SUITES
    CI --> JM
```

Inside the Python suite, dependencies only go one way: `tests` use `crm` (what knows the application: pages, selectors, messages), which uses `framework` (what knows nothing about it). A test enforces it. Details with the ISTQB vocabulary: [docs/automation-architecture.md](docs/automation-architecture.md).

## What is in the repository

Black-box test automation for a CRM web app (registration, login, password reset, subscription), built twice on purpose for the browser, plus an API test layer:

| Framework | Stack | Folder |
|---|---|---|
| Selenium | **Python, Selenium, Pytest, Page Object Model, Cucumber (Gherkin in French)**, with security, accessibility, usability and robustness checks | this folder (`framework/`, `crm/`, `tests/`) |
| Playwright | **TypeScript, Playwright Test, Page Object Model, fixtures**, Chromium + Firefox + WebKit, traces, QA indicators | [`playwright/`](playwright/README.md) |
| API | **Python, requests, OpenAPI 3.1 contract, jsonschema**: every response is checked against the contract; authorization (BOLA), token expiry, throttling, password reset, mass assignment, response hardening. **TypeScript, Playwright request context, Zod**: the consumer's expectations as strict schemas, run before any browser | `tests/api/`, `playwright/tests/api/`, [docs/api/](docs/api/README.md) |
| API + UI | **Python, requests + Selenium** and **Playwright**: the API prepares and reads back the data, the browser acts; what must stay consistent between the website and the API | `tests/integration/`, `playwright/tests/system/hybrid/` |

The two browser frameworks verify the same requirements, listed in one catalogue; the API tests verify their own (`REQ-API-01` to `09`) without a browser, and the tests that use the API and the browser together verify `REQ-INT-01` to `03`.

> The demo app also serves a small JSON API under `/api/v1` ([contract](docs/api/openapi.json)). RapidoCRM had no such API: it is an addition, built so that API testing can be shown, and documented as such in [docs/api/README.md](docs/api/README.md).

## Run it

Requires Python 3.12+ and Chrome.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

pytest --demo-app -m smoke      # critical path
pytest --demo-app -m api -n 4   # API suite (176 tests, no browser, about 20 s)
pytest --demo-app -m integration -n 4   # API + browser together (15 tests)
pytest --demo-app -n 4          # everything: browser, API and integration suites, in parallel
pytest --demo-app -m bdd        # Gherkin scenarios (also: security, a11y, usability, robustness)
pytest tests/unit               # framework unit tests (no browser)
python -m tools.defect_detection  # does the suite fail when the app is broken? (19 defects)
python -m tools.export_openapi --check   # is docs/api/openapi.json up to date?
```

Settings come from environment variables; see [.env.example](.env.example).

## Reports

| File | For | Content |
|---|---|---|
| `reports/allure-report/` | People | [Allure](https://allurereport.org) report: results by suite, feature and Gherkin step; failures grouped by category; for each failed browser test: screenshot, console, network log, redacted DOM, step log |
| `reports/junit.xml` | CI and tools | Standard test results |
| `reports/results.json` | Tools | Run log: every test with its requirement, preconditions, steps, expected result and outcome |

```bash
npm ci                                   # once: installs the Allure command line (Node 20+)
pytest --demo-app -n 4
npm run report && npm run report:open    # build and open the Allure report
python -m tools.test_management          # test-management documents (see below)
python -m tools.test_management --playwright   # ... with the Playwright results of playwright/test-results/results.json
```

## Test management

[`docs/test-management/`](docs/test-management/) holds the documents a test manager expects. Requirements are listed once in `requirements.toml`; every test is linked to one (a test without a requirement stops the run), and the reports below are generated from the real results of a run.

| Document | Content | Source |
|---|---|---|
| [test-plan.md](docs/test-management/test-plan.md) | Scope, approach, pass/fail and exit criteria, environment, roles, risks, defect management | by hand |
| [requirements.toml](docs/test-management/requirements.toml) | 41 requirements with risk, acceptance criterion and the tests that verify them (pytest and Playwright) | by hand |
| [requirements-traceability.xlsx](docs/test-management/requirements-traceability.xlsx) | Requirement ↔ test cases, both directions, coverage and gaps | generated |
| [test-cases.xlsx](docs/test-management/test-cases.xlsx) | Test cases: preconditions, data, steps, expected, actual, result | generated |
| [test-execution-report.md](docs/test-management/test-execution-report.md) | Results by requirement and priority, failures, known defects | generated |
| [test-summary.md](docs/test-management/test-summary.md) | Completion report: exit criteria, deviations, known defects, residual risks | generated |
| [defect-report-examples.md](docs/test-management/defect-report-examples.md) | Defect reports with evidence from the defect-injection run | generated |

The generated files in the repository are a snapshot of one run (commit and date in each file); CI regenerates them on every run and attaches them to the `e2e-reports` artifact.

![Requirements traceability matrix: each requirement with its priority, its tests and their results](docs/test-management/traceability-matrix.png)

*Extract of [requirements-traceability.xlsx](docs/test-management/requirements-traceability.xlsx): the first 20 of the 41 requirements, with the tests that verify them and their results.*

### Check the figures

The 537 test cases are counted once each: the Selenium and API tests run with pytest, then the Playwright API and Chromium tests. Firefox and WebKit run the same 90 browser tests again and are not added. The unit tests of the tools are not counted either.

| Figure | Count it yourself | See it in the CI log |
|---|---|---|
| **390** Selenium and API cases: 388 passed, 1 known defect, 1 not run | `pytest --collect-only -q --ignore=tests/unit` prints `390 tests collected` | job *E2E (Chrome)* of `ci.yml`, last line: `388 passed, 1 skipped, 1 xfailed` |
| **147** Playwright cases, all passed | `cd playwright && npx playwright test --list --project=api --project=chromium` prints `Total: 147 tests` | `playwright.yml`: *API tests (Playwright, no browser)* `57 passed`, *End-to-end (chromium)* `90 passed` |
| **19 of 19** defects caught | `python -m tools.defect_detection` prints 19 rows, all `yes` | job *Defect detection* of `ci.yml`, same table; the job fails if one is missed |

## Quality assurance campaigns

Documented campaigns with their own plan, evidence and report, separate from the automated suites.

| Campaign | What it is | Deliverables | Folder |
|---|---|---|---|
| **Manual accessibility audit** | Five pages checked against WCAG 2.2 AA (RGAA 4.1.2 as French reference): keyboard, focus, forms, contrast, 200 % zoom, structure; the screen-reader cases are written but left to a person. No conformance claim | Test cases, results grid, defects with severity, evidence per test case, report with limits | [`docs/accessibility/`](docs/accessibility/README.md) |
| **Performance (JMeter)** | One visit of ten requests replayed by 1 to 300 virtual users on a GitHub runner, with the CPU of the machine recorded next to the response times; the criteria were written before the first run | JMeter plan, test plan with criteria decided before the first run, raw figures, generated summary, report | [`docs/performance/`](docs/performance/README.md) |

```bash
cd playwright && npm run accessibility-evidence   # re-records the evidence of the accessibility campaign
python -m tools.performance run --jmeter /path/to/apache-jmeter-5.6.3/bin/jmeter --profiles smoke   # the performance campaign on your machine (all of it runs on GitHub: Actions > Performance (JMeter))
```

## Layout

| Path | Content |
|---|---|
| `framework/` | Application-agnostic: configuration, browser, base page, console capture, pytest plugins |
| `crm/` | What knows the application: pages, selectors, expected messages, test data, HTTP, API and mailbox clients, API contract checker |
| `tests/functional/`, `non_functional/`, `acceptance/`, `unit/` | Tests by ISTQB type (acceptance = Gherkin in French) |
| `playwright/` | Second framework: Playwright + TypeScript, its own tests, component tests, scripts and [README](playwright/README.md) |
| `tests/api/` | API tests (requests + OpenAPI contract), no browser |
| `docs/accessibility/` | Manual accessibility campaign: test cases, results, defects, evidence, report |
| `performance/`, `docs/performance/`, `tools/performance/` | Performance campaign: JMeter plan and test accounts; test plan, results and report; code that runs JMeter and computes the figures |
| `tests/integration/` | Tests that use the API and the browser together (Selenium) |
| `demo_app/` | Flask app used as the system under test (screens and `/api/v1`), with switchable defects |
| `tools/` | Defect-detection script, test-management document generator, OpenAPI exporter |
| `docs/` | Test strategy, architecture, risk assessment, exploratory charters, [release notes](docs/release-notes/v1.0.0.md) |
| `.github/` | Workflows (CI, Playwright, nightly, CodeQL, dependency review, Dependabot auto-merge), Dependabot, PR and bug-report templates |

Dependencies only go one way (`tests` → `crm` → `framework`), enforced by a test.

## Continuous integration

Every push and pull request runs lint (`ruff`), types (`mypy --strict`), unit tests on Python 3.12 and 3.13 (coverage ≥ 80 %), security scans (`bandit`, `pip-audit`, CodeQL), the API suite (a job of its own, before any browser test), the E2E suite (which includes the API + browser tests) in headless Chrome and the defect-detection job. Weekday mornings add a flakiness check (3 random-order runs). Reports are uploaded as artifacts.

The Playwright suite has its own pipeline (`playwright.yml`): TypeScript, ESLint and Prettier, component tests, the API tests (no browser, a job of their own that runs first), smoke tests, then the whole suite in Chromium, Firefox and WebKit, a merged report with QA indicators, and a single gate job; the nightly workflow adds repeated runs for flakiness, the defect detection rate and `npm audit`. Details: [playwright/README.md](playwright/README.md#cicd).
