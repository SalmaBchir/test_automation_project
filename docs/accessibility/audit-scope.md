# Audit scope

## Pages

Five representative pages of the CRM, covering the public forms, the onboarding and the signed-in area. The registration has two steps, so six views are examined.

| # | Page | View | Address | Account needed |
|---|---|---|---|---|
| 1 | Login | `login` | `/login` | none |
| 2 | Registration, step 1 (account) | `registration` | `/register` | none |
| 2 | Registration, step 2 (company) | `registration-company` | `/register/company` | account created, no company yet |
| 3 | Forgotten password | `forgot-password` | `/forgot-password` | none |
| 4 | Dashboard | `dashboard` | `/dashboard` | company created and an offer chosen |
| 5 | Subscription | `subscription` | `/change-forfait` | company created, no offer yet |

Dynamic states that are part of the scope: error messages after an invalid submission (login, registration, company step, forgotten password), the confirmation message of the forgotten password, and the account menu (open and closed) on the signed-in pages.

## Out of scope

| Not examined | Why |
|---|---|
| Profile, history and reset-password pages | Same templates and components as the audited pages; a sample, not the whole site |
| The JSON API (`/api/v1`) | No user interface |
| Mobile browsers, touch gestures, screen magnifiers, voice control | No device or tool available for this campaign |
| Firefox and Safari rendering | The scripted observations ran in Chrome only; NVDA + Firefox is left to a person (ACCESS-027 to 031) |
| Documents, images, audio and video | The demo app has none |

## Referential

| Referential | Use |
|---|---|
| **WCAG 2.2 level A and AA** | The criteria the test cases are written against (success criterion numbers in [test-cases.md](test-cases.md)) |
| **RGAA 4.1.2** | French methodological reference. It is built on WCAG 2.1, so WCAG 2.2-only criteria (focus not obscured, target size, accessible authentication, redundant entry) have no RGAA counterpart |

The RGAA criterion numbers in this campaign are indicative: they were not checked against the official audit grid of the DINUM audit kit. A real RGAA audit uses that grid, a representative page sample and the reference test environments (Firefox and Chrome with NVDA). Nothing here is a declaration of conformance.

## Environment

| Item | Value |
|---|---|
| Application | Bundled demo app (`python -m demo_app`), Flask development server, default settings, no injected defect |
| Browser | Chrome 158 (Chrome for Testing), Linux, window 1280×720; 640×360 and 320×256 to emulate 200 % and 400 % zoom |
| Input | Real key events (Tab, Shift+Tab, Enter, Space, Escape), no mouse for the keyboard cases |
| Assistive technology | None used. NVDA + Firefox: not tested |
| Exact versions | `evidence/environment.json`, rewritten by every run |
