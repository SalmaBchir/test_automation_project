/**
 * Prints the QA indicators of a Playwright run as Markdown (and appends them to the job summary
 * on GitHub Actions):
 *     npx tsx scripts/qa-summary.ts [test-results/results.json]
 */
import { appendFileSync, existsSync, readFileSync } from 'node:fs';

import { type JsonReport, summarise, toMarkdown } from '../src/utils/qaSummary';
import { loadCatalogue } from '../src/utils/traceability';

const file = process.argv[2] ?? 'test-results/results.json';
if (!existsSync(file)) {
  console.error(`No JSON report at ${file}: run the tests first (the json reporter writes it).`);
  process.exit(2);
}
const report = JSON.parse(readFileSync(file, 'utf8')) as JsonReport;
const markdown = toMarkdown(summarise(report, loadCatalogue().size));

console.log(markdown);
const summaryFile = process.env['GITHUB_STEP_SUMMARY'];
if (summaryFile !== undefined && summaryFile !== '') {
  appendFileSync(summaryFile, `${markdown}\n`);
}
