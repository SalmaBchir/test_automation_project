# Exploratory testing charters

Session-based test management: each charter is a 45–60 minute time-boxed session with a mission, not a script. Notes are taken during the session and each finding is reported with `.github/ISSUE_TEMPLATE/bug_report.md`.

| # | Charter (explore … with … to discover …) | Heuristics | Automated afterwards? |
|---|---|---|---|
| 1 | The registration form with unusual names (accents, apostrophes, very long, emoji) to discover rejected valid input or broken display | Boundaries, data types | `tests/non_functional/robustness/` |
| 2 | The sign-up journey interrupted midway (closing the tab, back button, reopening the link) to discover inconsistent account states | Interruptions, state | `tests/functional/session/`, access-control matrix |
| 3 | Two browser tabs and two sessions of the same account to discover stale or shared state | Concurrency | `test_logging_out_in_one_tab_…` |
| 4 | The password reset e-mail and link (reuse, expiry, copy to another browser) to discover token weaknesses | Abuse cases, time | `test_reset_link_can_only_be_used_once` |
| 5 | Every page with the keyboard only and at 320 px width to discover unreachable controls | Accessibility, devices | `tests/non_functional/usability/` |
| 6 | Error messages (wording, language, consistency between fields) to discover confusing or leaking messages | Consistency, oracle: user expectations | Message constants in `crm/messages/` |

Each session produces: charter, tester, duration, what was covered, bugs found, questions raised, and the test ideas worth automating.
