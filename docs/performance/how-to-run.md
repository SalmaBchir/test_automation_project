# Running the performance campaign

Three ways, from the simplest. None of them needs anything installed to get the figures: GitHub does the work.

## 1. On GitHub (nothing to install)

1. Open the repository on GitHub, tab **Actions**, workflow **Performance (JMeter)** in the left list.
2. **Run workflow**, choose the branch, fill **Profiles**:
   * `smoke`: about 3 minutes, checks that the plan and the application still work together;
   * `baseline`, `load` or `stress`: one family of profiles;
   * `all`: the whole campaign, about 35 minutes;
   * or names separated by commas, for example `load-10,stress-100`.
3. Leave **Repetitions** empty to follow the test plan (3 for baseline and load, 2 for stress).
4. When the run is green, open it: the tables of the results are shown on the **Summary** page. The raw samples and JMeter's HTML dashboards are in **Artifacts** (`jmeter-results`, kept 30 days): unzip, then open `raw/<profile>/rep-1/html-report/index.html`.

A push that touches the campaign (`performance/`, `tools/performance/`, `demo_app/` or the workflow) runs the `smoke` profiles by itself. A push to a branch named `perf-run-<anything>` runs everything, which is how a full run is started before the work is merged.

To record a new run in the repository, copy `runs.csv`, `measures.csv` and `campaign.json` from the artifact into `docs/performance/results/`, then regenerate the summary and run the tests:

```bash
python -m tools.performance report --results docs/performance/results --output docs/performance/results/summary.md
pytest tests/unit/test_performance_results.py
```

## 2. Look at the plan in the JMeter window (Windows, macOS, Linux)

Useful to understand the plan and to see each request and response. Not for measuring: the window slows JMeter down.

1. Install a Java runtime, version 17 or later.
2. Download **Apache JMeter 5.6.3** (binaries, `.zip`) from the JMeter download page, check the SHA-512 given next to the link, unzip it.
3. In the repository, with the Python environment of the project active, start the application and create the accounts (two terminals):

   ```bash
   python -m demo_app --port 8000
   python -m tools.performance seed --base-url http://127.0.0.1:8000
   ```

4. Start `bin/jmeter` (`bin\jmeter.bat` on Windows), then **File > Open** `performance/plans/crm-user-journey.jmx`.
5. Right-click **Virtual users > Add > Listener > View Results Tree** (a listener is added here only to look; the committed plan has none).
6. Click the green **Start** arrow. The defaults are 1 virtual user for 60 seconds. Every request must be green; click `POST /login` to see the request, the answer and the assertions.
7. Stop with the red **Stop** button. Close JMeter **without saving** the plan.

The settings are properties of the plan (`-Jthreads=10`, `-Jduration=120` ...). In the window, click **Virtual users** and replace the value of a field, for example `${__P(threads,1)}` by `5` in *Number of Threads*.

## 3. The whole campaign on your own machine

Needs Linux or macOS (or WSL on Windows): the campaign starts the application under Gunicorn, which does not run on native Windows.

```bash
pip install -r requirements-dev.txt -r performance/requirements.txt
python -m tools.performance run --jmeter /path/to/apache-jmeter-5.6.3/bin/jmeter --profiles smoke
python -m tools.performance run --jmeter ... --profiles load-10 --repetitions 1 --html
python -m tools.performance report --results performance/results
```

The raw results go to `performance/results/` (ignored by Git). Figures from a laptop and figures from a GitHub runner are not comparable; each summary says on which machine it was measured.
