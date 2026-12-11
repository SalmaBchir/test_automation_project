# Final report: ACCESSIBILITY-001

| | |
|---|---|
| Campaign | ACCESSIBILITY-001 |
| Application | Demo CRM (`demo_app/`), delivered as is, no injected defect |
| Referential | WCAG 2.2 AA, with RGAA 4.1.2 as methodological reference |
| Pages tested | 5 (6 views: the registration has two steps) |
| Environment | Chrome 158 on Linux, 1280×720 (640×360 and 320×256 for the zoom cases). **Firefox + NVDA: not used** |
| Execution | 26 test cases by scripted observation (real key presses, measurements, screenshots); 5 test cases with NVDA left to a person |
| Date | 2026-12-10 |
| Owner | Salma BCHIR |

## Results

| Test cases | Number |
|---|---|
| Total | 31 |
| Executed | 25 |
| Passed | 20 |
| Failed | 5 |
| Blocked | 1 |
| Not tested | 5 |

| Defects | Number |
|---|---|
| Critical | 0 |
| Major | 3 |
| Minor | 3 |
| Observations (not defects) | 7 |

Per family:

| Family | Executed | Passed | Failed | Not tested or blocked |
|---|---|---|---|---|
| Keyboard and focus | 6 | 5 | 1 | 0 |
| Forms | 9 | 6 | 3 | 1 blocked |
| Presentation | 7 | 7 | 0 | 0 |
| Structure | 3 | 2 | 1 | 0 |
| Screen reader | 0 | 0 | 0 | 5 not tested |

## What works

- The whole sign-in can be done with the keyboard; on every view the order is the reading order, Shift+Tab is its exact reverse and nothing traps the focus.
- The focus is visible everywhere (19.03:1) and nothing covers it.
- Text contrast is at least 7.13:1 in every state measured, including the error and confirmation messages; field and button edges are 4.54:1.
- 200 % zoom, 320 px reflow and text spacing cause no horizontal scroll, overlap or clipping.
- Errors are text, name their field and are marked `role="alert"`; corrected fields lose their error and keep their value.
- Every field has a visible label that is also its accessible name; every page has a title and `lang="fr"`.

## What does not

| Defect | Severity | Test case |
|---|---|---|
| A11Y-001 Mandatory fields are not indicated before submission | Major | ACCESS-009 |
| A11Y-002 The submit button of the company step is labelled "Connexion" | Major | ACCESS-014 |
| A11Y-003 The four subscription buttons are all named "Choisir" (to confirm with NVDA) | Major | ACCESS-014 |
| A11Y-004 No field declares its purpose (`autocomplete`) | Minor | ACCESS-008 |
| A11Y-005 No skip link and no `main` landmark | Minor | ACCESS-006 |
| A11Y-006 The subscription page jumps from `h1` to `h4` | Minor | ACCESS-026 |

Details, steps and recommendations: [defects.md](defects.md). The two defects that block nobody but mislead everybody (A11Y-001 and A11Y-002) are the cheapest to fix and should go first.

## Manual campaign versus automated check

| | Result |
|---|---|
| Existing automated test (`REQ-A11Y-01`, axe-core, serious and critical rules) | Green on the same pages |
| axe-core with every rule, best practices included (`evidence/axe-comparison.json`) | 3 findings, all Moderate: `landmark-one-main` and `region` on every view, `heading-order` on the subscription |
| This campaign | 6 defects |

axe-core's findings correspond to A11Y-005 and A11Y-006. It did not see A11Y-001 to A11Y-004: a button that says the wrong thing, buttons that say the same thing, a missing "required" indication and a missing `autocomplete` are not something a rule can decide on this markup. Four of six defects were found only by looking.

## Limits of the campaign

- **No conformance claim.** Thirty-one controls on six views are a selection, not the RGAA grid (106 criteria) nor all WCAG 2.2 A and AA criteria. No page is declared conformant or non-conformant.
- **No assistive technology was used.** The five NVDA test cases are NOT TESTED; they are where the observations on error messages (OBS-001) and on the subscription buttons (A11Y-003) would be confirmed or dropped.
- **Scripted observation sees what the browser exposes, not what a person perceives.** Visual judgement (is the layout understandable at 400 %?) is limited to what is measurable: scrolling, overlap, clipping.
- **Zoom is emulated** by the window size; text-only enlargement was not tested.
- **One browser, one platform.** The focus ring and the field borders are Chrome defaults (OBS-006); other browsers draw their own.
- **One account state per page** and one set of data; no test with a very long name, a right-to-left language or a different language setting.
- **The application is the demo app,** not the retired RapidoCRM: the findings describe the demo and say nothing about another product.
- **RGAA numbers are indicative,** not checked against the official audit grid.

## Conclusion

On the six views examined, the keyboard, the focus, the contrast and the layout under zoom are in good shape. The weaknesses are in the content of the forms: what the controls say (labels), what they declare (required, purpose) and how the pages are structured (landmarks, headings). Six defects, none blocking, three to fix first: A11Y-002 (one word), A11Y-001 (one line and one attribute per field), A11Y-003 (a label on four buttons). The result is a starting point: the screen reader checks (ACCESS-027 to 031) are the next step before any statement on how the application is experienced by people who use NVDA.
