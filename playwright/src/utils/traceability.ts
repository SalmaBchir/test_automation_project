import { readFileSync } from 'node:fs';
import path from 'node:path';

import { parse } from 'smol-toml';

/**
 * Traceability: every test names the requirement(s) it verifies, from the same catalogue as the
 * Python suites (docs/test-management/requirements.toml). From that single declaration the test
 * gets its annotations and its tags (level, type, priority, execution), so nobody has to keep
 * them in sync by hand, and an unknown requirement stops the run.
 */
export const CATALOGUE_FILE = path.resolve(
  __dirname,
  '../../../docs/test-management/requirements.toml',
);

export type Priority = 'high' | 'medium' | 'low';
export type Level = 'component' | 'integration' | 'system' | 'acceptance';

export interface Requirement {
  id: string;
  area: string;
  title: string;
  type: string;
  risk: number;
}

export interface TraceOptions {
  /** ISTQB test level; the tests of this project run against the whole system. */
  level?: Level;
  /** Part of the fast critical-path run (`--grep @smoke`). */
  smoke?: boolean;
}

export interface TestDetails {
  annotation: { type: string; description: string }[];
  tag: string[];
}

/** "Password reset" -> "password-reset": areas become tags. */
export function slug(text: string): string {
  return text
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/g, '-')
    .replaceAll(/^-|-$/g, '');
}

/** Risk (likelihood x impact, 1-9) to priority: the rule used by the Python reports. */
export function priorityOf(risk: number): Priority {
  if (risk >= 6) return 'high';
  if (risk >= 4) return 'medium';
  return 'low';
}

export function parseCatalogue(toml: string): Map<string, Requirement> {
  const document = parse(toml) as { requirement?: Record<string, unknown>[] };
  const catalogue = new Map<string, Requirement>();
  for (const entry of document.requirement ?? []) {
    const { id, area, title, type, risk } = entry;
    if (
      typeof id !== 'string' ||
      typeof area !== 'string' ||
      typeof title !== 'string' ||
      typeof type !== 'string' ||
      typeof risk !== 'number'
    ) {
      throw new Error(`Malformed requirement in the catalogue: ${JSON.stringify(entry)}`);
    }
    catalogue.set(id, { id, area, title, type, risk });
  }
  return catalogue;
}

let cached: Map<string, Requirement> | undefined;

export function loadCatalogue(): Map<string, Requirement> {
  cached ??= parseCatalogue(readFileSync(CATALOGUE_FILE, 'utf8'));
  return cached;
}

/** The annotations and tags of a test that verifies `ids`. */
export function traceDetails(
  ids: string | readonly string[],
  catalogue: ReadonlyMap<string, Requirement>,
  { level = 'system', smoke = false }: TraceOptions = {},
): TestDetails {
  const wanted = typeof ids === 'string' ? [ids] : [...ids];
  if (wanted.length === 0) {
    throw new Error('A test must verify at least one requirement');
  }
  const requirements = wanted.map((id) => {
    const found = catalogue.get(id);
    if (found === undefined) {
      throw new Error(
        `Unknown requirement "${id}": add it to docs/test-management/requirements.toml`,
      );
    }
    return found;
  });

  const highestRisk = Math.max(...requirements.map(({ risk }) => risk));
  const types = new Set(requirements.map(({ type }) => type));
  const tags = new Set<string>([
    `@${level}`,
    ...[...types].map((type) => `@${type}`),
    ...[...new Set(requirements.map(({ area }) => slug(area)))].map((area) => `@${area}`),
    `@${priorityOf(highestRisk)}`,
    '@regression',
    ...(smoke ? ['@smoke'] : []),
    ...wanted.map((id) => `@${id}`),
  ]);
  return {
    annotation: wanted.map((id) => ({ type: 'requirement', description: id })),
    tag: [...tags],
  };
}

/**
 * Details of a test: `test('…', trace('REQ-AUTH-01', { smoke: true }), async () => {…})`.
 */
export function trace(ids: string | readonly string[], options?: TraceOptions): TestDetails {
  return traceDetails(ids, loadCatalogue(), options);
}
