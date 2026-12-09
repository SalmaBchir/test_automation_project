import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

import {
  CATALOGUE_FILE,
  loadCatalogue,
  parseCatalogue,
  priorityOf,
  slug,
  trace,
  traceDetails,
} from '@/utils/traceability';

const SAMPLE = `
[[requirement]]
id = "REQ-A-01"
area = "Password reset"
title = "First"
type = "functional"
risk = 6

[[requirement]]
id = "REQ-B-01"
area = "Security"
title = "Second"
type = "non-functional"
risk = 4
`;

describe('priorityOf (same rule as the Python reports)', () => {
  it.each([
    [9, 'high'],
    [6, 'high'],
    [5, 'medium'],
    [4, 'medium'],
    [3, 'low'],
    [1, 'low'],
  ])('risk %i is %s', (risk, priority) => {
    expect(priorityOf(risk)).toBe(priority);
  });
});

describe('slug', () => {
  it('turns an area into a tag name', () => {
    expect(slug('Password reset')).toBe('password-reset');
    expect(slug('  Test tooling! ')).toBe('test-tooling');
  });
});

describe('parseCatalogue', () => {
  it('reads the requirements by id', () => {
    const catalogue = parseCatalogue(SAMPLE);

    expect([...catalogue.keys()]).toEqual(['REQ-A-01', 'REQ-B-01']);
    expect(catalogue.get('REQ-A-01')).toMatchObject({ area: 'Password reset', risk: 6 });
  });

  it('refuses a malformed requirement instead of guessing', () => {
    expect(() => parseCatalogue('[[requirement]]\nid = "REQ-X-01"\n')).toThrow(/Malformed/);
  });
});

describe('traceDetails', () => {
  const catalogue = parseCatalogue(SAMPLE);

  it('annotates the test and tags its level, type, area, priority and execution', () => {
    const details = traceDetails('REQ-A-01', catalogue, { smoke: true });

    expect(details.annotation).toEqual([{ type: 'requirement', description: 'REQ-A-01' }]);
    expect(details.tag).toEqual(
      expect.arrayContaining([
        '@system',
        '@functional',
        '@password-reset',
        '@high',
        '@regression',
        '@smoke',
        '@REQ-A-01',
      ]),
    );
  });

  it('does not tag @smoke unless asked', () => {
    expect(traceDetails('REQ-A-01', catalogue).tag).not.toContain('@smoke');
  });

  it('takes the highest risk when a test verifies several requirements', () => {
    const details = traceDetails(['REQ-A-01', 'REQ-B-01'], catalogue);

    expect(details.annotation).toHaveLength(2);
    expect(details.tag).toEqual(
      expect.arrayContaining(['@functional', '@non-functional', '@high']),
    );
    expect(details.tag).not.toContain('@medium');
  });

  it('stops the run on a requirement that is not in the catalogue', () => {
    expect(() => traceDetails('REQ-NOPE-99', catalogue)).toThrow(
      /Unknown requirement "REQ-NOPE-99"/,
    );
  });

  it('stops the run on a test that verifies nothing', () => {
    expect(() => traceDetails([], catalogue)).toThrow(/at least one requirement/);
  });
});

describe('the real catalogue (shared with the Python suites)', () => {
  it('lists every requirement of requirements.toml', () => {
    const ids = [...readFileSync(CATALOGUE_FILE, 'utf8').matchAll(/^id = "([^"]+)"/gm)].map(
      (match) => match[1],
    );

    expect(ids.length).toBeGreaterThan(20);
    expect([...loadCatalogue().keys()]).toEqual(ids);
  });

  it('resolves a requirement used by the end-to-end tests', () => {
    expect(trace('REQ-AUTH-01', { smoke: true }).tag).toContain('@authentication');
  });
});
