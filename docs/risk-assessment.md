# Risk-based test prioritisation

ISTQB (CTFL 4.0) prioritises testing by **product risk**: the likelihood that something goes wrong multiplied by the impact if it does. Ratings below are a judgement made for this portfolio (1 = low, 3 = high); on a real project they come from the product owner, developers and users together, and are reviewed each release.

| Area | What can go wrong | Likelihood | Impact | Level | Covered by | Depth |
|---|---|:-:|:-:|:-:|---|---|
| Authentication and session | Access without a valid session, session kept after logout | 2 | 3 | 6 | `security`, `session`, `acceptance` access control | every run |
| Password reset | Reusable or guessable link, account takeover | 2 | 3 | 6 | `security/test_password_reset_security.py`, `reset_password` | every run |
| Registration | Duplicate or malformed accounts, weak passwords accepted | 3 | 2 | 6 | `register_user`, `combinatorial`, `robustness` | every run |
| Input handling | Injection, reflected markup, server error on odd input | 2 | 3 | 6 | `security/test_injection.py`, `robustness` | every run |
| Onboarding journey | A user cannot finish sign-up and subscription | 2 | 3 | 6 | `smoke`, `acceptance` journey | every commit |
| Company registration | Wrong or duplicate company data | 2 | 2 | 4 | `register_company` | every run |
| Accessibility | Part of the users cannot use the forms | 2 | 2 | 4 | `accessibility` | every run |
| Compatibility | A browser other than Chrome shows or handles the pages differently | 2 | 2 | 4 | `playwright/` (Chromium, Firefox, WebKit) | every run |
| JSON API | Another user's data readable (BOLA), brute force, secrets or stack traces in answers, contract drift | 2 | 3 | 6 | `tests/api` (requests, OpenAPI contract) | every run |
| Website and API together | A credential or a session revoked through one channel still works through the other; data stored differently by the two channels | 2 | 3 | 6 | `tests/integration` (API + Selenium), `playwright/tests/system/hybrid` | every run |
| Wording and layout | Wrong labels, broken small screens, console errors | 2 | 1 | 2 | `ui`, `usability` | every run |

How the level drives the work:

* level 6 areas have the most tests, include negative and security cases, and sit in the `smoke` set when they block the main journey;
* level 4 areas get functional coverage and boundary cases;
* level 2 areas get light checks, kept cheap so they do not slow the pipeline.

Test markers (`smoke`, `regression`, `negative`, `security`...) let each run choose its depth; see [test-strategy.md](test-strategy.md) §3.
