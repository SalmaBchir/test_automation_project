# Test summary (completion report)

> **Generated file, do not edit.** Source: `reports/results.json` and `playwright/test-results/results.json` (api, chromium) of the run of 2026-12-10 13:04 UTC on `376f1bd`. Regenerate with `python -m tools.test_management --playwright`.

## 1. Summary

537 test cases verify 41 requirements: **535 passed**, 0 failed, 0 blocked, 1 known defect, 1 not run. The exit criteria of the [test plan](test-plan.md) are met.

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

## 2. Exit criteria

| Exit criterion | Result | Evidence |
|---|---|---|
| Every requirement is exercised by at least one executed test | met | 41 of 41 requirements |
| No test of the system under test failed or is blocked | met | 0 failed, 0 blocked |
| No High-priority requirement is failed, blocked or not run | met | 28 of 28 High requirements |
| Every known defect is documented with a reason | met | 1 known defect(s), 0 without a reason |
| The unit tests of the framework all pass | met | 416 passed, 0 not passing |

## 3. Results

| Result | Tests | Share |
|---|--:|--:|
| Pass | 535 | 99.6 % |
| Fail | 0 | 0.0 % |
| Blocked | 0 | 0.0 % |
| Known defect | 1 | 0.2 % |
| Not run | 1 | 0.2 % |

Details per requirement, failures and timings: [test-execution-report.md](test-execution-report.md).

## 4. Traceability: requirement to test cases

| Requirement | Title | Priority | Tests | Status |
|---|---|---|--:|---|
| REQ-AUTH-01 | A registered user can log in and resumes where the onboarding stopped | High | 11 | Passed |
| REQ-AUTH-02 | A login attempt that cannot succeed is refused with a clear message | High | 18 | Passed |
| REQ-SES-01 | A session lasts until the user logs out, then cannot be used any more | High | 10 | Passed |
| REQ-ACC-01 | Each page opens only for the account stage that may see it | High | 34 | Passed |
| REQ-UI-01 | Each public page shows its title, labels and links | Low | 10 | Passed |
| REQ-REG-01 | A visitor can create an account and continues with the company | High | 4 | Passed |
| REQ-REG-02 | The registration form validates every field | High | 52 | Passed |
| REQ-REG-03 | An e-mail address that is already registered cannot register again | High | 4 | Passed |
| REQ-COM-01 | A registered user can register their company and continues with the offer | Medium | 3 | Passed |
| REQ-COM-02 | The company form validates its fields | Medium | 11 | Passed |
| REQ-COM-03 | A company that is already registered cannot be registered again | Medium | 3 | Passed |
| REQ-SUB-01 | A customer can choose the trial offer and reach the dashboard | High | 6 | Passed |
| REQ-ONB-01 | A customer can finish the whole onboarding, leave, and come back where they stopped | High | 4 | Passed |
| REQ-PWD-01 | A user can ask for a password reset link by e-mail | High | 11 | Passed |
| REQ-PWD-02 | With the link, the user can choose a new password and log in with it | High | 13 | Passed |
| REQ-SEC-01 | Responses carry the protective HTTP headers and reveal nothing about the server | High | 12 | Passed |
| REQ-SEC-02 | The session cookie is protected against scripts, cross-site requests and plain HTTP | High | 3 | Passed |
| REQ-SEC-03 | A form posted without a valid CSRF token is rejected | High | 8 | Passed |
| REQ-SEC-04 | Submitted values cannot inject script or SQL | High | 11 | Passed |
| REQ-SEC-05 | The application does not reveal which e-mail addresses have an account | High | 3 | Known defect |
| REQ-SEC-06 | A password reset link works only once | High | 2 | Passed |
| REQ-A11Y-01 | Pages have no serious automatically detectable accessibility violation | Medium | 17 | Passed |
| REQ-USA-01 | The forms can be used with the keyboard | Low | 4 | Passed |
| REQ-USA-02 | Form fields use the right input type and the password is masked | Low | 3 | Passed |
| REQ-USA-03 | Pages fit a phone screen | Low | 7 | Passed |
| REQ-USA-04 | Pages run without JavaScript errors or console errors | Low | 9 | Passed |
| REQ-ROB-01 | Boundary, random and very long inputs never break the application | High | 8 | Passed |
| REQ-TST-01 | The test tools themselves are trustworthy | Medium | 5 | Passed |
| REQ-CMP-01 | The public pages and the login form behave the same in the three browser engines | Medium | 5 | Passed |
| REQ-API-01 | The API publishes its OpenAPI contract and every response conforms to it | High | 19 | Passed |
| REQ-API-02 | A visitor can create an account through the API | High | 40 | Passed |
| REQ-API-03 | A user can sign in for an access token, use it, revoke it, and it expires | High | 22 | Passed |
| REQ-API-04 | Protected operations refuse unauthenticated calls, and a user cannot reach another user's account | High | 25 | Passed |
| REQ-API-05 | The company, the subscription and the deletion of an account work in the order of the onboarding | High | 33 | Passed |
| REQ-API-06 | A password can be reset through the API without revealing which accounts exist | High | 23 | Passed |
| REQ-API-07 | Repeated failed sign-ins are throttled | High | 8 | Passed |
| REQ-API-08 | Malformed requests are refused cleanly and never crash the API | Medium | 48 | Passed |
| REQ-API-09 | API responses are protected and expose no secret | High | 15 | Passed |
| REQ-INT-01 | The website and the API serve the same accounts | High | 6 | Passed |
| REQ-INT-02 | What is entered on the website is stored and reported by the API exactly as entered | Medium | 9 | Passed |
| REQ-INT-03 | A credential or a session revoked through one channel stops working through the other | High | 4 | Passed |

The full matrix, with every test case, is in [requirements-traceability.xlsx](requirements-traceability.xlsx).

## 5. Deviations from the test plan

- `tests/non_functional/security/test_http_hardening.py::test_session_cookie_is_secure_over_https` was skipped: The system under test is served over plain HTTP.

## 6. Known defects

| Test | Requirement | Known defect |
|---|---|---|
| `TC-SEC-05-02` `tests/non_functional/security/test_password_reset_security.py::test_forgot_password_does_not_reveal_whether_an_email_is_registered` | REQ-SEC-05 | Known issue, same behaviour as the original system: the forgot-password form tells registered and unknown addresses apart, which lets an attacker list accounts. |

## 7. Residual risks

| Requirement | Priority | Not verified, or verified only in part |
|---|---|---|
| REQ-ACC-01 | High | Only the account stages of the demo app are modelled; roles and permissions inside a company do not exist yet. |
| REQ-SUB-01 | High | The offer choice is only exercised inside the end-to-end journeys, not offer by offer. The payment on the provider's page is out of scope. |
| REQ-PWD-02 | High | The e-mail is read from the demo app's HTTP outbox; delivery through a real mail server is only checked when MAILBOX_BACKEND=imap is configured. |
| REQ-SEC-02 | High | The Secure flag can only be checked when the system under test is served over HTTPS; the check is skipped on the plain-HTTP demo app. |
| REQ-SEC-05 | High | Known issue inherited from RapidoCRM: the forgot-password screen tells known and unknown addresses apart. The test is a strict expected failure (xfail) until the behaviour is changed. |
| REQ-A11Y-01 | Medium | Automated checks find only part of the possible problems. A complete review also needs manual keyboard, focus, contrast and screen-reader checks. |
| REQ-CMP-01 | Medium | Desktop engines only: no real devices, no older browser versions. The Selenium suite runs Chrome only. |
| REQ-API-01 | High | Responses are checked as they are produced by the tests: a status or a field that no test provokes is not checked. |
| REQ-API-03 | High | Tokens are opaque and kept in memory: there is no refresh token and no token introspection. |
| REQ-API-04 | High | There is no administrator role in the application, so function-level authorization (OWASP API5) has nothing to test. |
| REQ-API-05 | High | Payment itself happens on the provider's page and is not tested. |
| REQ-API-06 | High | Delivery of the e-mail through a real mail server is not tested (the demo outbox is read). |
| REQ-API-07 | High | Throttling is per address in memory: there is no per-IP limit and no global rate limit. |
| REQ-INT-01 | High | Only the demo app's own channels are combined: no mobile client, no third-party identity provider. |
| REQ-INT-02 | Medium | Payment is not exercised: a paid offer is checked up to the redirect to the payment provider, which is not part of the system under test. |
| REQ-INT-03 | High | A password change from inside a signed-in session does not exist in the demo app, so it is not tested. |
