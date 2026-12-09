# Test summary (completion report)

> **Generated file, do not edit.** Source: `reports/results.json` of the run of 2026-12-09 20:15 UTC on `e5f26e4`. Regenerate with `python -m tools.test_management`.

## 1. Summary

199 test cases verify 28 requirements: **197 passed**, 0 failed, 0 blocked, 1 known defect, 1 not run. The exit criteria of the [test plan](test-plan.md) are met.

| Item | Value |
|---|---|
| System under test | RapidoCRM (http://127.0.0.1:5000) |
| Environment | LOCAL |
| Commit | `e5f26e4fdce0c987d679b58963e95abc0d4fb840` |
| Started | 2026-12-09 20:15 UTC |
| Duration | 3 min 6 s |
| Command | `pytest --demo-app -n 4 -q -p no:cacheprovider` |
| Deselected tests | 0 |
| Tools | Python 3.13.18, Selenium 4.54.0, pytest 9.2.0 |
| Platform | Linux-6.18.44-fc-v1422-x86_64-with-glibc2.39 |

## 2. Exit criteria

| Exit criterion | Result | Evidence |
|---|---|---|
| Every requirement is exercised by at least one executed test | met | 28 of 28 requirements |
| No test of the system under test failed or is blocked | met | 0 failed, 0 blocked |
| No High-priority requirement is failed, blocked or not run | met | 18 of 18 High requirements |
| Every known defect is documented with a reason | met | 1 known defect(s), 0 without a reason |
| The unit tests of the framework all pass | met | 363 passed, 0 not passing |

## 3. Results

| Result | Tests | Share |
|---|--:|--:|
| Pass | 197 | 99.0 % |
| Fail | 0 | 0.0 % |
| Blocked | 0 | 0.0 % |
| Known defect | 1 | 0.5 % |
| Not run | 1 | 0.5 % |

Details per requirement, failures and timings: [test-execution-report.md](test-execution-report.md).

## 4. Traceability: requirement to test cases

| Requirement | Title | Priority | Tests | Status |
|---|---|---|--:|---|
| REQ-AUTH-01 | A registered user can log in and resumes where the onboarding stopped | High | 8 | Passed |
| REQ-AUTH-02 | A login attempt that cannot succeed is refused with a clear message | High | 11 | Passed |
| REQ-SES-01 | A session lasts until the user logs out, then cannot be used any more | High | 6 | Passed |
| REQ-ACC-01 | Each page opens only for the account stage that may see it | High | 26 | Passed |
| REQ-UI-01 | Each public page shows its title, labels and links | Low | 9 | Passed |
| REQ-REG-01 | A visitor can create an account and continues with the company | High | 3 | Passed |
| REQ-REG-02 | The registration form validates every field | High | 41 | Passed |
| REQ-REG-03 | An e-mail address that is already registered cannot register again | High | 3 | Passed |
| REQ-COM-01 | A registered user can register their company and continues with the offer | Medium | 2 | Passed |
| REQ-COM-02 | The company form validates its fields | Medium | 9 | Passed |
| REQ-COM-03 | A company that is already registered cannot be registered again | Medium | 2 | Passed |
| REQ-SUB-01 | A customer can choose the trial offer and reach the dashboard | High | 3 | Passed |
| REQ-ONB-01 | A customer can finish the whole onboarding, leave, and come back where they stopped | High | 3 | Passed |
| REQ-PWD-01 | A user can ask for a password reset link by e-mail | High | 8 | Passed |
| REQ-PWD-02 | With the link, the user can choose a new password and log in with it | High | 9 | Passed |
| REQ-SEC-01 | Responses carry the protective HTTP headers and reveal nothing about the server | High | 8 | Passed |
| REQ-SEC-02 | The session cookie is protected against scripts, cross-site requests and plain HTTP | High | 2 | Passed |
| REQ-SEC-03 | A form posted without a valid CSRF token is rejected | High | 4 | Passed |
| REQ-SEC-04 | Submitted values cannot inject script or SQL | High | 7 | Passed |
| REQ-SEC-05 | The application does not reveal which e-mail addresses have an account | High | 2 | Known defect |
| REQ-SEC-06 | A password reset link works only once | High | 1 | Passed |
| REQ-A11Y-01 | Pages have no serious automatically detectable accessibility violation | Medium | 8 | Passed |
| REQ-USA-01 | The forms can be used with the keyboard | Low | 2 | Passed |
| REQ-USA-02 | Form fields use the right input type and the password is masked | Low | 2 | Passed |
| REQ-USA-03 | Pages fit a phone screen | Low | 4 | Passed |
| REQ-USA-04 | Pages run without JavaScript errors or console errors | Low | 6 | Passed |
| REQ-ROB-01 | Boundary, random and very long inputs never break the application | High | 8 | Passed |
| REQ-TST-01 | The test tools themselves are trustworthy | Medium | 5 | Passed |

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
