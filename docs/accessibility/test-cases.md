# Test cases

31 test cases, written as manual procedures. "Mode": **S** = scripted observation (the script presses the keys and records), **H** = human with NVDA + Firefox. Criteria: WCAG 2.2 success criterion, then RGAA 4.1.2 criterion (indicative, see [audit-scope.md](audit-scope.md)). Page names are the views of the [scope](audit-scope.md): login, registration, company (step 2), forgot-password, dashboard, subscription.

| ID | Family | Check | Pages | WCAG | RGAA | Mode |
|---|---|---|---|---|---|---|
| ACCESS-001 | Keyboard | Sign in without a mouse | login | 2.1.1 | 7.3 | S |
| ACCESS-002 | Keyboard | Tab and Shift+Tab order | all 6 | 2.4.3 | 12.8 | S |
| ACCESS-003 | Keyboard | No keyboard trap | all 6 | 2.1.2 | 12.9 | S |
| ACCESS-004 | Keyboard | Visible focus | all 6 | 2.4.7, 2.4.11, 1.4.11 | 10.7 | S |
| ACCESS-005 | Keyboard | Account menu with the keyboard | dashboard, subscription | 2.1.1, 4.1.2 | 7.1, 7.3 | S |
| ACCESS-006 | Keyboard | Skip link and main landmark | all 6 | 2.4.1 | 12.7, 9.2 | S |
| ACCESS-007 | Forms | Every field has an accessible name | login, registration, company, forgot-password | 1.3.1, 3.3.2, 4.1.2 | 11.1, 11.2 | S |
| ACCESS-008 | Forms | Purpose of the fields (autocomplete) | login, registration, forgot-password | 1.3.5 | 11.13 | S |
| ACCESS-009 | Forms | Required fields are indicated | login, registration, company, forgot-password | 3.3.2 | 11.10 | S |
| ACCESS-010 | Forms | Errors after an empty submission | registration, company | 3.3.1, 1.3.1, 4.1.3 | 11.10, 7.5 | S |
| ACCESS-011 | Forms | Correcting the errors | registration | 3.3.1 | 11.10 | S |
| ACCESS-012 | Forms | Invalid credentials message | login | 3.3.1, 1.4.1, 4.1.3 | 3.1, 7.5 | S |
| ACCESS-013 | Forms | Messages of the forgotten password | forgot-password | 3.3.1, 3.3.2, 4.1.3 | 11.10, 7.5 | S |
| ACCESS-014 | Forms | Button labels are relevant | company, subscription | 2.4.6 | 11.9 | S |
| ACCESS-015 | Forms | Authentication without a cognitive test | login | 3.3.8 | n/a | S |
| ACCESS-016 | Forms | No redundant entry between the steps | registration, company | 3.3.7 | n/a | S |
| ACCESS-017 | Presentation | Text contrast | all 6, with error and confirmation states | 1.4.3 | 3.2 | S |
| ACCESS-018 | Presentation | Contrast of field and button boundaries | all 6 | 1.4.11 | 3.3 | S |
| ACCESS-019 | Presentation | Colour is not the only means | login, registration, company | 1.4.1 | 3.1 | S |
| ACCESS-020 | Presentation | 200 % zoom | all 6, menu open | 1.4.4 | 10.4 | S |
| ACCESS-021 | Presentation | Reflow at 320 px (400 % zoom) | all 6 | 1.4.10 | 10.11 | S |
| ACCESS-022 | Presentation | Text spacing | all 6 | 1.4.12 | 10.12 | S |
| ACCESS-023 | Presentation | Target size | all 6, menu open | 2.5.8 | n/a | S |
| ACCESS-024 | Structure | Page titles | all 6 | 2.4.2 | 8.5, 8.6 | S |
| ACCESS-025 | Structure | Page language | all 6 | 3.1.1 | 8.3 | S |
| ACCESS-026 | Structure | Heading structure | all 6 | 1.3.1, 2.4.6 | 9.1 | S |
| ACCESS-027 | Screen reader | Login page and error | login | 1.3.1, 3.3.1, 4.1.2, 4.1.3 | 7.1, 7.5, 11.1 | H |
| ACCESS-028 | Screen reader | Registration errors | registration | 3.3.1, 4.1.3 | 11.10, 7.5 | H |
| ACCESS-029 | Screen reader | Forgotten password confirmation | forgot-password | 4.1.3 | 7.5 | H |
| ACCESS-030 | Screen reader | Dashboard and account menu | dashboard | 1.3.1, 4.1.2 | 7.1, 9.1 | H |
| ACCESS-031 | Screen reader | Subscription offers | subscription | 1.3.1, 2.4.6, 4.1.2 | 11.9, 9.1 | H |

## Keyboard and focus

**ACCESS-001: Sign in without a mouse.** Precondition: an account with a company and an offer.
1. Open `/login`, do not touch the mouse.
2. Press Tab: the focus is on the e-mail field. Type the address.
3. Press Tab: password field. Type the password.
4. Press Tab: the "Connexion" button has the focus. Press Enter.
Expected: the dashboard opens; every step was possible with the keyboard.

**ACCESS-002: Tab and Shift+Tab order.** For each page:
1. Load the page, press Tab until the focus leaves the page; write down the controls in order.
2. Reload, press Shift+Tab until the focus leaves; write down the order.
Expected: every control is reached; the order follows the reading order (top to bottom); Shift+Tab gives exactly the reverse; no stop on a non-interactive element.

**ACCESS-003: No keyboard trap.** On each page, and on the signed-in pages with the account menu open, press Tab repeatedly.
Expected: the focus always moves on and finally leaves the page content; the walk never stays in a loop of the page's own controls.

**ACCESS-004: Visible focus.** On each page, press Tab and look at each control that receives the focus.
Expected: a focus indicator is visible on every control, with a contrast of at least 3:1 against the background; nothing fixed or sticky covers the focused control.

**ACCESS-005: Account menu with the keyboard.** Signed in, on the dashboard:
1. Press Tab: the "Mon compte" button has the focus. Press Enter: the menu opens.
2. Press Tab three times: Profil, Historiques, Déconnexion, in order. Press Tab once more, then Shift+Tab back to the button.
3. Press Escape. Press Space, Space again, then Enter.
Expected: Enter and Space open and close the menu; the state is exposed (`aria-expanded`); the links are reached in order and are not reachable while the menu is closed. Escape closing the menu is good practice, not a criterion.

**ACCESS-006: Skip link and main landmark.** On each page, press Tab once and look for a skip link; inspect the landmarks.
Expected: a link to the main content is the first control (or the page has a `main` landmark that lets assistive technology jump to the content); the navigation is a labelled landmark.

## Forms

**ACCESS-007: Accessible names.** For each field, read its name in the accessibility tree.
Expected: every field has a name that matches its visible label and tells what to enter.

**ACCESS-008: Purpose of the fields.** For each field that collects the user's own data (name, first name, e-mail, password), look for an `autocomplete` token (`family-name`, `given-name`, `email`, `current-password`, `new-password`).
Expected: every such field has the right token.

**ACCESS-009: Required fields are indicated.** Before submitting, look at the labels and the page for an indication of which fields are mandatory (text, symbol explained, `required` or `aria-required`).
Expected: mandatory fields are identified before the user submits.

**ACCESS-010: Errors after an empty submission.**
1. Registration, step 1: reach the submit button with Tab, press Enter with every field empty.
2. Registration, step 2 (company): the same.
3. Look at each error: is it text, does it name the field, is it next to the field, is it tied to it in the accessibility tree, where is the focus afterwards, does the page announce it (`role="alert"`).
Expected: each error is identified in text and says which field is concerned; it can be found from the keyboard and is announced.

**ACCESS-011: Correcting the errors.** After ACCESS-010 step 1, fill the name, first name and e-mail, submit again.
Expected: the errors of the corrected fields disappear, the others stay, the values entered are kept (except passwords).

**ACCESS-012: Invalid credentials.** On `/login`, submit a known e-mail with a wrong password.
Expected: the error is shown as text (not by colour alone), has a contrast of at least 4.5:1, is announced, and tells the user what happened.

**ACCESS-013: Messages of the forgotten password.** On `/forgot-password`: read the page before submitting; submit empty; submit an unknown address; submit a registered address.
Expected: the field has a label; each message is text, announced and has enough contrast.

**ACCESS-014: Button labels.** Read the name of every button in the accessibility tree, for the company step and the subscription page.
Expected: a button's name tells what it does, and buttons that do different things have different names or a context that tells them apart.

**ACCESS-015: Authentication without a cognitive test.** On `/login`, paste a password into the password field (Ctrl+V); look for a puzzle, a CAPTCHA or a memory test.
Expected: paste works; no cognitive function test is required.

**ACCESS-016: No redundant entry.** After step 1 of the registration, look at step 2: is the information already given asked again?
Expected: information entered in step 1 is not asked again in step 2, or is filled in for the user.

## Presentation

**ACCESS-017: Text contrast.** For every visible text on each page and in the error and confirmation states, compute the contrast ratio (text colour against what is behind it).
Expected: at least 4.5:1 (3:1 for large text).

**ACCESS-018: Contrast of boundaries.** Measure what is really drawn at the edge of each field and button against the page behind it.
Expected: at least 3:1.

**ACCESS-019: Colour is not the only means.** Look at links inside text, and at error and success messages.
Expected: links inside a sentence are distinguishable without colour (underline); messages carry their meaning in text.

**ACCESS-020: 200 % zoom.** Zoom the browser to 200 % (a 640 px wide window), on each page and with the account menu open.
Expected: all content and controls remain visible and usable; no horizontal scrolling; no overlap or clipping.

**ACCESS-021: Reflow at 320 px.** Same at 400 % (a 320 px wide window).
Expected: no horizontal scrolling, no content lost, controls not overlapping.

**ACCESS-022: Text spacing.** Apply line height 1.5, letter spacing 0.12 em, word spacing 0.16 em, paragraph spacing 2 em.
Expected: no loss of content or function, no overlap, no clipping.

**ACCESS-023: Target size.** Measure each control (also with the account menu open).
Expected: at least 24×24 CSS px, or an exception holds: inline link in a sentence, or no other target within a 24 px circle centred on the control.

## Structure

**ACCESS-024: Page titles.** Read the title of each page.
Expected: each title tells the topic or purpose; two different pages do not share a title without reason.

**ACCESS-025: Page language.** Read the `lang` attribute of each page.
Expected: present and matching the language of the content (`fr`).

**ACCESS-026: Heading structure.** List the headings of each page.
Expected: one `h1`; levels follow each other without jumping.

## Screen reader (human, NVDA + Firefox)

Preparation: Windows, NVDA (current release), Firefox. Start the demo app (`python -m demo_app`), open `http://127.0.0.1:5000`. Use the "expected accessibility tree" saved in each test case's evidence folder as the reference of what the browser exposes, and note what NVDA actually says in [templates/nvda-session-sheet.md](templates/nvda-session-sheet.md). Do the browse-mode pass (arrow keys, `H` for headings, `D` for landmarks, `B` for buttons, `F` for form fields) and the forms-mode pass (Tab).

**ACCESS-027: Login.** Open `/login`. Check: title announced, the heading, each field announced with its label and type, the button, the two links. Submit a wrong password: is the error announced without moving? Where is the reading cursor afterwards?

**ACCESS-028: Registration errors.** Submit `/register` empty. Check: is each error announced; can the user tell which field an error belongs to; what happens when moving to each field with Tab (is the error read with the field?).

**ACCESS-029: Forgotten password.** Submit a registered address. Check: is the confirmation announced when the page reloads, or must the user look for it?

**ACCESS-030: Dashboard and account menu.** Signed in, open `/dashboard`. Check: the navigation is announced as such; the button is announced with its expanded or collapsed state; after opening, are the links found; the heading.

**ACCESS-031: Subscription.** Open `/change-forfait`. Check: the headings list (`H`), the buttons list (`B`): can the user tell which "Choisir" goes with which offer, by listing the buttons, by Tab, by reading line by line?
