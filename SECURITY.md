# Security policy

## Supported versions

Only the latest release and `master` receive fixes.

## Reporting a vulnerability

Please do not open a public issue for a vulnerability.

Use GitHub's private reporting instead: open the **Security** tab of the repository, click **Report a vulnerability** and describe:

- what the problem is and where it is (file, workflow or dependency);
- the steps to reproduce it;
- the impact you see.

Every report is read, and I answer as soon as I can.

## What is in scope

| In scope | Not in scope |
|---|---|
| The test framework, the tools (`tools/`), the GitHub Actions workflows and the dependencies of this repository | The demo app (`demo_app/`): it is a test target and is not meant to run in production |
| Secrets or personal data committed by mistake | The 19 defects that can be switched on in the demo app: they are there on purpose, to check that the tests fail when the application is broken |
