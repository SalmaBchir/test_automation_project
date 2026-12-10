# Manual accessibility campaign: ACCESSIBILITY-001

An audit of five representative pages of the demo CRM against **WCAG 2.2 level AA**, with **RGAA 4.1.2** as the French methodological reference: test cases written as manual procedures, results with evidence, defects with severity, and a report that says what was *not* checked.

> This is a campaign on a **selection of controls**, not a conformance audit. No page is declared conformant to WCAG or RGAA. The application is the bundled demo app (`demo_app/`), not the retired RapidoCRM, so the findings describe this demo.

## Read in this order

| Document | Content |
|---|---|
| [final-report.md](final-report.md) | Result of the campaign, limits, conclusion |
| [audit-scope.md](audit-scope.md) | The five pages, the referential, what is out of scope |
| [test-campaign.md](test-campaign.md) | Approach, execution modes, statuses, severity scale, entry and exit criteria |
| [test-cases.md](test-cases.md) | The 31 test cases (ACCESS-001 to ACCESS-031): steps and expected results |
| [execution-results.md](execution-results.md) | The results grid: one line per test case, with evidence |
| [defects.md](defects.md) | The 6 defects and the observations that are not defects |
| [evidence/](evidence/) | Screenshots, measurements and accessibility trees, one folder per test case |
| [templates/](templates/) | Blank test case, defect and screen-reader session sheets |

## How the results were obtained

Each test case is a procedure a person can follow (keys to press, what to look at). Two execution modes exist, and every result says which one produced it:

| Mode | Meaning | Test cases |
|---|---|---|
| **Scripted observation** | The procedure was run in a real Chrome driven by a script that presses the keys, resizes the window, measures what the browser computes and saves screenshots. The script records; it never decides. The verdict is written in [execution-results.md](execution-results.md) from the recording. | 26 |
| **Human, with assistive technology** | NVDA with Firefox, judged by listening. Nothing here can replace it, so these stay **NOT TESTED** until a person runs them (sheet in [templates/](templates/)). | 5 |

Scripted observation is repeatable, and that is its value: anyone can regenerate the evidence and compare.

```bash
cd playwright && npm ci
npm run accessibility-evidence     # starts the demo app, writes docs/accessibility/evidence/
```

Evidence a person adds by hand goes in `evidence/<ACCESS-id>/human/`: the script never touches sub-folders.

## Automated checks are not this campaign

The repository already runs axe-core on every page (`REQ-A11Y-01`, serious and critical rules, green). On the same pages the campaign found 6 defects; axe-core, run with every rule including best practices, reported only 2 of them. [final-report.md](final-report.md) compares the two; the point of the campaign is the difference.
