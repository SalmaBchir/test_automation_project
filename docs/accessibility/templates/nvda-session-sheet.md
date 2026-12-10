# NVDA session sheet (ACCESS-027 to ACCESS-031)

| | |
|---|---|
| Tester | |
| Date | |
| Windows | |
| NVDA version | |
| Firefox version | |
| Speech settings (voice, rate) | |
| Application address | `http://127.0.0.1:5000` |

For each test case: open the page, read it once from the top (browse mode, down arrow), then use `H` (headings), `D` (landmarks), `B` (buttons), `F` (form fields), then Tab through the controls (forms mode). Write what NVDA says, in its own words, next to what the browser exposes (`evidence/ACCESS-0NN/expected-accessibility-tree*.yml`).

| ID | What to check | What NVDA said | Matches the tree? | Result | Defect |
|---|---|---|---|---|---|
| ACCESS-027 | Title, heading, each field with label and type, button, links; wrong password: is the error announced, where is the cursor | | | | |
| ACCESS-028 | Empty registration: each error announced; which field an error belongs to; with Tab, is the error read with the field | | | | |
| ACCESS-029 | Registered address: is the confirmation announced on reload | | | | |
| ACCESS-030 | Navigation announced; button with its expanded or collapsed state; links after opening; heading | | | | |
| ACCESS-031 | `H` lists the offers; `B` lists four buttons: can each be tied to its offer, by list, by Tab, by line | | | | |

Evidence a person adds (a recording, a screenshot of the speech viewer, a text log) goes in `evidence/ACCESS-0NN/human/`. Update [execution-results.md](../execution-results.md) and the totals in [final-report.md](../final-report.md); the unit test `tests/unit/test_accessibility_campaign.py` checks that they agree.

Statuses: PASS, FAIL (log a defect), BLOCKED, NOT APPLICABLE, NOT TESTED.
