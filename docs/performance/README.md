# Performance campaign: PERF-001

Load and stress tests of the demo CRM with **Apache JMeter**: one realistic visit replayed by 1 to 300 virtual users, with the figures computed from the raw samples and the machine's CPU recorded next to them.

> The application is the bundled demo app (`demo_app/`), run under Gunicorn on a shared GitHub runner next to the load generator. The figures describe **this demo on this machine**, not RapidoCRM and not a production system. What carries over is the method, the plan and the tooling.

## Read in this order

| Document | Content |
|---|---|
| [final-report.md](final-report.md) | What the campaign found, what it means, limits |
| [test-plan.md](test-plan.md) | Questions, workload, profiles, criteria decided in advance, how figures are computed |
| [results/summary.md](results/summary.md) | The tables of the last full run (generated) |
| [how-to-run.md](how-to-run.md) | Run it on GitHub, look at it in the JMeter window, run it on your machine |

## Where things are

| Path | Content |
|---|---|
| `performance/plans/crm-user-journey.jmx` | The JMeter plan: one visit, five journeys, an assertion on every request |
| `performance/data/test-users.csv` | The 100 test accounts read by the plan |
| `tools/performance/` | Creates the accounts, runs JMeter, computes the figures and writes the summary |
| `.github/workflows/performance.yml` | Runs the campaign on GitHub (smoke on every change, everything on demand) |
| `docs/performance/results/` | `runs.csv`, `measures.csv`, `campaign.json` and the summary generated from them |

## Why you can trust the figures

* Every number comes from the raw JMeter samples through code that has unit tests; the summary is regenerated from the committed CSV files by a test, so a figure edited by hand fails the build.
* A request that fails an assertion counts as an error. A test replays the plan's visit against the real application, so an assertion that could never fail is caught.
* The application starts again, empty, before every run; baseline and load profiles are run three times and the spread is shown.
* The machine, JMeter and Java versions, the commit and the link to the workflow run are written next to the results.
