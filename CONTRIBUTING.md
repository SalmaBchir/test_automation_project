# Contributing

A bug report, a missing test or a fix to the documentation is welcome. For anything bigger than a typo, open an issue first (the **Bug report** template is there for defects) so the change can be discussed before it is written.

The system under test is the demo app in `demo_app/`. Its 19 defects can be switched on one at a time; they exist to check that the tests fail when the application is broken, so they are not bugs to fix.

## Set up

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pre-commit install

cd playwright
npm ci
npx playwright install --with-deps
```

The commands to run each suite are in the [README](README.md#run-it) and in [playwright/README.md](playwright/README.md).

## Checks to pass before a pull request

These are the checks the CI runs. `master` is protected: a pull request is required and its checks must be green.

| Where | Command |
|---|---|
| Repository root | `ruff check .` and `ruff format --check .` |
| Repository root | `mypy` |
| Repository root | `pytest tests/unit` |
| Repository root | `pytest --demo-app -m smoke` |
| `playwright/` | `npm run check` (types, lint, format, component tests) |

If you change the API of the demo app, regenerate its contract with `python -m tools.export_openapi` and check it with `python -m tools.export_openapi --check`.

## Adding a test

- **Every test verifies a requirement.** Python tests are listed under the requirement they verify in [`docs/test-management/requirements.toml`](docs/test-management/requirements.toml); a test linked to no requirement stops the run. Playwright tests declare theirs with `trace('REQ-…', …)`.
- **Page objects do not assert.** They expose what the user sees and does; the checks belong to the tests.
- **No fixed sleeps.** Wait for a condition: a visible element, a URL, the response to a request.
- **A new test should fail for the right reason.** When it checks a behaviour that one of the 19 defects breaks, run `python -m tools.defect_detection` to see that it is caught.

## Commits and pull requests

- One change per pull request, on a branch created from `master`.
- A short commit message in the imperative that says what changed and why.
- Fill in the pull request template: what changed and why, and how it was verified.

## License

By contributing, you agree that your contribution is released under the [MIT License](LICENSE).
