# Execution results

Campaign ACCESSIBILITY-001, executed on 2026-12-10 against the bundled demo app (no injected defect), Chrome 158 on Linux, window 1280×720 (see [evidence/environment.json](evidence/environment.json)). Mode: **S** scripted observation, **H** human with NVDA + Firefox (not run). Procedures: [test-cases.md](test-cases.md). Defects: [defects.md](defects.md).

## Summary

| Status | Test cases |
|---|---|
| PASS | 20 |
| FAIL | 5 |
| BLOCKED | 1 |
| NOT APPLICABLE | 0 |
| NOT TESTED | 5 |
| **Total** | **31** |

## Results

| ID | Page | Check | Mode | Result | Defect | Evidence |
|---|---|---|---|---|---|---|
| ACCESS-001 | Login | Sign in without a mouse | S | PASS | none | [evidence](evidence/ACCESS-001/) |
| ACCESS-002 | All | Tab and Shift+Tab order | S | PASS | none | [evidence](evidence/ACCESS-002/) |
| ACCESS-003 | All | No keyboard trap | S | PASS | none | [evidence](evidence/ACCESS-003/) |
| ACCESS-004 | All | Visible focus | S | PASS | OBS-006 | [evidence](evidence/ACCESS-004/) |
| ACCESS-005 | Dashboard, Subscription | Account menu with the keyboard | S | PASS | OBS-002 | [evidence](evidence/ACCESS-005/) |
| ACCESS-006 | All | Skip link and main landmark | S | FAIL | A11Y-005 | [evidence](evidence/ACCESS-006/) |
| ACCESS-007 | Forms | Every field has an accessible name | S | PASS | OBS-005 | [evidence](evidence/ACCESS-007/) |
| ACCESS-008 | Login, Registration, Forgot password | Purpose of the fields (autocomplete) | S | FAIL | A11Y-004 | [evidence](evidence/ACCESS-008/) |
| ACCESS-009 | Forms | Required fields are indicated | S | FAIL | A11Y-001 | [evidence](evidence/ACCESS-009/) |
| ACCESS-010 | Registration, Company | Errors after an empty submission | S | PASS | OBS-001, OBS-007 | [evidence](evidence/ACCESS-010/) |
| ACCESS-011 | Registration | Correcting the errors | S | PASS | none | [evidence](evidence/ACCESS-011/) |
| ACCESS-012 | Login | Invalid credentials message | S | PASS | OBS-001 | [evidence](evidence/ACCESS-012/) |
| ACCESS-013 | Forgot password | Messages | S | PASS | OBS-004 | [evidence](evidence/ACCESS-013/) |
| ACCESS-014 | Company, Subscription | Button labels are relevant | S | FAIL | A11Y-002, A11Y-003 | [evidence](evidence/ACCESS-014/) |
| ACCESS-015 | Login | Authentication without a cognitive test | S | PASS | none | [evidence](evidence/ACCESS-015/) |
| ACCESS-016 | Registration, Company | No redundant entry between the steps | S | BLOCKED | none | [evidence](evidence/ACCESS-016/) |
| ACCESS-017 | All | Text contrast | S | PASS | none | [evidence](evidence/ACCESS-017/) |
| ACCESS-018 | All | Contrast of field and button boundaries | S | PASS | OBS-006 | [evidence](evidence/ACCESS-018/) |
| ACCESS-019 | Login, Registration, Company | Colour is not the only means | S | PASS | none | [evidence](evidence/ACCESS-019/) |
| ACCESS-020 | All | 200 % zoom | S | PASS | none | [evidence](evidence/ACCESS-020/) |
| ACCESS-021 | All | Reflow at 320 px | S | PASS | none | [evidence](evidence/ACCESS-021/) |
| ACCESS-022 | All | Text spacing | S | PASS | none | [evidence](evidence/ACCESS-022/) |
| ACCESS-023 | All | Target size | S | PASS | none | [evidence](evidence/ACCESS-023/) |
| ACCESS-024 | All | Page titles | S | PASS | OBS-003 | [evidence](evidence/ACCESS-024/) |
| ACCESS-025 | All | Page language | S | PASS | none | [evidence](evidence/ACCESS-025/) |
| ACCESS-026 | Subscription | Heading structure | S | FAIL | A11Y-006 | [evidence](evidence/ACCESS-026/) |
| ACCESS-027 | Login | NVDA: page and error | H | NOT TESTED | none | [reference tree](evidence/ACCESS-027/) |
| ACCESS-028 | Registration | NVDA: errors | H | NOT TESTED | none | [reference tree](evidence/ACCESS-028/) |
| ACCESS-029 | Forgot password | NVDA: confirmation | H | NOT TESTED | none | [reference tree](evidence/ACCESS-029/) |
| ACCESS-030 | Dashboard | NVDA: menu | H | NOT TESTED | none | [reference tree](evidence/ACCESS-030/) |
| ACCESS-031 | Subscription | NVDA: offers | H | NOT TESTED | none | [reference tree](evidence/ACCESS-031/) |

## What was observed

Figures come from `observations.json` in each evidence folder.

| ID | Observation |
|---|---|
| 001 | Three Tab presses reached the e-mail field, the password field and the button; Enter opened `/dashboard`. No mouse. |
| 002 | On the 6 views the order is the reading order and Shift+Tab is the exact reverse. 25 stops in all (login 5, registration 7, company 5, forgot password 2, dashboard 1, subscription 5), none on a non-interactive element. |
| 003 | On every view the forward walk ended with the focus leaving the page; the limit of 30 presses was never reached. With the menu open, Tab after the last link leaves the page. |
| 004 | All 25 stops show an outline (`1px auto rgb(16, 16, 16)`), a contrast of 19.03:1 against the white page. No element is fixed or sticky, so nothing covers the focus. The application defines no focus style: this is Chrome's default (OBS-006). |
| 005 | Enter and Space toggle the menu and `aria-expanded` follows. The focus stays on the button; Tab then reaches Profil, Historiques, Déconnexion; with the menu closed no link is focusable. Escape leaves the menu open (OBS-002). |
| 006 | No skip link on any view, no `main` landmark (0 on 6 views). On the dashboard and subscription the first Tab stop is the account button; the `nav` has no name. |
| 007 | The 11 fields are named by their visible label (`E-mail`, `Mot de passe`, `Nom`, …) in the accessibility tree. The forms themselves have no name (not required). |
| 008 | None of the 8 fields that collect the user's data has an `autocomplete` attribute (login 2, registration 5, forgot password 1). |
| 009 | None of the 11 fields is marked required (`required`, `aria-required`, symbol or text), yet an empty submission gives "Le champ … est obligatoire". All 4 forms use `novalidate`. |
| 010 | Registration, empty: 4 errors, each "Le champ <name> est obligatoire.", directly under its field, `role="alert"`, 9.28:1. No `aria-invalid` or `aria-describedby`; after the submission nothing has the focus. Company step, empty: 3 alerts stacked above the form ("Le champ nom…", "Le champ E-mail…", "Le champ siret…"). |
| 011 | After correcting name, first name and e-mail, only the password error remains; the text values are kept, the passwords are cleared. |
| 012 | "Votre compte n'a pas été trouvé. Veuillez réessayer svp": text, `role="alert"`, 7.9:1. Focus not placed. |
| 013 | Label present. Empty: "Le champ E-mail est obligatoire."; unknown address: "Le champ E-mail sélectionné est invalide."; registered address: confirmation, 7.13:1. All `role="alert"`. |
| 014 | Company step: the submit button is named "Connexion". Subscription: 4 buttons, all named "Choisir"; the offer name (Essai, Standard, Medium, Premium) is an `h4` in the same `form`, which has no name. |
| 015 | Ctrl+V into the password field: accepted; field type `password`; no CAPTCHA, iframe or canvas. |
| 016 | Step 2 asks for an "E-mail" and leaves it empty. The application requires company e-mails to be unique, so it may be a different datum from the account e-mail: a product decision is needed. |
| 017 | 9 states measured (6 views, login error, registration errors, forgot-password confirmation): no text under 4.5:1. Lowest: 7.13:1 (confirmation), 7.9:1 (login error), 9.28:1 (field errors), 9.4:1 (links). |
| 018 | The edge pixel of every field and button is `rgb(118, 118, 118)`: 4.54:1 against white, on the 21 controls. Chrome draws it (OBS-006). |
| 019 | Links inside a sentence ("créer un compte", "s'identifier") are underlined. Errors and confirmations are text. |
| 020 | At 640 px wide: no horizontal scroll (scroll width = client width = 640), no overlap, no clipped text, nothing outside the window, also with the dashboard menu open. |
| 021 | At 320 px wide: same result on the 6 views. |
| 022 | With the text-spacing rules applied: no horizontal scroll, no overlap, no clipped text on the 6 views. |
| 023 | Smallest controls: account button 89×21 px, offer buttons 57×21 px, links 17 px high. In all 8 states (6 views, menu open on 2) each one meets an exception: no other target within a 24 px circle, or inline link in a sentence. |
| 024 | Titles: Connexion, S'inscrire, S'inscrire (step 2), Mot de passe oublié, Tableau de bord, Choisir une offre. Step 2 repeats the title of step 1 (OBS-003). |
| 025 | `lang="fr"` on the 6 views. |
| 026 | One `h1` per view. The subscription page has an `h1` then four `h4` (Essai, Standard, Medium, Premium): levels 2 and 3 are skipped. |

## Notes on the verdicts

- **ACCESS-006 is FAIL against RGAA 12.7 and 9.2.** WCAG 2.4.1 can be met by headings alone, and every page has an `h1`, so against WCAG alone it is arguable; it is logged as a Minor defect for that reason.
- **ACCESS-010 is PASS** because each error is identified in text and names its field (WCAG 3.3.1), but the lack of a programmatic link and of focus handling is recorded as an observation: only NVDA (ACCESS-028) can tell how much it matters.
- **ACCESS-014 FAIL for the subscription buttons is to be confirmed** with NVDA (ACCESS-031): the accessibility tree shows four identical names, but what a user hears depends on the reading mode.
- **ACCESS-016 is BLOCKED, not PASS or FAIL**: the criterion applies only if the company e-mail is the same information as the account e-mail.
