# test_automation_project

[![CI](https://github.com/SalmaBchir/test_automation_project/actions/workflows/ci.yml/badge.svg)](https://github.com/SalmaBchir/test_automation_project/actions/workflows/ci.yml)

End-to-end test automation for a CRM web app (registration, login, password reset, subscription): **Python, Selenium, Pytest, Page Object Model**.

> The original application (RapidoCRM) is retired, so the suite runs against a bundled demo app (`demo_app/`) that mirrors its screens and rules. Set `BASE_URL` to test another environment. Approach and limits: [docs/test-strategy.md](docs/test-strategy.md).

## Run it

Requires Python 3.11+ and Chrome.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

pytest --demo-app -m smoke      # 5 critical tests
pytest --demo-app -n 4          # full browser suite (68 tests), in parallel
pytest tests/unit               # framework unit tests (no browser)
```

Reports, screenshots and logs of failures are written to `reports/`. Settings come from environment variables; see [.env.example](.env.example).

## Layout

| Path | Content |
|---|---|
| `tests/` | Tests by feature, shared fixtures (`conftest.py`), unit tests (`unit/`) |
| `pages/` | Page objects: locators and actions, no assertions |
| `utils/` | Settings, driver factory, test data, mailbox client, secret redaction, reporting |
| `demo_app/` | Flask app used as the system under test |
| `.github/` | CI workflow, Dependabot, PR and bug-report templates |

## Continuous integration

Every push and pull request runs lint (`ruff`), types (`mypy --strict`), unit tests on Python 3.11 to 3.13 (coverage ≥ 80 %), security scans (`bandit`, `pip-audit`) and the E2E suite in headless Chrome (also every weekday morning), with the HTML report uploaded as an artifact.
