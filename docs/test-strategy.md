# Test strategy

Short, ISTQB-style description of what is tested, how test cases are designed, and what the suite does **not** cover.

## 1. Scope

| In scope | Out of scope |
|---|---|
| Account creation (user, then company), login, forgot/reset password, subscription offer selection | Payment on the provider's page (only the redirect is checked) |
| Field validation, error messages, redirects, access control of protected pages | Performance, load, accessibility, cross-browser (Chrome only) |
| Secrets handling inside the test framework itself | Security testing of the application (this is functional automation) |

**Test object:** the web application *RapidoCRM*, no longer reachable. The suite therefore runs against a small **demo app** (`demo_app/`) that reproduces the same screens, field names, validation rules and French messages. Point `BASE_URL` at any compatible environment to reuse the tests.

## 2. Test design techniques

| Technique | Where it is applied |
|---|---|
| Equivalence partitioning | E-mail format (valid / missing `@` / missing domain / spaces), empty vs. filled required fields |
| Boundary value analysis | Password length: 7 characters rejected, 8 accepted (`MIN_PASSWORD_LENGTH`) |
| Decision table | Registration form: each required field empty in turn, then all empty; mismatching confirmation |
| State transition | Registered → logged in → company created → offer selected |
| Error guessing | Already-registered e-mail or company, direct access to a protected URL without a session |

## 3. Prioritisation (risk-based)

Markers select the depth of a run: `pytest -m smoke` (5 tests, minutes of feedback), `-m regression` (full functional set), `-m negative` (error paths), `-m ui` (static page content), `-m mailbox` (needs a mailbox backend). Every browser test also carries `e2e`.

Highest risk, hence smoke: login with valid credentials, registration, company creation, subscription, password reset.

## 4. Traceability

| Feature | Tests | Folder |
|---|---|---|
| Login | 15 | `tests/functional/login/` |
| User registration | 22 | `tests/functional/register_user/` |
| Company registration | 17 | `tests/functional/register_company/` |
| Forgot / reset password | 14 | `tests/functional/reset_password/` |
| Framework (config, redaction, drivers, mail, reporting, demo app), incl. property-based tests | 105 unit tests | `tests/unit/` |

## 5. Test data

Generated per test by `DataFactory` with unique, throw-away values (reserved `example.com` domain), so tests are independent: they run in parallel (`-n 4`) and in random order (`pytest-randomly`), each with a 120 s timeout. Real credentials never appear in the repository: they come from the environment (see `.env.example`) and are masked in logs, network captures and report output.

## 6. Environments

| Environment | How | Used for |
|---|---|---|
| Local demo app | `pytest --demo-app` | Default, CI |
| Any other URL | `BASE_URL=... pytest` | Reuse against a real deployment |
| Real mailbox | `MAILBOX_BACKEND=imap` | Reset-password mail check |

## 7. Reporting and defect evidence

Each run writes a self-contained HTML report to `reports/`. On failure the framework also stores a screenshot, the browser's network log (secrets redacted) and the step log. CI uploads the folder as an artifact. Defects are reported with `.github/ISSUE_TEMPLATE/bug_report.md` (steps, expected/actual, severity vs. priority, evidence).

## 8. Exit criteria

Merge only when lint, type checks, unit tests (coverage ≥ 80 %), security scans and the E2E suite are green. The E2E suite also runs every weekday morning to catch regressions and flaky tests.

## 9. Known limitations and observations

- The demo app is a re-creation: passing here does not prove the real RapidoCRM behaves identically. A few behaviours (message for an unregistered login, redirect of anonymous users to `/login`) are assumptions from the original tests and could not be re-verified.
- The "forgot password" screen answers differently for unknown and known addresses. On a real product this lets an attacker enumerate accounts; the test documents the current behaviour, and it would be worth raising as a finding.
- Chrome only; no visual or accessibility checks.
