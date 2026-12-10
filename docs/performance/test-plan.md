# Performance test plan: PERF-001

What is measured, how, against which criteria, and what the figures can and cannot tell. The criteria below were written **before** the first full run; the figures are in [results/summary.md](results/summary.md).

## 1. Questions the campaign answers

| # | Question | Profile |
|---|---|---|
| Q1 | How fast does each page answer one visitor alone, with nothing else going on? | baseline |
| Q2 | With 10, 25 and 50 visitors at the same time, do the answers stay fast and correct? | load |
| Q3 | From how many visitors does the application degrade, and which resource gives out first? | stress |

Not answered here: the capacity of a production system, endurance over hours (soak), a sudden peak (spike), several servers, a database, network latency, a real browser rendering the pages. Each would need its own plan.

## 2. System under test

The bundled demo application (`demo_app/`), delivered as is with no injected defect, started with `gunicorn demo_app:create_app() --workers 1 --threads 16 --worker-class gthread`.

* **One worker.** The application keeps accounts and sessions in the memory of its process, so a second worker would not know the accounts of the first. This is a limit of the demo, written in the figures: it uses at most the share of the machine that one process with 16 threads can use.
* **Started again before every run**, with an empty memory and the 100 test accounts created through the website (registration, company, free offer). No run inherits the sessions of another.
* It is **not** RapidoCRM (no longer reachable). Every figure describes this demo on this machine.

## 3. Workload model

One iteration is one *visit* by a new visitor (cookies are cleared at every iteration). A virtual user repeats the visit until the end of the run. Every request has an assertion on its status and on its content or redirection, so a wrong answer is counted as an error, never as a success.

| Journey (transaction) | Requests | Notes |
|---|---|---|
| J1 Consultation | `GET /register`, `GET /forgot-password` | public pages |
| J2 Authentication | `GET /login`, `POST /login` | reads the CSRF token of the form; the sign-in answers with a redirection to the dashboard |
| J3 Navigation | `GET /dashboard`, `GET /profil`, `GET /historiques` | signed-in area |
| J4 Subscription | `GET /change-forfait`, `POST /change-forfait` | chooses the free offer (repeating it changes nothing) |
| J5 Logout | `GET /logout` | ends the session |

* **Think time:** 500 ms before every request (a visitor reads before clicking). It is not counted in the journeys' durations.
* **Accounts:** `performance/data/test-users.csv`, 100 accounts read in turn by all virtual users and reused from the start when the file ends.
* **Not requested:** the one small script of the pages (`menu.js`); images do not exist. A real browser would fetch it.
* **Same visit for everybody:** there is no mix of different behaviours.

## 4. Load profiles

Ramp-up is the time JMeter takes to start all virtual users. The *left out at the start* seconds (ramp-up and warm-up) are not in the figures. Runs of the repetitions are interleaved (every profile once, then every profile again) so that a slow moment of the machine does not hit one profile only.

| Profile | Kind | Virtual users | Ramp-up (s) | Duration (s) | Left out at the start (s) | Runs |
|---|---|---:|---:|---:|---:|---:|
| smoke-baseline | smoke | 1 | 0 | 20 | 3 | 1 |
| smoke-load | smoke | 5 | 5 | 25 | 7 | 1 |
| baseline | baseline | 1 | 0 | 120 | 10 | 3 |
| load-10 | load | 10 | 10 | 90 | 15 | 3 |
| load-25 | load | 25 | 10 | 90 | 15 | 3 |
| load-50 | load | 50 | 10 | 90 | 15 | 3 |
| stress-100 | stress | 100 | 15 | 60 | 20 | 2 |
| stress-125 | stress | 125 | 15 | 60 | 20 | 2 |
| stress-150 | stress | 150 | 15 | 60 | 20 | 2 |
| stress-200 | stress | 200 | 15 | 60 | 20 | 2 |
| stress-300 | stress | 300 | 15 | 60 | 20 | 2 |

The smoke profiles are a quick check that the plan and the application still work together (they run on every change to the campaign); their figures are not results.

## 5. Criteria, decided in advance

The demo has no service-level agreement; the thresholds are those one would ask of an ordinary web application and are **illustrative**.

| Profiles | Criterion | Verdict |
|---|---|---|
| baseline, load | at most **1 %** of the HTTP requests fail, **and** the 95th percentile of all HTTP requests is at most **800 ms** | PASS or FAIL |
| stress | a step is DEGRADED when more than **1 %** of the requests fail or the 95th percentile exceeds **2 000 ms** | OK or DEGRADED; the *first degraded step* is the finding |

The baseline must also be free of errors for the campaign to be valid: with a failed request the plan or the set-up is broken, and the run stops with an error.

## 6. How the figures are computed

* Everything comes from the raw JMeter samples (`results.jtl`, kept 30 days as a workflow artifact) through `tools/performance/jtl.py`. No figure is typed by hand, and the summary is regenerated from the committed CSV files by a unit test.
* **HTTP request:** one sample that is not a journey. **Journey:** the sum of its requests, think time excluded.
* **Percentiles:** nearest rank (the P95 of 200 samples is the 190th value once sorted). JMeter's own HTML dashboard interpolates slightly differently; the two can differ by a few milliseconds.
* **Error rate:** share of samples JMeter marks as failed (wrong status, failed assertion, timeout).
* **Throughput:** samples divided by the time between the start of the first and the end of the last, per label, as JMeter defines it.
* **Over the repetitions:** average, P95 and P99 are the median of the values of the runs, and the range of the P95 is shown; requests and errors are summed.
* **Resources:** the CPU of the application, of JMeter and of the whole machine, and the memory of the application, read from `/proc` every second during the measured window. 100 % of one core means one core fully used.

## 7. Environment

| | |
|---|---|
| Machine | GitHub-hosted runner (`ubuntu-latest`); the exact image, core count and memory are written in each [summary](results/summary.md) |
| Load generator | Apache JMeter 5.6.3 in non-GUI mode, no listener; archive verified against the SHA-512 published by Apache and its PGP signature |
| Application | Gunicorn with one worker and 16 threads (see §2) |
| Network | loopback: JMeter and the application share the machine |

## 8. Limits to keep in mind

* **The load generator and the application share the machine.** JMeter takes CPU the application could use; the CPU of both is recorded to show how much. A dedicated generator would be better and is the first thing to change for a real system.
* **Shared runner.** Other jobs run on the same host, so two runs of the same profile are never identical: this is why the profiles are repeated and the range is shown.
* **Closed workload.** Virtual users wait for each answer before sending the next request, so when the application slows down the load it receives falls too. This hides part of the delay a real crowd would suffer; an open model (arrivals at a fixed rate) would show it.
* **Password hashing dominates.** A sign-in takes more than thirty times longer than any page (about 64 ms against 1 to 2 ms, see the [final report](final-report.md)), because the password is hashed; that is deliberate, it protects the accounts. Every visit signs in once, so this is the first limit of the application, and it says nothing about how a different application with a different hash would behave.
* **Tiny data.** One hundred accounts in memory; no database, no disk.
* **Demo, not production.** Figures from a toy application on a shared runner must not be used as a capacity forecast. What transfers to a real application is the method, the plan and the tooling.
