# test_automation_project

[![CI](https://github.com/SalmaBchir/test_automation_project/actions/workflows/ci.yml/badge.svg)](https://github.com/SalmaBchir/test_automation_project/actions/workflows/ci.yml)

Black-box test automation for a CRM web app (registration, login, password reset, subscription): **Python, Selenium, Pytest, Page Object Model, Cucumber (Gherkin in French)**, with security, accessibility, usability and robustness checks.

> The original application (RapidoCRM) is retired, so the suite runs against a bundled demo app (`demo_app/`) that mirrors its screens and rules. Set `BASE_URL` to test another environment. Approach and limits: [docs/test-strategy.md](docs/test-strategy.md).

## Run it

Requires Python 3.12+ and Chrome.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

pytest --demo-app -m smoke      # critical path
pytest --demo-app -n 4          # full browser suite (199 tests), in parallel
pytest --demo-app -m bdd        # Gherkin scenarios (also: security, a11y, usability, robustness)
pytest tests/unit               # framework unit tests (no browser)
python -m tools.defect_detection  # does the suite fail when the app is broken?
```

Settings come from environment variables; see [.env.example](.env.example).

## Reports

One human-readable report ([Allure](https://allurereport.org)) and one machine-readable file (JUnit XML), both written to `reports/`:

| File | For | Content |
|---|---|---|
| `reports/allure-report/` | People | Results by suite, feature and Gherkin step; failures grouped by category; for each failed browser test: screenshot, console, network log, redacted DOM, step log |
| `reports/junit.xml` | CI and tools | Standard test results |

```bash
npm ci                                   # once: installs the Allure command line (Node 20+)
pytest --demo-app -n 4
npm run report && npm run report:open    # build and open the Allure report
```

## Layout

| Path | Content |
|---|---|
| `framework/` | Application-agnostic: configuration, browser, base page, console capture, pytest plugins |
| `crm/` | What knows the application: pages, selectors, expected messages, test data, HTTP and mailbox clients |
| `tests/functional/`, `non_functional/`, `acceptance/`, `unit/` | Tests by ISTQB type (acceptance = Gherkin in French) |
| `demo_app/` | Flask app used as the system under test, with switchable defects |
| `tools/` | Defect-detection script |
| `docs/` | Test strategy, architecture, risk assessment, exploratory charters |
| `.github/` | CI, CodeQL, dependency review, Dependabot, PR and bug-report templates |

Dependencies only go one way (`tests` → `crm` → `framework`), enforced by a test.

## Continuous integration

Every push and pull request runs lint (`ruff`), types (`mypy --strict`), unit tests on Python 3.12 and 3.13 (coverage ≥ 80 %), security scans (`bandit`, `pip-audit`, CodeQL), the E2E suite in headless Chrome and the defect-detection job. Weekday mornings add a flakiness check (3 random-order runs). Reports are uploaded as artifacts.
