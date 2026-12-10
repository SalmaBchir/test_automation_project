/**
 * Defect detection rate of the Playwright suite. A green suite only proves something if it turns
 * red when the application is broken, so each defect injected into the demo app
 * (DEMO_APP_DEFECTS, see demo_app/) is run against the specs expected to catch it: at least one
 * test must fail. A baseline run on the correct application must stay green, otherwise a
 * "detection" could be a false alarm.
 *
 *     npx tsx scripts/defect-detection.ts [defect …]
 *
 * Exit code 1 when a defect is missed or the baseline fails.
 */
import { spawnSync } from 'node:child_process';
import { appendFileSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

interface RunStats {
  expected: number;
  unexpected: number;
  flaky: number;
}

const DEFECT_PORT = '5310';
const detectors = JSON.parse(readFileSync('defect-map.json', 'utf8')) as Record<string, string[]>;
const selected = process.argv.slice(2);
const defects = selected.length > 0 ? selected : Object.keys(detectors);
const scratch = mkdtempSync(path.join(tmpdir(), 'defect-detection-'));

function run(label: string, specs: string[], defect: string | undefined): RunStats {
  const reportFile = path.join(scratch, `${label}.json`);
  const result = spawnSync(
    'npx',
    [
      'playwright',
      'test',
      // The API specs run without a browser; the others in Chromium.
      '--project=api',
      '--project=chromium',
      '--retries=0',
      '--reporter=json',
      ...specs,
    ],
    {
      env: {
        ...process.env,
        DEMO_APP_PORT: DEFECT_PORT,
        DEMO_APP_DEFECTS: defect ?? '',
        PLAYWRIGHT_JSON_OUTPUT_FILE: reportFile,
      },
      encoding: 'utf8',
    },
  );
  try {
    return (JSON.parse(readFileSync(reportFile, 'utf8')) as { stats: RunStats }).stats;
  } catch {
    throw new Error(`No report for "${label}": ${result.stderr}`);
  }
}

const allSpecs = [...new Set(Object.values(detectors).flat())];
const baseline = run('baseline', allSpecs, undefined);
const baselineGreen = baseline.unexpected === 0 && baseline.expected > 0;

const rows = defects.map((defect) => {
  const specs = detectors[defect];
  if (specs === undefined) {
    throw new Error(`Unknown defect "${defect}"; known: ${Object.keys(detectors).join(', ')}`);
  }
  const { unexpected } = run(defect, specs, defect);
  return { defect, specs, failedTests: unexpected, caught: unexpected > 0 };
});

const caught = rows.filter((row) => row.caught).length;
const markdown = [
  '## Defect detection (Playwright: API project and Chromium)',
  '',
  `Baseline on the correct application: ${baselineGreen ? 'green' : 'RED'} (${String(baseline.expected)} tests passed, ${String(baseline.unexpected)} failed).`,
  '',
  '| Injected defect | Specs run | Failing tests | Caught |',
  '| --- | --- | --- | --- |',
  ...rows.map(
    ({ defect, specs, failedTests, caught: ok }) =>
      `| ${defect} | ${specs.map((spec) => path.basename(spec)).join(', ')} | ${String(failedTests)} | ${ok ? 'yes' : '**NO**'} |`,
  ),
  '',
  `Detection rate: **${String(caught)} of ${String(rows.length)}** injected defects caught.`,
  '',
].join('\n');

console.log(markdown);
mkdirSync('test-results', { recursive: true });
writeFileSync(
  'test-results/defect-detection.json',
  `${JSON.stringify({ baselineGreen, caught, total: rows.length, rows }, null, 2)}\n`,
);
const summaryFile = process.env['GITHUB_STEP_SUMMARY'];
if (summaryFile !== undefined && summaryFile !== '') {
  appendFileSync(summaryFile, `${markdown}\n`);
}
process.exit(baselineGreen && caught === rows.length ? 0 : 1);
