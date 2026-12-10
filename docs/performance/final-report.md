# Final report: PERF-001

Campaign of 2026-12-10 on commit `fc3d297`, run by [GitHub Actions](https://github.com/SalmaBchir/test_automation_project/actions/runs/48588609698) with Apache JMeter 5.6.3. Every figure below is generated from the committed files in [results/](results/); [results/summary.md](results/summary.md) has the complete tables. The application is the bundled **demo app**, not RapidoCRM.

## Verdict

| Question (see [test-plan.md](test-plan.md)) | Answer |
|---|---|
| Does the demo meet the criteria at normal load (1 to 50 virtual users)? | **Yes.** The four baseline and load profiles PASS: 0 errors, 95th percentile 63 to 64 ms against a limit of 800 ms. |
| Where does it start to degrade? | **Between 150 and 200 virtual users**: the 95th percentile goes from 83 ms to 313 ms. No step breaks the stress criteria (see below). |
| What limits it? | **The CPU of the machine**, spent mostly on password hashing at sign-in. At 300 virtual users the machine is at 98 % CPU and the throughput stops growing. |
| Was anything wrong with the application? | No error, in 157 945 HTTP requests over 22 runs. |

## Results at a glance

| Profile | Virtual users | Errors | P95 (ms) | Throughput (requests/s) | Result |
|---|---:|---:|---:|---:|---|
| baseline | 1 | 0 | 63 | 2.0 | PASS |
| load-10 | 10 | 0 | 63 | 19.8 | PASS |
| load-25 | 25 | 0 | 63 | 49.3 | PASS |
| load-50 | 50 | 0 | 64 | 98.4 | PASS |
| stress-100 | 100 | 0 | 74 | 196.5 | OK |
| stress-125 | 125 | 0 | 76 | 245.0 | OK |
| stress-150 | 150 | 0 | 83 | 293.6 | OK |
| stress-200 | 200 | 0 | 313 | 361.0 | OK |
| stress-300 | 300 | 0 | 618 | 389.7 | OK |

**First degraded step: none, up to 300 virtual users.** The criteria were written before the first run and were not changed afterwards. The 95th percentile at 300 virtual users (618 ms) would even satisfy the 800 ms limit of the load profiles. What the campaign shows is a limit of capacity, not a failure.

## Findings

**1. Nothing happens up to 150 virtual users.** From 1 to 50 virtual users the 95th percentile does not move (63 to 64 ms) and the throughput grows in proportion to the users: it doubles when the users double. At 100 and 150 virtual users it is still 74 and 83 ms.

**2. The sign-in is the slowest request, by far.** `POST /login` takes 64 ms on average with one user; every page takes 1 to 2 ms. That is more than thirty times longer: until the machine saturates, every other request averages 1 to 2 ms. This is the cost of hashing the password, which is deliberate.

**3. The knee is between 150 and 200 virtual users.** From 150 to 200 users the average goes from 10 ms to 52 ms, the 95th percentile from 83 ms to 313 ms (273 to 353 ms depending on the run) and the machine CPU from 67 % to 90 %. From this point every request waits for a free CPU, pages as well as sign-ins: the 95th percentile of `GET /dashboard` goes from 4 ms to 131 ms.

**4. At 300 virtual users the application is saturated.** Adding 50 % more users from 200 to 300 adds only 8 % of throughput (361 to 390 requests/s). The machine is at 98 % CPU on average and at 100 % at its peak, the average latency is 262 ms, the 99th percentile 808 ms. The memory of the application rises from about 160 MB to over 500 MB between 150 and 200 virtual users; this was observed, not investigated.

**5. The cause is CPU, mostly spent on hashing.** The CPU the application uses for one visit (ten requests, one sign-in) is about 70 ms at low load, of which the sign-in accounts for roughly 64 ms. It grows to 96 ms at saturation because of the contention between threads.

| Profile | Visits per second | Application CPU per visit (ms) |
|---|---:|---:|
| baseline | 0.2 | 78 |
| load-10 | 2.0 | 70 |
| load-25 | 4.9 | 70 |
| load-50 | 9.9 | 71 |
| stress-100 | 19.7 | 80 |
| stress-125 | 24.6 | 82 |
| stress-150 | 29.4 | 84 |
| stress-200 | 36.0 | 94 |
| stress-300 | 38.6 | 96 |

The plateau is what this arithmetic predicts. At 300 virtual users the four cores must pay about 96 ms for the application and about 5 ms for JMeter per visit; 4 000 ms of CPU per second divided by 101 ms is about 40 visits per second, and 38.6 were measured.

## Limits of these results

* **Demo, not RapidoCRM.** The application is a small Flask app with its data in memory. The figures say nothing about the capacity of any real system; what carries over is the method, the plan and the tooling.
* **Generator and application on the same machine.** JMeter used about 17 % of one core of four at saturation, so the application did not get the whole machine. A dedicated load generator is the first thing to change for a real system.
* **Shared runner.** Other jobs run on the same host, so two runs of the same profile differ. Baseline and load profiles ran three times, stress steps twice (to keep the campaign at about 30 minutes); two runs show a range, not a reliable spread.
* **Closed workload.** Virtual users wait for each answer, so when the application slows down it receives less load. At 300 users the real delay a crowd would suffer is larger than shown; an open model (arrivals at a fixed rate) would measure it.
* **Not covered:** endurance (hours at a steady load), a sudden spike, a database, the `/api/v1` endpoints (they have their own [API tests](../api/README.md)) and the browser's rendering time.
* **Illustrative thresholds.** The demo has no service-level agreement; 1 % of errors, 800 ms and 2 000 ms are the limits one would ask of an ordinary web application.

## What a campaign on a real application would add

1. Thresholds taken from a service-level agreement or from the business, not from convention.
2. A load generator on its own machine, in the same network zone as the users, against an environment that looks like production.
3. An open workload model for the peak the business expects, an endurance test and a spike test.
4. The metrics of the server side (CPU, memory, database, queues) in the same report as the response times, as this campaign does for CPU and memory.
5. The same pipeline on a schedule, so that a regression of the 95th percentile is seen when it is introduced.

## Reproduce

[how-to-run.md](how-to-run.md) explains how to start the campaign on GitHub, open the plan in the JMeter window and run it on a workstation. The raw samples (`results.jtl`) and the HTML dashboards of JMeter are attached to the workflow run as the artifact `jmeter-results` for 30 days.
