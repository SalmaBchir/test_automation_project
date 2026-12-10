# Defects and observations

6 defects (0 Critical, 3 Major, 3 Minor) and 7 observations. Severity and priority scales: [test-campaign.md](test-campaign.md). All defects are on the demo app as it is delivered (no injected defect), Chrome 158.

| ID | Title | Test case | Criterion | Severity | Priority | Evidence |
|---|---|---|---|---|---|---|
| A11Y-001 | Mandatory fields are not indicated before submission | ACCESS-009 | WCAG 3.3.2 (A); RGAA 11.10 | Major | Medium | [ACCESS-009](evidence/ACCESS-009/observations.json) |
| A11Y-002 | The submit button of the company step is labelled "Connexion" | ACCESS-014 | WCAG 2.4.6 (AA); RGAA 11.9 | Major | High | [screenshot](evidence/ACCESS-014/registration-company-buttons.png) |
| A11Y-003 | The four subscription buttons are all named "Choisir" | ACCESS-014 | WCAG 2.4.6 (AA); RGAA 11.9 | Major | Medium | [screenshot](evidence/ACCESS-014/subscription-buttons.png) |
| A11Y-004 | No field declares its purpose (`autocomplete`) | ACCESS-008 | WCAG 1.3.5 (AA); RGAA 11.13 | Minor | Medium | [ACCESS-008](evidence/ACCESS-008/observations.json) |
| A11Y-005 | No skip link and no `main` landmark | ACCESS-006 | RGAA 12.7, 9.2 (WCAG 2.4.1 arguable) | Minor | Low | [ACCESS-006](evidence/ACCESS-006/observations.json) |
| A11Y-006 | The subscription page jumps from `h1` to `h4` | ACCESS-026 | RGAA 9.1 (best practice for WCAG 1.3.1) | Minor | Low | [screenshot](evidence/ACCESS-026/subscription-headings.png) |

## A11Y-001: Mandatory fields are not indicated before submission

- **Pages:** login, registration (both steps), forgotten password.
- **Steps:** open `/register`; look at the five fields and the page; submit with Enter without typing.
- **Expected:** the mandatory fields are identified before the user submits (an explained symbol or text, and `required` or `aria-required="true"` so that assistive technology says it).
- **Obtained:** no field is marked (`required: false`, `aria-required` absent, no symbol or text) on the 11 fields; the forms use `novalidate`. The submission then answers "Le champ Nom est obligatoire." and three more.
- **Impact:** every user discovers the rule by failing; a screen reader user is never told. Costly on a 5-field form.
- **Recommendation:** add `required aria-required="true"` to the inputs, a line "Tous les champs sont obligatoires" above each form (or an asterisk with its legend). Keep `novalidate` and the server messages.
- **Evidence:** [observations.json](evidence/ACCESS-009/observations.json), [empty submission](evidence/ACCESS-010/1-empty-submission.png).

## A11Y-002: The submit button of the company step is labelled "Connexion"

- **Page:** registration, step 2 (`/register/company`).
- **Steps:** register an account; on "Votre entreprise", read the button under the SIRET field.
- **Expected:** a label that tells what the button does (for example "Créer mon entreprise" or "Suivant"), consistent with the heading.
- **Obtained:** the accessibility tree gives `button "Connexion"`: the label of the login page, copied. It reads as "sign in" on a form that creates a company.
- **Impact:** for all users, and for screen reader users it is the only thing said when they reach the button.
- **Recommendation:** change the text in `register_company.html`. The functional tests find the button by `data-testid="submit"`, so they are not affected.
- **Evidence:** [screenshot](evidence/ACCESS-014/registration-company-buttons.png), [buttons in the accessibility tree](evidence/ACCESS-014/observations.json).

## A11Y-003: The four subscription buttons are all named "Choisir"

- **Page:** subscription (`/change-forfait`).
- **Steps:** open the page; press Tab four times; read the name of each button.
- **Expected:** buttons that do different things are told apart, for example "Choisir l'offre Essai".
- **Obtained:** four `button "Choisir"`. The offer name is an `h4` inside the same `form`, which has no accessible name and is not linked to the button.
- **Impact:** a user who moves from button to button (Tab, or the buttons list of a screen reader) cannot tell which offer a button selects. To be confirmed with NVDA (ACCESS-031), because in browse mode the reading order gives the context.
- **Recommendation:** `aria-labelledby` on each button pointing to the heading and to the button itself (`<button id="choose-1" aria-labelledby="choose-1 offer-1">`), or a visually hidden "l'offre Essai" in the label. Keep the visible text "Choisir" (WCAG 2.5.3: the visible text must be part of the name).
- **Evidence:** [screenshot](evidence/ACCESS-014/subscription-buttons.png), [observations.json](evidence/ACCESS-014/observations.json).

## A11Y-004: No field declares its purpose

- **Pages:** login, registration, forgotten password.
- **Steps:** inspect the 8 fields that collect the user's own data.
- **Expected:** `autocomplete="family-name"`, `"given-name"`, `"email"`, `"current-password"` (login), `"new-password"` (registration and its confirmation).
- **Obtained:** no `autocomplete` attribute. The e-mail fields are `type="text"` rather than `type="email"`.
- **Impact:** autofill and password managers must guess; people with motor or cognitive impairments rely on them. A workaround exists (type the data), hence Minor.
- **Recommendation:** add the tokens, and `type="email"` with `inputmode="email"` on e-mail fields (with `novalidate` the browser does not block anything).
- **Evidence:** [observations.json](evidence/ACCESS-008/observations.json).

## A11Y-005: No skip link and no `main` landmark

- **Pages:** all six views; the repeated block is the account navigation on the dashboard and the subscription.
- **Steps:** open `/dashboard`, press Tab once.
- **Expected:** the first control is a "Aller au contenu" link, or at least the content is in `<main>` and the `nav` has a name.
- **Obtained:** the first stop is the "Mon compte" button; 0 `main` landmark, no skip link, the `nav` has no name. axe-core confirms: `landmark-one-main` and `region` on all views.
- **Impact:** keyboard users cross the navigation on every page; screen reader users cannot jump to the content with the landmarks key. Short navigation, hence Minor.
- **Recommendation:** wrap the content in `<main id="main">`, add `<a href="#main" class="skip">Aller au contenu</a>` before the navigation (visible on focus), `aria-label="Compte"` on the `nav`.
- **Evidence:** [observations.json](evidence/ACCESS-006/observations.json), [axe-comparison.json](evidence/axe-comparison.json).

## A11Y-006: The subscription page jumps from `h1` to `h4`

- **Page:** subscription.
- **Steps:** list the headings of the page.
- **Expected:** `h1` "Choisissez votre offre", then the offers as `h2`.
- **Obtained:** `h1`, then four `h4`. axe-core confirms: `heading-order`.
- **Impact:** users who navigate by heading level get a wrong outline. WCAG does not require consecutive levels; RGAA 9.1 expects a relevant hierarchy.
- **Recommendation:** use `h2` in `subscription.html`.
- **Evidence:** [observations.json](evidence/ACCESS-026/observations.json), [screenshot](evidence/ACCESS-026/subscription-headings.png).

## Observations (not defects)

Improvements noticed while testing. No criterion is failed, or the result depends on a tool that was not used. They are not counted as defects.

| ID | Observation | Test case | Suggestion |
|---|---|---|---|
| OBS-001 | Errors sit under their field but are not linked to it (`aria-describedby`, `aria-invalid` absent), and after a submission nothing has the focus. Each message names its field, which is why ACCESS-010 and 012 pass | 010, 012 | Link the message to the field, move the focus to the first error or to an error summary. Check with NVDA (ACCESS-028) |
| OBS-002 | Escape does not close the account menu | 005 | Close on Escape and return the focus to the button |
| OBS-003 | Both registration steps are titled "S'inscrire" | 024 | "S'inscrire, étape 2 : votre entreprise" |
| OBS-004 | A well-formed address that has no account gets "Le champ E-mail sélectionné est invalide.": it does not say what to do, and the login page says the account was not found | 013 | A message that says what to do next; one wording for both pages |
| OBS-005 | Step 2 reuses "Nom" and "E-mail" for the company's data, as step 1 does for the person's | 007 | "Nom de l'entreprise", "E-mail de l'entreprise" |
| OBS-006 | The application sets no focus style and no border on fields and buttons: they pass because Chrome's defaults pass (19.03:1 focus ring, 4.54:1 borders). Other browsers were not tested | 004, 018 | Define a `:focus-visible` outline and a field border in the stylesheet so that the result does not depend on the browser |
| OBS-007 | Company step errors are stacked above the form, away from the fields, and say "le champ nom" and "le champ siret" in lower case | 010 | Put each error under its field, as the first step does |
