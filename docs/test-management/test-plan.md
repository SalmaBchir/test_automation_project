# Test plan

Project test plan, structured after ISO/IEC/IEEE 29119-3 (test documentation) and ISTQB CTFL 4.0. It says **what** is tested, **by whom**, **when** and **when to stop**. The *how* (techniques, automation design) is in [test-strategy.md](../test-strategy.md) and [automation-architecture.md](../automation-architecture.md) and is not repeated here.

| | |
|---|---|
| Test object | Web application *RapidoCRM*, reproduced by the bundled demo app (`demo_app/`) |
| Owner | Salma Bchir (test manager, test analyst and test automation engineer) |
| Test basis | [requirements.toml](requirements.toml): 41 requirements, each with a risk rating and acceptance criterion |
| Related | [risk-assessment.md](../risk-assessment.md), [exploratory-charters.md](../exploratory-charters.md) |

## 1. Test items and scope

The original application is no longer reachable, so the requirements were reconstructed from its observed behaviour and from the first version of the test suite (stated in the `source` field of each requirement). `BASE_URL` points the same tests at any compatible deployment.

| Area | Requirements | Priority | Levels |
|---|---|:-:|---|
| Authentication, session, access control | REQ-AUTH-01/02, REQ-SES-01, REQ-ACC-01 | High | System (UI), acceptance |
| Registration | REQ-REG-01/02/03 | High | System (UI), pairwise, acceptance |
| Subscription and onboarding | REQ-SUB-01, REQ-ONB-01 | High | System (UI), acceptance |
| Password reset | REQ-PWD-01/02 | High | System (UI), acceptance |
| Security (black-box) | REQ-SEC-01 to 06 | High | System (HTTP and UI) |
| JSON API | REQ-API-01 to 09 | High (08: Medium) | System (HTTP, OpenAPI contract) in Python and in TypeScript (Zod), unit for the contract checker |
| Website and API together | REQ-INT-01 to 03 | High (02: Medium) | Integration (API + browser), in Python (Selenium) and in TypeScript (Playwright) |
| Robustness | REQ-ROB-01 | High | System (property-based, fuzzing) |
| Company registration | REQ-COM-01/02/03 | Medium | System (UI) |
| Accessibility (automated) | REQ-A11Y-01 | Medium | System (axe-core) |
| Compatibility | REQ-CMP-01 | Medium | System (UI, Playwright: Chromium, Firefox, WebKit) |
| Test tooling | REQ-TST-01 | Medium | Unit |
| Usability, page content | REQ-USA-01 to 04, REQ-UI-01 | Low | System (UI) |

Priority is the product-risk level (likelihood × impact, 1-9) of [risk-assessment.md](../risk-assessment.md): 6 and above High, 4-5 Medium, below 4 Low.

**Not tested** (each is also a `gap` in the requirements catalogue where it applies):

- payment on the provider's page (only the redirect is checked);
- performance and load: the [JMeter campaign](../performance/README.md) has its own plan and results, outside the counts of this plan;
- accessibility with a screen reader: the NVDA test cases of the [manual campaign](../accessibility/README.md) are written but not run; that campaign has its own plan and results, outside the counts of this plan;
- functions reserved to an administrator in the API (the demo app has no such role), so function-level authorization is not tested;
- browsers other than Chromium, Firefox and WebKit (desktop engines) and real mobile devices: only the Playwright suite crosses browsers, and the phone-sized window is an emulated viewport;
- penetration testing and infrastructure;
- delivery of the reset e-mail through a real mail server (checked only when `MAILBOX_BACKEND=imap` is set);
- the `Secure` cookie flag (needs HTTPS; skipped on the plain-HTTP demo app).

## 2. Approach

| Level | What | How | When |
|---|---|---|---|
| Unit | The test framework itself: configuration, HTTP client, redaction, drivers, plugins, document generator | `pytest tests/unit`, coverage ≥ 80 % | every commit |
| System | The application through the browser (Selenium) and through HTTP | `pytest --demo-app`, parallel, random order | every pull request, weekday mornings |
| System (API) | The JSON API of the demo app without a browser: contract, authorization, tokens, throttling, password reset | `pytest --demo-app -m api`, own CI job that runs before the browser suite | every pull request, weekday mornings |
| System (API, second framework) | The same API through Playwright's request context, with the consumer's expectations as strict Zod schemas | `npm run test:api` in `playwright/`, own CI job that runs before the browsers | every pull request, every night |
| Integration (API + browser) | The two channels of the demo app together: the API prepares and reads back, the browser acts | `pytest --demo-app -m integration` (Selenium) and `tests/system/hybrid/` in `playwright/` | every pull request |
| System (second framework) | The same application through the browser with Playwright + TypeScript, in three browser engines | `npm test` in `playwright/`, parallel | every pull request, every night |
| Component (second framework) | The supporting code of the Playwright suite: configuration, test data, traceability, QA indicators | `npm run test:component:coverage` (Vitest), coverage thresholds 90 % lines, 85 % branches | every pull request |
| Acceptance | Business rules in French (Gherkin) | `pytest -m bdd` | with the system run |
| Exploratory | Time-boxed sessions | charters in [exploratory-charters.md](../exploratory-charters.md) | before a release |
| Defect injection | Does the suite fail when the application is broken? | `python -m tools.defect_detection` | every pull request |

Test depth follows risk: High requirements get negative, boundary and security cases and the `smoke` set; Medium get functional and boundary cases; Low get light checks.

## 3. Pass / fail criteria

| Item | Passes when | Fails when |
|---|---|---|
| Test case | every expected result holds | an assertion fails |
| Test case (blocked) | | a precondition or the tear-down fails: the test could not be carried out |
| Known defect | a strict expected failure (`xfail`) with a written reason still fails as documented | it unexpectedly passes (the run fails, so the marker is removed) |
| Requirement | all its test cases pass, or only documented known defects remain | one of its test cases fails or is blocked |

## 4. Entry, exit, suspension and resumption criteria

**Entry:** the application answers on `BASE_URL`; the browser and driver start; dependencies are installed from the pinned files.

**Exit.** The test summary ([test-summary.md](test-summary.md)) evaluates these automatically after each run:

1. every requirement is exercised by at least one executed test;
2. no test of the system under test failed or is blocked;
3. no High-priority requirement is failed, blocked or not run;
4. every known defect is documented with a reason;
5. the unit tests of the framework all pass.

When the Playwright results are given (`python -m tools.test_management --playwright`), they join the same evaluation: a Playwright test counts for its requirement like a pytest test, and a failing one fails it.

A change is merged only when, in addition, lint, type checks, unit-test coverage (≥ 80 %), the security scans and the defect-detection job are green (see [test-strategy.md §8](../test-strategy.md)).

**Suspension:** the application or the browser is unavailable, or more than a handful of tests are blocked by the same set-up error. **Resumption:** the cause is fixed and the affected tests are run again; a flaky test is never hidden by re-running assertion failures (only driver-level errors are re-run, once).

## 5. Deliverables

| Document | Content | Produced |
|---|---|---|
| [test-plan.md](test-plan.md) | this plan | by hand |
| [requirements.toml](requirements.toml) | requirements, risk, acceptance criteria and the tests that verify them | by hand |
| [test-cases.xlsx](test-cases.xlsx) | every test case of both frameworks: requirement, framework, preconditions, data, steps, expected, actual, result | generated from a run |
| [requirements-traceability.xlsx](requirements-traceability.xlsx) | requirement ↔ test cases in both directions, coverage per framework (pytest, Playwright), gaps | generated from a run |
| [test-execution-report.md](test-execution-report.md) | results per requirement and priority, failures, known defects, stability | generated from a run |
| [test-summary.md](test-summary.md) | completion report: outcome, exit criteria, deviations, known defects, residual risks | generated from a run |
| [defect-report-examples.md](defect-report-examples.md) | defect reports with evidence | generated from a defect-injection run |
| Allure report | per-test steps, screenshots, browser console, network log | every run (CI artifact `e2e-reports`) |

Generated files carry a "do not edit" banner with the commit and date of the run they come from. CI regenerates them on every run and uploads them with the reports; the copies committed here are a snapshot, from a full pytest run and a local Playwright run in Chromium only (the three-browser results are in the CI run and its merged report).

## 6. Environment

| Environment | Description |
|---|---|
| Local | Demo app started by `pytest --demo-app`, Chrome, Python 3.12 or later; for Playwright, Node 22 and the three browsers (`npx playwright install`) |
| CI | GitHub Actions, Ubuntu runners, Chrome for Selenium, Chromium, Firefox and WebKit for Playwright, the same pinned dependencies |
| Other | any compatible URL through `BASE_URL`; a real mailbox through `MAILBOX_BACKEND=imap` |

Test data are generated per test (unique, throw-away values on the reserved `example.com` domain); no real personal data.

## 7. Roles

| Role | Responsibility | Who |
|---|---|---|
| Test manager | plan, risk assessment, reporting, exit decision | Salma Bchir |
| Test analyst | requirements, test design, exploratory sessions, defect reports | Salma Bchir |
| Test automation engineer | framework, tests, pipeline | Salma Bchir |

On a team these roles would be shared; the plan keeps them separate so the responsibilities stay visible.

## 8. Schedule

No calendar dates: the suite is run continuously.

| Trigger | Run |
|---|---|
| Pull request and push | lint, types, OpenAPI document in sync, unit tests, security scans, API suite, system suite, defect detection |
| Weekday morning (05:17 UTC) | the same, plus the suite three times in random order without re-runs to expose flaky tests |
| Pull request and push (Playwright) | TypeScript, lint, component tests, smoke, the whole suite in three browsers, merged report, one gate job |
| Every night (Playwright) | the same, plus 3 repetitions without retry, the defect detection rate and `npm audit` |

## 9. Project risks and contingencies

| Risk | Effect | Contingency |
|---|---|---|
| The demo app differs from the real application | passing here does not prove the real system | state it in the report; reuse the tests with `BASE_URL`; re-verify the assumed behaviours |
| Flaky browser tests | loss of trust in the results | explicit waits, isolated data, random order, scheduled flakiness job |
| A dependency has a known vulnerability | supply-chain risk | `pip-audit`, Dependabot, dependency review |
| Requirements drift from the tests | undetected gaps | strict traceability: a test with no requirement stops the run |
| One person holds every role | no independent review | pull requests with automated checks; exit criteria evaluated by code, not by opinion |

## 10. Defect management

Defects are logged as GitHub issues with `.github/ISSUE_TEMPLATE/bug_report.md` (steps, expected, actual, severity, priority, evidence). Examples of the layout: [defect-report-examples.md](defect-report-examples.md).

| Severity (impact) | Meaning |
|---|---|
| Critical | data loss, security breach or the main journey is impossible |
| Major | an important function is wrong and there is no reasonable workaround |
| Minor | a function is wrong but a workaround exists |
| Trivial | cosmetic |

Priority (High, Medium, Low) is how soon the defect should be fixed and is decided separately. Life cycle: New → Open → Fixed → Retest → Closed (or Rejected, Deferred). A defect that is confirmed but not yet fixed stays visible in the suite as a strict `xfail` carrying the reason.
