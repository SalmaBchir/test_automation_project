import { describe, expect, it } from 'vitest';

import { type JsonReport, summarise, toMarkdown } from '@/utils/qaSummary';

const requirement = (id: string): { type: string; description: string } => ({
  type: 'requirement',
  description: id,
});

const report: JsonReport = {
  config: { metadata: { application: 'bundled demo app' } },
  stats: { duration: 12_345 },
  suites: [
    {
      file: 'authentication/login.spec.ts',
      specs: [
        {
          tests: [
            { projectName: 'chromium', status: 'expected', annotations: [requirement('REQ-A-01')] },
            { projectName: 'firefox', status: 'expected', annotations: [requirement('REQ-A-01')] },
          ],
        },
      ],
      suites: [
        {
          specs: [
            {
              tests: [
                {
                  projectName: 'chromium',
                  status: 'flaky',
                  annotations: [requirement('REQ-B-01')],
                },
                {
                  projectName: 'firefox',
                  status: 'unexpected',
                  annotations: [requirement('REQ-B-01')],
                },
                {
                  projectName: 'firefox',
                  status: 'skipped',
                  annotations: [requirement('REQ-C-01')],
                },
              ],
            },
          ],
        },
      ],
    },
  ],
};

describe('summarise', () => {
  const summary = summarise(report, 28);

  it('counts the verdicts, flaky tests apart from clean passes', () => {
    expect(summary).toMatchObject({ total: 5, passed: 2, flaky: 1, failed: 1, skipped: 1 });
  });

  it('computes the rates on the executed tests only', () => {
    expect(summary.passRate).toBe(50);
    expect(summary.flakyRate).toBe(25);
  });

  it('reports the duration in seconds', () => {
    expect(summary.durationSeconds).toBe(12.3);
  });

  it('details every browser', () => {
    expect(summary.browsers).toEqual([
      { name: 'chromium', total: 2, passed: 1, flaky: 1, failed: 0 },
      { name: 'firefox', total: 2, passed: 1, flaky: 0, failed: 1 },
    ]);
  });

  it('lists the requirements verified and failing, ignoring skipped tests', () => {
    expect(summary.requirementsVerified).toEqual(['REQ-A-01', 'REQ-B-01']);
    expect(summary.requirementsFailing).toEqual(['REQ-B-01']);
    expect(summary.requirementsInCatalogue).toBe(28);
  });

  it('records where the run took place', () => {
    expect(summary.environment).toBe('bundled demo app');
    expect(summarise({}, 28).environment).toBe('not recorded');
  });

  it('adds up the test time of each spec file, skipped tests left out', () => {
    expect(summary.specs).toEqual([{ file: 'authentication/login.spec.ts', tests: 4, seconds: 0 }]);
  });

  it('copes with an empty report', () => {
    expect(summarise({}, 28)).toMatchObject({ total: 0, passRate: 0, durationSeconds: 0 });
  });
});

describe('toMarkdown', () => {
  it('renders the indicators and the failing requirements', () => {
    const markdown = toMarkdown(summarise(report, 28));

    expect(markdown).toContain('| Pass rate (first attempt) | 50 % |');
    expect(markdown).toContain('| Requirements verified | 2 of 28 in the catalogue |');
    expect(markdown).toContain('| firefox | 2 | 1 | 0 | 1 |');
    expect(markdown).toContain('Requirements with a failing test: REQ-B-01');
    expect(markdown).toContain('| Environment | bundled demo app |');
    expect(markdown).toContain('| authentication/login.spec.ts | 4 | 0 s |');
  });
});
