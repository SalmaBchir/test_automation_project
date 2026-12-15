# Test execution report

> **Generated file, do not edit.** Source: `reports/results.json` and `playwright/test-results/results.json` (api, chromium) of the run of 2026-12-10 13:04 UTC on `376f1bd`. Regenerate with `python -m tools.test_management --playwright`.

## 1. Run

| Item | Value |
|---|---|
| System under test | RapidoCRM demo app (http://127.0.0.1:5000) |
| Environment | LOCAL |
| Commit | `376f1bde7d921a1f78a916493912011f5bf9c0e9` |
| Started | 2026-12-10 13:04 UTC |
| Duration | 3 min 55 s |
| Command | `pytest --demo-app -n 4 -q -p no:cacheprovider` |
| Deselected tests | 0 |
| Tools | Python 3.13.18, Selenium 4.54.0, pytest 9.2.0 |
| Platform | Linux-6.18.44-fc-v1478-x86_64-with-glibc2.39 |
| Playwright run | 2026-12-10T13:09:12.384Z, 1 min 11 s, browsers: api, chromium |

## 2. Results

537 test cases linked to 41 requirements, 536 executed, pass rate **99.8 %** of the executed tests.

| Result | Tests | Share |
|---|--:|--:|
| Pass | 535 | 99.6 % |
| Fail | 0 | 0.0 % |
| Blocked | 0 | 0.0 % |
| Known defect | 1 | 0.2 % |
| Not run | 1 | 0.2 % |

By framework (a Playwright test counts once per browser):

| Framework | Tests | Pass | Fail | Blocked | Known defect | Not run |
|---|--:|--:|--:|--:|--:|--:|
| Playwright (api) | 57 | 57 | 0 | 0 | 0 | 0 |
| Playwright (chromium) | 90 | 90 | 0 | 0 | 0 | 0 |
| Selenium + pytest | 390 | 388 | 0 | 0 | 1 | 1 |

## 3. Results by requirement

| Requirement | Title | Priority | Tests | Pass | Fail | Blocked | Known defect | Not run | Status |
|---|---|---|--:|--:|--:|--:|--:|--:|---|
| REQ-AUTH-01 | A registered user can log in and resumes where the onboarding stopped | High | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-AUTH-02 | A login attempt that cannot succeed is refused with a clear message | High | 18 | 18 | 0 | 0 | 0 | 0 | Passed |
| REQ-SES-01 | A session lasts until the user logs out, then cannot be used any more | High | 10 | 10 | 0 | 0 | 0 | 0 | Passed |
| REQ-ACC-01 | Each page opens only for the account stage that may see it | High | 34 | 34 | 0 | 0 | 0 | 0 | Passed |
| REQ-UI-01 | Each public page shows its title, labels and links | Low | 10 | 10 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-01 | A visitor can create an account and continues with the company | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-02 | The registration form validates every field | High | 52 | 52 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-03 | An e-mail address that is already registered cannot register again | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-01 | A registered user can register their company and continues with the offer | Medium | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-02 | The company form validates its fields | Medium | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-03 | A company that is already registered cannot be registered again | Medium | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-SUB-01 | A customer can choose the trial offer and reach the dashboard | High | 6 | 6 | 0 | 0 | 0 | 0 | Passed |
| REQ-ONB-01 | A customer can finish the whole onboarding, leave, and come back where they stopped | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-PWD-01 | A user can ask for a password reset link by e-mail | High | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-PWD-02 | With the link, the user can choose a new password and log in with it | High | 13 | 13 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-01 | Responses carry the protective HTTP headers and reveal nothing about the server | High | 12 | 12 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-02 | The session cookie is protected against scripts, cross-site requests and plain HTTP | High | 3 | 2 | 0 | 0 | 0 | 1 | Passed |
| REQ-SEC-03 | A form posted without a valid CSRF token is rejected | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-04 | Submitted values cannot inject script or SQL | High | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-05 | The application does not reveal which e-mail addresses have an account | High | 3 | 2 | 0 | 0 | 1 | 0 | **Known defect** |
| REQ-SEC-06 | A password reset link works only once | High | 2 | 2 | 0 | 0 | 0 | 0 | Passed |
| REQ-A11Y-01 | Pages have no serious automatically detectable accessibility violation | Medium | 17 | 17 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-01 | The forms can be used with the keyboard | Low | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-02 | Form fields use the right input type and the password is masked | Low | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-03 | Pages fit a phone screen | Low | 7 | 7 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-04 | Pages run without JavaScript errors or console errors | Low | 9 | 9 | 0 | 0 | 0 | 0 | Passed |
| REQ-ROB-01 | Boundary, random and very long inputs never break the application | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-TST-01 | The test tools themselves are trustworthy | Medium | 5 | 5 | 0 | 0 | 0 | 0 | Passed |
| REQ-CMP-01 | The public pages and the login form behave the same in the three browser engines | Medium | 5 | 5 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-01 | The API publishes its OpenAPI contract and every response conforms to it | High | 19 | 19 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-02 | A visitor can create an account through the API | High | 40 | 40 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-03 | A user can sign in for an access token, use it, revoke it, and it expires | High | 22 | 22 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-04 | Protected operations refuse unauthenticated calls, and a user cannot reach another user's account | High | 25 | 25 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-05 | The company, the subscription and the deletion of an account work in the order of the onboarding | High | 33 | 33 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-06 | A password can be reset through the API without revealing which accounts exist | High | 23 | 23 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-07 | Repeated failed sign-ins are throttled | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-08 | Malformed requests are refused cleanly and never crash the API | Medium | 48 | 48 | 0 | 0 | 0 | 0 | Passed |
| REQ-API-09 | API responses are protected and expose no secret | High | 15 | 15 | 0 | 0 | 0 | 0 | Passed |
| REQ-INT-01 | The website and the API serve the same accounts | High | 6 | 6 | 0 | 0 | 0 | 0 | Passed |
| REQ-INT-02 | What is entered on the website is stored and reported by the API exactly as entered | Medium | 9 | 9 | 0 | 0 | 0 | 0 | Passed |
| REQ-INT-03 | A credential or a session revoked through one channel stops working through the other | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |

## 4. Results by priority

Number of requirements per status (priority comes from the risk rating, see the [test plan](test-plan.md)).

| Priority | Passed | Known defect | Failed | Blocked | Not run |
|---|--:|--:|--:|--:|--:|
| High | 27 | 1 | 0 | 0 | 0 |
| Medium | 8 | 0 | 0 | 0 | 0 |
| Low | 5 | 0 | 0 | 0 | 0 |

## 5. Anomalies

### Failed tests

None.

### Blocked tests (precondition or tear-down error)

None.

### Known defects (strict expected failures)

| Test | Requirement | Actual result |
|---|---|---|
| `TC-SEC-05-02` `tests/non_functional/security/test_password_reset_security.py::test_forgot_password_does_not_reveal_whether_an_email_is_registered` | REQ-SEC-05 | Fails as documented: Known issue, same behaviour as the original system: the forgot-password form tells registered and unknown addresses apart, which lets an attacker list accounts. |

### Tests not run

| Test | Requirement | Actual result |
|---|---|---|
| `TC-SEC-02-03` `tests/non_functional/security/test_http_hardening.py::test_session_cookie_is_secure_over_https` | REQ-SEC-02 | Not run: The system under test is served over plain HTTP |

## 6. Stability and speed

Tests re-run after a driver-level error: **0**. Framework unit tests: 416 passed, 0 not passing.

Slowest test cases:

| Test | Duration |
|---|--:|
| `TC-ROB-01-01` `tests/non_functional/robustness/test_form_robustness.py::test_company_form_handles_any_input` | 14.5 s |
| `TC-SES-01-08` `tests/functional/session/test_session.py::test_logging_out_in_one_tab_ends_the_session_in_the_other_tabs` | 12.2 s |
| `TC-REG-01-03` `tests/functional/register_user/test_redirects_from_register_page.py::test_navigate_to_login_page` | 12.1 s |
| `TC-INT-02-07` `tests/integration/api_selenium/test_subscription_flow.py::test_an_offer_chosen_through_the_api_opens_the_dashboard_on_the_website` | 11.8 s |
| `TC-COM-01-03` `tests/functional/register_company/test_redirects_from_company_register_page.py::test_navigate_to_login_page` | 11.7 s |
