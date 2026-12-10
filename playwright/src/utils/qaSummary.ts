/**
 * Quality indicators of a test run, computed from the JSON report of Playwright: what the
 * pipeline publishes after every run (pass rate, flaky tests, duration, browsers, requirements).
 */
export interface JsonReport {
  config?: { metadata?: { application?: string; baseURL?: string } };
  suites?: JsonSuite[];
  stats?: { duration?: number };
}

interface JsonSuite {
  file?: string;
  suites?: JsonSuite[];
  specs?: { tests?: JsonTest[] }[];
}

interface JsonTest {
  projectName: string;
  /** Playwright's verdict: expected (passed), unexpected (failed), flaky or skipped. */
  status: 'expected' | 'unexpected' | 'flaky' | 'skipped';
  annotations?: { type: string; description?: string }[];
  results?: { duration?: number }[];
}

export interface BrowserSummary {
  name: string;
  total: number;
  passed: number;
  flaky: number;
  failed: number;
}

export interface SpecSummary {
  file: string;
  /** Tests of the file, counted once per project (browser). */
  tests: number;
  /** Time spent in the tests of the file, added up over the browsers. */
  seconds: number;
}

export interface Summary {
  total: number;
  /** Passed at the first attempt. */
  passed: number;
  /** Passed only after a retry: a signal of instability, never counted as a clean pass. */
  flaky: number;
  failed: number;
  skipped: number;
  /** passed / executed, as a percentage. */
  passRate: number;
  flakyRate: number;
  durationSeconds: number;
  browsers: BrowserSummary[];
  /** Where the run took place, as recorded by the Playwright configuration. */
  environment: string;
  /** Duration per spec file, slowest first. */
  specs: SpecSummary[];
  requirementsVerified: string[];
  requirementsFailing: string[];
  requirementsInCatalogue: number;
}

function collectTests(suites: readonly JsonSuite[] | undefined): JsonTest[] {
  return (suites ?? []).flatMap((suite) => [
    ...(suite.specs ?? []).flatMap((spec) => spec.tests ?? []),
    ...collectTests(suite.suites),
  ]);
}

const percentage = (part: number, whole: number): number =>
  whole === 0 ? 0 : Math.round((part / whole) * 1000) / 10;

function requirementsOf(test: JsonTest): string[] {
  return (test.annotations ?? [])
    .filter(({ type, description }) => type === 'requirement' && description !== undefined)
    .map(({ description }) => description ?? '');
}

function specSummaries(report: JsonReport): SpecSummary[] {
  return (report.suites ?? [])
    .map((suite) => {
      const tests = collectTests([suite]).filter((test) => test.status !== 'skipped');
      const milliseconds = tests.reduce(
        (total, test) => total + (test.results?.at(-1)?.duration ?? 0),
        0,
      );
      return {
        file: suite.file ?? 'unknown',
        tests: tests.length,
        seconds: Math.round(milliseconds / 100) / 10,
      };
    })
    .sort((a, b) => b.seconds - a.seconds);
}

export function summarise(report: JsonReport, catalogueSize: number): Summary {
  const tests = collectTests(report.suites);
  const count = (status: JsonTest['status']): number =>
    tests.filter((test) => test.status === status).length;
  const passed = count('expected');
  const flaky = count('flaky');
  const failed = count('unexpected');
  const skipped = count('skipped');
  const executed = passed + flaky + failed;

  const names = [...new Set(tests.map((test) => test.projectName))].sort();
  const browsers = names.map((name) => {
    const own = tests.filter((test) => test.projectName === name && test.status !== 'skipped');
    const has = (status: JsonTest['status']): number =>
      own.filter((test) => test.status === status).length;
    return {
      name,
      total: own.length,
      passed: has('expected'),
      flaky: has('flaky'),
      failed: has('unexpected'),
    };
  });

  const verified = new Set(tests.filter((t) => t.status !== 'skipped').flatMap(requirementsOf));
  const failing = new Set(
    tests.filter((test) => test.status === 'unexpected').flatMap(requirementsOf),
  );

  return {
    total: tests.length,
    passed,
    flaky,
    failed,
    skipped,
    passRate: percentage(passed, executed),
    flakyRate: percentage(flaky, executed),
    durationSeconds: Math.round((report.stats?.duration ?? 0) / 100) / 10,
    browsers,
    environment: report.config?.metadata?.application ?? 'not recorded',
    specs: specSummaries(report),
    requirementsVerified: [...verified].sort(),
    requirementsFailing: [...failing].sort(),
    requirementsInCatalogue: catalogueSize,
  };
}

export function toMarkdown(summary: Summary): string {
  const rows = summary.browsers.map(
    ({ name, total, passed, flaky, failed }) =>
      `| ${name} | ${String(total)} | ${String(passed)} | ${String(flaky)} | ${String(failed)} |`,
  );
  const failing =
    summary.requirementsFailing.length > 0
      ? `Requirements with a failing test: ${summary.requirementsFailing.join(', ')}`
      : 'No requirement has a failing test.';
  return [
    '## Playwright results',
    '',
    '| Indicator | Value |',
    '| --- | --- |',
    `| Tests executed | ${String(summary.passed + summary.flaky + summary.failed)} (${String(summary.skipped)} skipped) |`,
    `| Pass rate (first attempt) | ${String(summary.passRate)} % |`,
    `| Failed | ${String(summary.failed)} |`,
    `| Flaky (passed on retry) | ${String(summary.flaky)} (${String(summary.flakyRate)} %) |`,
    `| Duration | ${String(summary.durationSeconds)} s |`,
    `| Environment | ${summary.environment} |`,
    `| Requirements verified | ${String(summary.requirementsVerified.length)} of ${String(summary.requirementsInCatalogue)} in the catalogue |`,
    '',
    '| Project (browser or API) | Tests | Passed | Flaky | Failed |',
    '| --- | --- | --- | --- | --- |',
    ...rows,
    '',
    '| Spec file | Tests | Test time (all browsers) |',
    '| --- | --- | --- |',
    ...summary.specs.map(
      ({ file, tests, seconds }) => `| ${file} | ${String(tests)} | ${String(seconds)} s |`,
    ),
    '',
    failing,
    '',
  ].join('\n');
}
