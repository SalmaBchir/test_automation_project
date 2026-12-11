# Test campaign ACCESSIBILITY-001

| | |
|---|---|
| Application | Demo CRM (`demo_app/`) |
| Referential | WCAG 2.2 AA, with RGAA 4.1.2 as methodological reference |
| Pages | 5 (6 views: the registration has two steps), see [audit-scope.md](audit-scope.md) |
| Test cases | 31, in 5 families |
| Owner | Salma BCHIR |
| Date | 2026-12-10 |

## Objective

Find out whether the main journeys of the demo CRM can be used without a mouse, with a screen enlarged to 200 %, and with a screen reader, and document what does not work: where, for whom, how serious, how to fix it. Automated tools are a complement, not a substitute: the campaign is built on what they cannot decide.

## Test families

| Family | What is checked | Test cases |
|---|---|---|
| Keyboard and focus | Tab, Shift+Tab, Enter, Space, Escape; order; visible focus; traps; the account menu; bypassing repeated blocks | ACCESS-001 to 006 |
| Forms | Names, purpose of fields, required fields, error messages, button labels, authentication, redundant entry | ACCESS-007 to 016 |
| Presentation | Text contrast, component contrast, colour alone, 200 % zoom, reflow, text spacing, target size | ACCESS-017 to 023 |
| Structure | Page titles, language, headings | ACCESS-024 to 026 |
| Screen reader | Names, roles, states, messages and reading order announced by NVDA + Firefox | ACCESS-027 to 031 |

## Execution modes

| Mode | How | Limits |
|---|---|---|
| Scripted observation | A script drives Chrome with real key events, measures what the browser computes (outline, colours, sizes, accessible names), takes screenshots and saves the accessibility tree. The tester reads the recording and writes the verdict | Sees what the browser exposes, not what a person perceives. Zoom is emulated by the window size (a 200 % zoom of a 1280 px window is a 640 px window) |
| Human, with assistive technology | A person follows the procedure with NVDA and Firefox and fills a session sheet | Needs Windows, NVDA, Firefox and someone to listen |

## Statuses

| Status | Meaning |
|---|---|
| `PASS` | The expected result was observed on every page concerned |
| `FAIL` | The expected result was not observed on at least one page: a defect is logged |
| `BLOCKED` | The test cannot be decided yet (a decision or a precondition is missing) |
| `NOT APPLICABLE` | The checked feature does not exist on the page |
| `NOT TESTED` | Not executed in this campaign |

A `PASS` can come with remarks: improvements that are not a failure of a criterion. They are listed as observations in [defects.md](defects.md), never counted as defects.

## Severity and priority

| Severity | Meaning |
|---|---|
| Critical | A user group cannot complete a main task (sign in, register, subscribe) |
| Major | The task can be completed, but only with difficulty, a guess or a workaround that not everyone will find; or a level A criterion fails visibly |
| Minor | Friction, or a criterion met only by a technique that depends on the user's tools; simple workaround |

| Priority | Meaning |
|---|---|
| High | Fix before the next release: misleading or blocking, and cheap to fix |
| Medium | Plan in the next iterations |
| Low | Backlog |

## Evidence

One folder per test case in [evidence/](evidence/): screenshots (`*.png`), the measurements the script took (`observations.json`), and where useful the accessibility tree (`*.yml`) that a screen reader is given. A result without evidence is not accepted. The axe-core comparison is saved apart in `evidence/axe-comparison.json`.

## Entry and exit criteria

| Entry | The pages load; test accounts can be created through the application; the evidence script runs |
|---|---|
| Exit | Every test case has a status; every `FAIL` has a defect with steps, expected and obtained result, evidence, severity, priority and a recommendation; the report states what was not covered |

## Risks and limits of the method

| Risk | Handling |
|---|---|
| Scripted observation cannot judge what is understandable or comfortable | Those cases are the NVDA ones, left `NOT TESTED` |
| Browser defaults hide application gaps (the focus ring, the border of fields are drawn by Chrome, not by the application) | Reported as such in the results; other browsers are not tested |
| A selection of controls can look like an audit | The report states that no conformance is claimed |
