# Playwright + TypeScript tests

A second, independent framework for the same application as the Selenium suite: **Playwright Test 1.65, TypeScript (strict), Page Object Model, fixtures, Zod, Chromium + Firefox + WebKit** for the screens, and an **API project without a browser** for the JSON API. It verifies the same requirements (`docs/test-management/requirements.toml`) with a different tool, so the two suites can be compared and a defect has to slip past both to go unnoticed.

|                  |                                                                                                                                                                                                   |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tests            | 57 API tests (no browser) and 90 browser tests (7 `@smoke` in Chromium, 3 of them mixing the API and the screens); 39 of the 41 catalogue requirements; 59 component tests of the supporting code |
| Browsers         | Chromium, Firefox, WebKit for the 90 browser tests; the API project runs once                                                                                                                     |
| Defect detection | 17 of 17 mapped defects of the demo app caught: the 9 of the screens and 8 of the API (see [below](#does-the-suite-catch-defects))                                                                |
| Reports          | HTML (with traces), JUnit XML, JSON, QA indicators in the job summary                                                                                                                             |

## Run it

Requires Node 22 and Python 3.12 with Flask (the bundled demo app is started for you).

```bash
cd playwright
npm ci
npx playwright install --with-deps      # the three browsers
npm test                                # everything, all browsers
npm run test:api                        # the API project alone: no browser, about 20 seconds
npm run test:chromium                   # one browser
npm run test:smoke                      # the 7 critical-path tests of the screens
npx playwright test --grep "@security|@accessibility"
npx playwright test --ui                # watch mode with time travel
npm run report                          # open the HTML report
```

To test another deployment, set `BASE_URL` (it must expose the same screens and `/_dev/mailbox`, which the password-reset tests read). Every setting is optional and validated; copy `.env.example` to `.env` to change them.

| Command                           | What it checks                                                                                      |
| --------------------------------- | --------------------------------------------------------------------------------------------------- |
| `npm run typecheck`               | TypeScript, strict mode                                                                             |
| `npm run lint`                    | ESLint (typed rules, Playwright rules: no hard-coded waits, no forced clicks, web-first assertions) |
| `npm run format:check`            | Prettier                                                                                            |
| `npm run test:component:coverage` | Vitest on the supporting code, coverage thresholds (90 % lines and functions, 85 % branches)        |
| `npm run check`                   | The four above                                                                                      |
| `npm run qa-summary`              | QA indicators of the last run, as Markdown                                                          |
| `npm run defect-detection`        | Runs the suite against each injected defect                                                         |

## Layout

```
playwright/
├── config/environments.ts    environment variables: read once, validated with zod (dotenv for .env)
├── src/
│   ├── pages/                page objects: what the user sees and does; never assert
│   ├── components/           parts shared by pages (Navigation, Notifications)
│   ├── api/AppClient.ts      HTTP access to the website's forms: fast set-up and request-level checks
│   ├── api/ApiClient.ts      the JSON API: bearer token per client, typed calls, clean-up of what a test created
│   ├── api/schemas.ts        the consumer's view of the contract, as strict Zod schemas
│   ├── factories/            unique, valid test data (faker, fr locale)
│   ├── fixtures/             test.extend: app and api clients, onboard(stage), page objects, signIn(stage), traceability guard
│   └── utils/                traceability (trace), QA indicators
├── tests/
│   ├── api/                  ISTQB level: system tests of the JSON API, requests only (project `api`)
│   │   ├── authentication/   sign-in, token, sign-out, expiry
│   │   ├── registration/     accounts: validation, duplicates
│   │   ├── password-reset/   neutral answer, single-use link, sessions ended
│   │   ├── subscription/     offers, company, subscription, deletion
│   │   ├── security/         access control (BOLA, no token, cookie), hardening, malformed input, brute force
│   │   └── contract/         the OpenAPI document and the Zod schemas agree
│   ├── system/               ISTQB level: system tests, through the browser
│   │   ├── authentication/   login, registration, password reset, access control and sessions
│   │   ├── onboarding/       company, subscription, the whole journey
│   │   ├── non-functional/   security, accessibility, usability, compatibility
│   │   └── hybrid/           the API prepares and reads back, the browser acts (`@integration`)
│   └── component/            ISTQB level: component tests (Vitest) of the code above
├── scripts/                  qa-summary, defect-detection
├── playwright.config.ts      projects, reporters, retries, workers, traces
└── merge.config.ts           merges the blob reports of the browser jobs
```

ISTQB: the **level** is the folder (`api`, `system`, `component`), the **type** (functional, non-functional) and the feature are tags and file names. Which layer checks what, across the Python and TypeScript suites, is in [Three layers, three questions](#three-layers-three-questions) and in [docs/test-strategy.md](../docs/test-strategy.md).

## Three layers, three questions

The same API is tested from three places, and each one answers a different question, so no scenario is automated three times.

| Layer                       | Folder                                          | What it adds that the others do not                                                                                                                                                                              |
| --------------------------- | ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Python, requests            | `tests/api/`                                    | Depth: every response checked against the OpenAPI document, boundaries, fuzzing, expiry and lockout                                                                                                              |
| Python, requests + Selenium | `tests/integration/`                            | The Python framework's own view of the two channels: a real Chrome acts, the API prepares and reads back                                                                                                         |
| **TypeScript, Playwright**  | `playwright/tests/api/`, `tests/system/hybrid/` | A consumer's expectations written as strict Zod schemas (a leaked field fails any test that reads it); a project that runs before any browser in CI; journeys that cross the website and the API within one test |

The Playwright API tests are deliberately fewer than the Python ones (57 tests against 82 test functions and 176 cases): each requirement has the checks that matter to a client of the API, with data-driven cases grouped in one test so that a failure lists every case at once (`expect.soft` with the case as message). What is not repeated stays in Python: fuzzing, the boundaries of every field, the expiry of reset links, the release of the login lock, and the two defects that need a real browser on both channels (`web-reset-keeps-api-tokens`, `api-delete-keeps-web-session`).

How an API test is written:

```ts
test(
  'a wrong password and an unknown address are refused identically',
  trace('REQ-API-03'),
  async ({ onboard, api }) => {
    const { user } = await onboard(); // account created through the API
    const wrong = await api.signIn(user.email, `${user.password}x`);
    const unknown = await api.signIn(someoneElse().email, user.password);
    expect(wrong.status()).toBe(401);
    expect(await bodyOf(wrong, schemas.problem)).toEqual(await bodyOf(unknown, schemas.problem));
  },
);
```

- `onboard(stage)` registers an account, signs in and advances it to a stage on its own client (own cookie jar, own bearer token); `api` is an anonymous client. Everything a test registered is deleted when it ends (`DELETE /accounts/me`), so a run against a shared deployment leaves nothing behind.
- `bodyOf(response, schema)` fails with every offending field listed. The schemas are `z.strictObject`: an unexpected field (a password hash, a mass-assigned property) is a failure of the test that merely reads the response.
- `contract.spec.ts` compares the fields of these schemas with the published OpenAPI document, so a change of contract on either side must be acknowledged.
- The tests need `/_dev/mailbox` (reset links) and, for the expiry test, `/_dev/age`; that test skips itself where the helper does not exist.

## How the tests are written

- **Locators by what the user perceives**, in this order: `getByRole`, `getByLabel`, `getByText`, then `getByTestId`; never CSS or XPath unless nothing else exists. Auto-waiting assertions (`await expect(locator).toHaveText(…)`), never `waitForTimeout`.
- **Independent tests.** Every test creates its own data (unique e-mail address) and runs in its own browser context, so tests run in parallel and in any order. Preconditions are created over HTTP (`app.advanceTo(AccountStage.Subscribed)`, `signIn(stage)` hands the session cookie to the browser): the UI is only used for what the test is about.
- **Fixtures, not hooks.** Page objects, the HTTP client and the signed-in session are fixtures: created on demand, cleaned up automatically, typed. No shared state, no `beforeAll`.
- **Page objects never assert.** They expose locators and intent-named actions (`loginPage.logIn(email, password)`); the verdict is in the test.
- **Traceability by construction.**

  ```ts
  test('a user who finished the onboarding lands on the dashboard',
    trace('REQ-AUTH-01', { smoke: true }),
    async ({ app, loginPage, dashboardPage, page }) => { … });
  ```

  `trace` reads the same catalogue as the Python suites and gives the test its annotation and its tags: `@system @functional @authentication @high @regression @smoke @REQ-AUTH-01`. An unknown requirement stops the run; a test without a requirement fails (an automatic fixture). A Python unit test checks that every cited requirement exists, and that the spec files the catalogue lists in its `playwright` field are exactly the spec files that cite the requirement.

| Tag                               | Meaning                                     | Source                                  |
| --------------------------------- | ------------------------------------------- | --------------------------------------- |
| `@system`                         | ISTQB level                                 | `trace` option `level`                  |
| `@functional`, `@non-functional`  | ISTQB type                                  | catalogue `type`                        |
| `@authentication`, `@security`, … | Feature area                                | catalogue `area`                        |
| `@high`, `@medium`, `@low`        | Priority = highest risk of the requirements | catalogue `risk` (≥ 6 high, 4–5 medium) |
| `@smoke`, `@regression`           | Execution: critical path / every test       | `trace` option `smoke`                  |
| `@REQ-AUTH-01`                    | One requirement                             | the id                                  |

## One catalogue for both frameworks

`docs/test-management/requirements.toml` lists, for each requirement, the pytest tests (`tests`) and the Playwright spec files (`playwright`) that verify it. Playwright verifies 39 of the 41 requirements: 38 of them are also verified by pytest, and REQ-CMP-01 (compatibility) by Playwright only, because only Playwright runs the same tests in Chromium, Firefox and WebKit. The two others, REQ-ROB-01 (property-based fuzzing) and REQ-TST-01 (the Python framework itself), have no Playwright equivalent.

```bash
cd playwright && npx playwright test --project=api --project=chromium   # writes test-results/results.json
cd .. && python -m tools.test_management --playwright
```

The generated test cases, traceability matrix, execution report and test summary then show both frameworks side by side (a "Framework" column, coverage per framework, a "By framework" table). The copy committed in `docs/test-management/` is a snapshot from a local Chromium run; the three-browser results are in the CI run.

## Reports and evidence

| Output                 | For                                                  | Where                                                |
| ---------------------- | ---------------------------------------------------- | ---------------------------------------------------- |
| HTML report            | People: every test, steps, screenshot, trace         | `playwright-report/` (artifact `playwright-reports`) |
| JUnit XML              | Tools and CI dashboards                              | `test-results/junit.xml`                             |
| JSON                   | The QA indicators, and any script                    | `test-results/results.json`                          |
| Trace (`trace.zip`)    | Replaying a failure: DOM snapshots, network, console | `npx playwright show-trace`, or in the HTML report   |
| Screenshot, video (CI) | A failed test                                        | artifact `failure-evidence-<browser>`                |

Locally a trace is kept for every failed test. On CI it is recorded on the first retry, with a video for failures. A test that fails and then passes on retry is reported as **flaky**, never as a pass.

## Does the suite catch defects?

A passing suite only proves something if it turns red when the application is broken. The demo app can switch on nineteen deliberate defects (`DEMO_APP_DEFECTS`): nine in the screens, eight in the API, two between the website and the API. `npm run defect-detection` runs the specs expected to catch each mapped defect (`defect-map.json`) against the broken application, after a baseline run on the correct one.

| Injected defect                                        | Failing tests |
| ------------------------------------------------------ | ------------- |
| `password-min-7` (policy accepts 7 characters)         | 1             |
| `duplicate-email` (an address can be registered twice) | 1             |
| `session-survives-logout`                              | 3             |
| `reset-link-reusable`                                  | 1             |
| `no-csrf-check`                                        | 4             |
| `xss-reflected-name`                                   | 2             |
| `login-user-enumeration`                               | 1             |
| `no-cache-control`                                     | 1             |
| `open-dashboard` (no authentication)                   | 5             |
| `api-mass-assignment`                                  | 1             |
| `api-password-hash-exposed`                            | 7             |
| `api-no-login-throttle`                                | 2             |
| `api-reset-user-enumeration`                           | 1             |
| `api-accepts-any-content-type`                         | 1             |
| `api-cookie-authentication`                            | 1             |
| `api-bola`                                             | 3             |
| `api-tokens-never-expire`                              | 1             |

Result of a local run (API project and Chromium): **17 of 17 caught**, baseline green. `api-password-hash-exposed` fails seven tests at once because every test that reads an account validates it against a strict schema. The same job runs every night on GitHub Actions and writes the table to the job summary. A Python unit test fails if a defect of the screens is not mapped. The two cross-channel defects are caught by the Python integration tests only (see above).

## CI/CD

Workflows in [`.github/workflows/`](../.github/workflows/); the setup steps are shared in `.github/actions/setup-playwright/`.

| Trigger                        | Workflow                             | What runs                                                                                                                                                                                                                                                                                      |
| ------------------------------ | ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Pull request, push to `master` | `playwright.yml`                     | Code quality (tsc, ESLint, Prettier) → component tests with coverage → **API tests (no browser, they fail first)** → smoke (Chromium) → the whole suite in Chromium, Firefox and WebKit in parallel → merged report and QA indicators → one **Playwright gate** job that summarises the result |
| Every night                    | `playwright-nightly.yml`             | The same pipeline, plus 3 repetitions without retry to expose unstable tests, the defect detection rate, `npm audit`                                                                                                                                                                           |
| Manual                         | `playwright.yml`                     | Choose the browser, a tag filter (`@smoke`, `@security`…) and optionally an already deployed `BASE_URL`                                                                                                                                                                                        |
| After a deployment             | `playwright.yml` via `workflow_call` | A deployment workflow calls it with the URL it deployed: post-deployment validation                                                                                                                                                                                                            |

Choices worth knowing:

- **Stability first.** Two workers on the shared runners, one retry (reported as flaky), `forbidOnly`, timeouts on every job, concurrency groups that cancel superseded runs.
- **Pull requests run all three browsers** because the suite takes under a minute of test time per browser (18 to 46 seconds on the runners). When it grows, keep Chromium and smoke on pull requests and leave Firefox and WebKit to the nightly run; sharding (`--shard=1/4`) and `merge-reports` are already how the reports are assembled.
- **Least privilege.** `contents: read` only, no secrets, checkout without persisted credentials.
- **Not done yet** (roadmap): pinning actions to commit SHAs, zizmor and Gitleaks scans, and a real staging deployment to run `workflow_call` against. They are listed here instead of claimed.

Branch protection (pull request required, the **Playwright gate** and the Python checks required, no direct push) is a repository setting (Settings → Rules → Rulesets), not code: it can only be switched on once the checks have run at least once.

## Known limits

- Firefox and WebKit could not be run on the machine where this was written (browser downloads are blocked there): they only run in GitHub Actions.
- The payment provider (checkout.stripe.com) is stubbed with `page.route`; only the redirect is checked.
- Automated accessibility (axe-core, WCAG 2.x A/AA, serious and critical) finds part of the problems; the manual campaign is separate ([docs/accessibility/](../docs/accessibility/README.md); `npm run accessibility-evidence` re-records its evidence: a script that presses keys, measures and takes screenshots, but gives no verdict).
