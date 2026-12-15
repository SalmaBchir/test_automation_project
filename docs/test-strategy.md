# Test strategy

Short, ISTQB-style description of what is tested, how test cases are designed, and what the suite does **not** cover.

## 1. Scope

| In scope | Out of scope |
|---|---|
| Account creation (user, then company), login, forgot/reset password, subscription offer selection | Payment on the provider's page (only the redirect is checked) |
| Field validation, error messages, redirects, access control of protected pages | Cross-browser is covered by the Playwright suite only (this suite runs on Chrome) |
| Load and stress of the website with Apache JMeter: one visit replayed by 1 to 300 virtual users ([docs/performance/](performance/README.md)) | The capacity of a production system, endurance and sudden-peak tests, the JSON API under load |
| The JSON API of the demo app (`/api/v1`): contract, registration, sign-in with bearer tokens, onboarding, password reset, authorization, throttling | Functions reserved to an administrator (the demo app has no such role); fuzzing beyond the schema-aware checks of the suite |
| The website and the API together: accounts, credentials and sessions that must stay consistent between the two channels | A real payment (the paid-offer journey stops at the provider's URL) |
| Black-box security checks: headers, cookies, CSRF, injection, access control, session handling | Penetration testing, authenticated scanning, infrastructure |
| Accessibility (WCAG 2.x A/AA, automated), keyboard use, responsive layout, browser console; a manual campaign on five pages ([docs/accessibility/](accessibility/README.md)) | Accessibility with a screen reader: the NVDA test cases are written but not run |
| Secrets handling inside the test framework itself | |

**Test object:** the web application *RapidoCRM*, no longer reachable. The suite therefore runs against a small **demo app** (`demo_app/`) that reproduces the same screens, field names, validation rules and French messages. Point `BASE_URL` at any compatible environment to reuse the tests.

**The API is an addition.** RapidoCRM had no documented API. The demo app therefore also serves a small JSON API (`/api/v1`, described by an OpenAPI 3.1 document committed in `docs/api/openapi.json`) so that API testing is shown against something real rather than invented routes. It is documented as an addition in [api/README.md](api/README.md); the tests of the screens do not depend on it.

## 2. Black-box test design techniques

The tests only use what a user or an attacker can see (pages, HTTP responses, cookies): no access to the application's code or database.

| Technique | Where it is applied |
|---|---|
| Equivalence partitioning | E-mail format (valid / missing `@` / missing domain / spaces), empty vs. filled required fields |
| Boundary value analysis | Password length: 7 characters rejected, 8 accepted (`MIN_PASSWORD_LENGTH`) |
| Decision table | Registration form: each required field empty in turn, then all empty; mismatching confirmation |
| Pairwise (combinatorial) | `tests/functional/combinatorial/`: 5 fields × their classes reduced to 14 cases by `allpairspy`, each with an expected-result oracle |
| State transition | Account stage (anonymous → registered → company created → subscribed) × page: who may open what (`tests/non_functional/security/test_access_control.py`) |
| Error guessing | Already-registered e-mail or company, direct URL access, back button after logout, reused reset link, deleted session cookie |
| Robustness (fuzzing) | `tests/non_functional/robustness/`: boundary and random strings (Hypothesis, Faker) must never produce a server error |
| Security (black-box) | Security headers and CSP, cookie flags, CSRF, XSS and SQL-injection payloads, user enumeration, session replay after logout, single-use reset link |
| Accessibility | axe-core (WCAG 2.x A/AA) on every public page |
| Usability | Keyboard-only navigation, no horizontal scroll on small screens, no JavaScript errors in the console |
| Contract testing | `tests/api/`: every response of the API (status, headers, content type, body) is checked against the OpenAPI document, so a leaked field or a changed type fails the test that triggered it |
| Authorization (OWASP API Top 10) | `tests/api/test_authorization.py`: broken object-level authorization (BOLA), missing or malformed credentials, a browser cookie that must not open the API, mass assignment, excessive data exposure |
| Integration of the two channels | `tests/integration/api_selenium/` (Python) and `playwright/tests/system/hybrid/` (TypeScript): the API creates and deletes the data and reads back what the screens did to it; the browser does what only a browser can. They found a real inconsistency: a password reset on the website left the API tokens valid (fixed, and kept as an injectable defect) |
| Consumer contract | `playwright/tests/api/`: the expectations of a client written as strict Zod schemas, compared with the OpenAPI document by `contract.spec.ts` |
| Time-dependent behaviour | Token and reset-link expiry, login lockout: the demo app's `/_dev/age` hook moves one timestamp into the past instead of waiting 15 minutes |
| Exploratory | Time-boxed charters in [exploratory-charters.md](exploratory-charters.md) |

### Three layers on the API, three questions

The same JSON API is tested from three places. They are kept apart on purpose: a scenario automated three times would triple the maintenance and prove nothing more.

| Layer | Folder | Question it answers |
|---|---|---|
| Python, requests | `tests/api/` (82 test functions, 176 cases) | Does every response keep the contract, including at the boundaries, under fuzzing, at expiry and under lockout? |
| Python, requests + Selenium | `tests/integration/api_selenium/` (14 test functions, 15 cases) | Do the website and the API serve the same accounts, and does a credential revoked through one channel stop working through the other? |
| TypeScript, Playwright | `playwright/tests/api/` (57 tests, no browser) and `playwright/tests/system/hybrid/` (3 tests) | Does the API give a client what the client relies on (strict Zod schemas), before any browser starts in CI, and does a journey that crosses the two channels hold? |

### Business-readable scenarios (Cucumber / Gherkin)

`tests/acceptance/` holds 31 acceptance scenarios in French (`# language: fr`), run by `pytest-bdd` with `pytest -m bdd`. Gherkin is used where a non-technical reader should be able to check the rule (registration, login, access control, password reset, full journey). Technical checks (headers, fuzzing, accessibility) stay in plain pytest: Gherkin adds nothing there. Step definitions reuse the same page objects, so there is one implementation per action.

## 3. Prioritisation (risk-based, see [risk-assessment.md](risk-assessment.md))

Markers select the depth of a run: `pytest -m smoke` (the critical path, minutes of feedback), `-m regression` (full functional set), `-m negative` (error paths), `-m ui` (static page content), `-m mailbox` (needs a mailbox backend), `-m bdd`, `-m security`, `-m a11y`, `-m usability`, `-m robustness`. Every browser test also carries `e2e`.

Highest risk, hence smoke (the ratings are in [risk-assessment.md](risk-assessment.md)): login with valid credentials, registration, company creation, subscription, password reset.

## 4. Traceability

Every test is linked to a requirement. The links are not maintained in a table by hand: [`docs/test-management/requirements.toml`](test-management/requirements.toml) lists the requirements (risk, acceptance criterion) and, for each, the tests that verify it. At collection time the `traceability` plugin marks each test with its requirement(s) and **stops the run if a test has none** (`strict_traceability`), so a test cannot exist without a reason. After each run the matrix, the test cases and the reports are generated from the real results (`python -m tools.test_management`); see the [test plan](test-management/test-plan.md) §5.

| Requirement area | Requirements | Priority |
|---|:-:|:-:|
| Authentication, session, access control | 4 | High |
| Registration | 3 | High |
| Subscription and onboarding | 2 | High |
| Password reset | 2 | High |
| Security (black-box) | 6 | High |
| API (contract, authentication, authorization, onboarding, reset, throttling, robustness, hardening) | 9 | High |
| API + UI (accounts, data and sessions shared by the two channels) | 3 | High |
| Robustness | 1 | High |
| Company registration | 3 | Medium |
| Accessibility (automated) | 1 | Medium |
| Compatibility (Playwright, three browsers) | 1 | Medium |
| Test tooling | 1 | Medium |
| Usability and page content | 5 | Low |

Tests of the framework itself (`tests/unit/`) verify the tooling and are excluded from the requirement check. The Playwright suite uses the same catalogue: each of its tests cites its requirements with `trace('REQ-…')`, the catalogue lists the spec files in a `playwright` field, and a Python unit test fails if the two disagree.

## 5. Test data and stability policy

Data are generated per test (`DataFactory`, Faker `fr_FR`) with unique, throw-away values (reserved `example.com` domain), so tests are independent. Real credentials never appear in the repository: they come from the environment (see `.env.example`) and are masked in logs, network captures and report output.

| Risk | Measure |
|---|---|
| Slow, fragile set-up through the UI | Preconditions are created through HTTP (`AppClient`) and the session cookie is injected into the browser (`browser_session` fixture); the UI is only used for what is being tested |
| Timing problems | Explicit waits only, never `sleep`; a click or a typing is retried (max 3) **only** on `StaleElementReference` / `ElementClickIntercepted`, never on `NoSuchElement`, which would hide a defect or a wrong locator |
| Reading a page that is still being replaced | `wait_for_texts_of` waits for the new content before reading it (a race found and fixed while stabilising the suite) |
| Order dependence, shared state | Parallel (`-n 4`) and random order (`pytest-randomly`); a 120 s timeout per test |
| Browser crash, grid hiccup | CI re-runs a test once, **only** for driver-level errors (`--only-rerun`); assertion errors are never re-run |
| Flaky tests staying unnoticed | Scheduled job repeating the suite three times in random order, without re-run |
| Slow diagnosis | On failure: screenshot, browser network log, step log and a **redacted** DOM snapshot (form values and reset tokens removed) |
| Locked to one local browser | `SELENIUM_REMOTE_URL` runs the same tests on a Selenium Grid or a container |
| Dependencies ageing | Dependabot (pip, npm and Actions), `pip-audit`, dependency review on pull requests, CodeQL |

## 6. Environments

| Environment | How | Used for |
|---|---|---|
| Local demo app | `pytest --demo-app` | Default, CI |
| Any other URL | `BASE_URL=... pytest` | Reuse against a real deployment |
| Real mailbox | `MAILBOX_BACKEND=imap` | Reset-password mail check |

## 7. Reporting and defect evidence

Each run writes one human-readable report, Allure (`reports/allure-report`), and two machine-readable files: `reports/junit.xml` (for CI tools) and `reports/results.json` (the run log: every test with its requirement, preconditions, steps, expected result and outcome, used to generate the test-management documents). Every failed browser test carries its screenshot, browser console, network log (secrets redacted), redacted DOM snapshot and step log inside the report; failures are grouped as product defects, timeouts, test defects or infrastructure problems. CI uploads the folder as an artifact. Defects are reported with `.github/ISSUE_TEMPLATE/bug_report.md` (steps, expected/actual, severity vs. priority, evidence).

## 8. Exit criteria

The exit criteria of a test run are listed in the [test plan](test-management/test-plan.md) §4 and evaluated automatically in the generated [test summary](test-management/test-summary.md). Merge only when lint, type checks, unit tests (coverage ≥ 80 %), security scans, the E2E suite and the defect-detection job are green. The E2E suite also runs every weekday morning, with the flakiness check.

## 9. Do the tests really detect defects? (defect injection)

A green suite proves little if it would stay green on a broken application. `python -m tools.defect_detection` starts the demo app **with one deliberate defect at a time** (`DEMO_APP_DEFECTS=<id>`) and runs the tests meant to catch it. A baseline run on the correct application must pass first, so a detection cannot be a false alarm. The job fails if a defect is missed.

| Injected defect | What is wrong | Caught by (first failing test) |
|---|---|---|
| `password-min-7` | a 7-character password is accepted | `test_register_invalid.py::…test_register_password_below_minimum_length[7-chars]` |
| `duplicate-email` | an already registered e-mail can register again | `test_already_registered.py::test_already_registered` |
| `session-survives-logout` | logging out does not end the session | `test_session.py::test_back_button_after_logout_does_not_show_the_private_page` |
| `reset-link-reusable` | a reset link works several times | `test_password_reset_security.py::test_reset_link_can_only_be_used_once` |
| `no-csrf-check` | forms accepted without a CSRF token | `test_http_hardening.py::test_form_without_csrf_token_is_rejected` |
| `xss-reflected-name` | submitted values echoed unescaped | `test_injection.py::test_reflected_values_are_escaped` |
| `login-user-enumeration` | login tells unknown e-mails from wrong passwords | `test_injection.py::test_login_does_not_reveal_whether_an_email_is_registered` |
| `no-cache-control` | private pages can be cached | `test_http_hardening.py::test_private_pages_are_never_cached` |
| `open-dashboard` | dashboard reachable without signing in | `test_access_control.py::test_access_depends_on_how_far_the_account_has_progressed` |
| `api-mass-assignment` | registration applies fields the client must not set | `test_accounts.py::test_fields_the_client_must_not_set_are_ignored` |
| `api-password-hash-exposed` | the account resource contains the password hash | `test_response_hardening.py::test_the_account_resource_exposes_no_secret` |
| `api-no-login-throttle` | unlimited login attempts | `test_rate_limit.py::test_the_sixth_attempt_is_throttled_even_with_the_right_password` |
| `api-reset-user-enumeration` | a reset request answers 404 for an unknown address | `test_password_reset.py::test_a_known_and_an_unknown_address_get_the_same_answer` |
| `api-accepts-any-content-type` | request bodies parsed whatever their Content-Type | `test_robustness.py::test_a_body_that_is_not_json_is_refused_with_415` |
| `api-cookie-authentication` | the website's session cookie authenticates API requests | `test_authorization.py::test_the_session_cookie_of_the_website_does_not_open_the_api` |
| `api-bola` | any signed-in user can read or change any account | `test_authorization.py::test_a_user_cannot_read_another_users_account` |
| `api-tokens-never-expire` | access tokens and reset links never expire | `test_sessions.py::test_a_token_expires_after_fifteen_minutes` |
| `web-reset-keeps-api-tokens` | a password reset on the website leaves earlier API tokens valid | `test_login_flow.py::test_a_password_reset_on_the_website_signs_the_api_out` |
| `api-delete-keeps-web-session` | an account deleted through the API keeps its browser session | `test_login_flow.py::test_a_new_account_does_not_inherit_the_browser_session_of_a_deleted_one` |

Result of `python -m tools.defect_detection`, which the *Defect detection* job of the CI runs on every push: 19 of 19 defects detected by the Python suites. The Playwright suite maps 17 of them (the nine of the screens and the eight of the API) and catches all 17; the two defects between the channels need both channels driven by a real browser and stay with the Python integration tests (see [playwright/README.md](../playwright/README.md#does-the-suite-catch-defects)).

## 10. Alignment with Selenium's recommendations

Checked against the *Test practices* section of the Selenium documentation (encouraged and discouraged behaviours) and its WebDriver BiDi pages.

| Recommendation | Status | Where |
|---|:-:|---|
| Page object models, without assertions inside | applied | `crm/pages/` |
| Domain-specific language | applied | intent-named page methods; Gherkin scenarios in French |
| Generate application state without the UI | applied | `crm/client.py`, `browser_session` fixture |
| Mock external services | applied | mailbox read through the demo app's HTTP outbox; payment out of scope |
| Improved reporting | applied | Allure report with steps and categories; screenshot, network, console and DOM evidence on failure |
| Avoid sharing state, test independence | applied | unique data per test, random order, parallel runs |
| Sound locators | applied | `data-testid` first, semantic fallback, policy enforced by a test |
| Fresh browser per test | applied | `driver` fixture |
| Fluent API | not applied | page methods return nothing; chaining would add little here |
| Prefer WebDriver BiDi to the DevTools protocol | partly | console and JavaScript errors use BiDi; the network log still uses the driver's performance log because BiDi network events are not reliable enough in the Python bindings yet |
| Do not test e-mail, HTTP status codes or captchas through the browser | applied | mailbox and status codes go through `AppClient`; no captcha |
| No dependency between tests, no performance or link-spidering tests with Selenium | applied | performance is measured with JMeter, not Selenium (§1); no link spidering |

Standards used for the structure of this work: ISTQB CTFL 4.0 (test design techniques, risk-based testing), ISTQB CTAL-TAE v2.0 (architecture and automation practices, see [automation-architecture.md](automation-architecture.md)).

## 11. Known limitations and observations

- The demo app is a re-creation: passing here does not prove the real RapidoCRM behaves identically. A few behaviours (message for an unregistered login, redirect of anonymous users to `/login`) are assumptions from the original tests and could not be re-verified.
- The "forgot password" screen answers differently for unknown and known addresses. On a real product this lets an attacker enumerate accounts; the test is a strict `xfail` that documents the current behaviour, and it would be worth raising as a finding.
- The Selenium suite runs on Chrome only; the Playwright suite covers Chromium, Firefox and WebKit. Automated accessibility checks only find part of the possible problems; they do not replace a manual review. The [manual campaign](accessibility/README.md) found 6 defects on pages where axe-core is green, 4 of them invisible to axe-core even with all its rules; its NVDA test cases are still to be run by a person.
- The security tests are black-box checks of common weaknesses, not a penetration test.
