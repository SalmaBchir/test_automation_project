# Test execution report

> **Generated file, do not edit.** Source: `reports/results.json` of the run of 2026-12-09 20:15 UTC on `e5f26e4`. Regenerate with `python -m tools.test_management`.

## 1. Run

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

## 2. Results

199 test cases linked to 28 requirements, 198 executed, pass rate **99.5 %** of the executed tests.

| Result | Tests | Share |
|---|--:|--:|
| Pass | 197 | 99.0 % |
| Fail | 0 | 0.0 % |
| Blocked | 0 | 0.0 % |
| Known defect | 1 | 0.5 % |
| Not run | 1 | 0.5 % |

## 3. Results by requirement

| Requirement | Title | Priority | Tests | Pass | Fail | Blocked | Known defect | Not run | Status |
|---|---|---|--:|--:|--:|--:|--:|--:|---|
| REQ-AUTH-01 | A registered user can log in and resumes where the onboarding stopped | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-AUTH-02 | A login attempt that cannot succeed is refused with a clear message | High | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-SES-01 | A session lasts until the user logs out, then cannot be used any more | High | 6 | 6 | 0 | 0 | 0 | 0 | Passed |
| REQ-ACC-01 | Each page opens only for the account stage that may see it | High | 26 | 26 | 0 | 0 | 0 | 0 | Passed |
| REQ-UI-01 | Each public page shows its title, labels and links | Low | 9 | 9 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-01 | A visitor can create an account and continues with the company | High | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-02 | The registration form validates every field | High | 41 | 41 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-03 | An e-mail address that is already registered cannot register again | High | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-01 | A registered user can register their company and continues with the offer | Medium | 2 | 2 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-02 | The company form validates its fields | Medium | 9 | 9 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-03 | A company that is already registered cannot be registered again | Medium | 2 | 2 | 0 | 0 | 0 | 0 | Passed |
| REQ-SUB-01 | A customer can choose the trial offer and reach the dashboard | High | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-ONB-01 | A customer can finish the whole onboarding, leave, and come back where they stopped | High | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-PWD-01 | A user can ask for a password reset link by e-mail | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-PWD-02 | With the link, the user can choose a new password and log in with it | High | 9 | 9 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-01 | Responses carry the protective HTTP headers and reveal nothing about the server | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-02 | The session cookie is protected against scripts, cross-site requests and plain HTTP | High | 2 | 1 | 0 | 0 | 0 | 1 | Passed |
| REQ-SEC-03 | A form posted without a valid CSRF token is rejected | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-04 | Submitted values cannot inject script or SQL | High | 7 | 7 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-05 | The application does not reveal which e-mail addresses have an account | High | 2 | 1 | 0 | 0 | 1 | 0 | **Known defect** |
| REQ-SEC-06 | A password reset link works only once | High | 1 | 1 | 0 | 0 | 0 | 0 | Passed |
| REQ-A11Y-01 | Pages have no serious automatically detectable accessibility violation | Medium | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-01 | The forms can be used with the keyboard | Low | 2 | 2 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-02 | Form fields use the right input type and the password is masked | Low | 2 | 2 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-03 | Pages fit a phone screen | Low | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-04 | Pages run without JavaScript errors or console errors | Low | 6 | 6 | 0 | 0 | 0 | 0 | Passed |
| REQ-ROB-01 | Boundary, random and very long inputs never break the application | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-TST-01 | The test tools themselves are trustworthy | Medium | 5 | 5 | 0 | 0 | 0 | 0 | Passed |

## 4. Results by priority

Number of requirements per status (priority comes from the risk rating, see the [test plan](test-plan.md)).

| Priority | Passed | Known defect | Failed | Blocked | Not run |
|---|--:|--:|--:|--:|--:|
| High | 17 | 1 | 0 | 0 | 0 |
| Medium | 5 | 0 | 0 | 0 | 0 |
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
| `TC-SEC-02-02` `tests/non_functional/security/test_http_hardening.py::test_session_cookie_is_secure_over_https` | REQ-SEC-02 | Not run: The system under test is served over plain HTTP |

## 6. Stability and speed

Tests re-run after a driver-level error: **0**. Framework unit tests: 363 passed, 0 not passing.

Slowest test cases:

| Test | Duration |
|---|--:|
| `TC-ONB-01-01` `tests/acceptance/test_parcours_integration.py::test_de_linscription_au_tableau_de_bord_avec_loffre_dessai` | 12.1 s |
| `TC-REG-03-03` `tests/functional/register_user/test_already_registered.py::test_already_registered[same-names]` | 11.9 s |
| `TC-REG-02-14` `tests/functional/combinatorial/test_registration_pairwise.py::test_registration_form_shows_exactly_the_expected_messages[empty-empty-malformed-too-short-same]` | 11.6 s |
| `TC-PWD-02-07` `tests/functional/reset_password/test_reset_password_invalid.py::test_reset_password_below_minimum_length[7-chars]` | 11.5 s |
| `TC-COM-02-05` `tests/functional/register_company/test_company_register_empty.py::test_company_register_blank_required_field[whitespace-name]` | 11.4 s |
