import path from 'node:path';

import { config as loadDotenv } from 'dotenv';
import { z } from 'zod';

/**
 * The only place that reads process.env. Values come from the shell, the CI or an optional
 * `.env` file (see `.env.example`); they are validated once, so a typo fails immediately with a
 * readable message instead of surfacing later as a mysterious timeout.
 */
const schema = z.object({
  /** An already deployed application to test. Without it the bundled demo app is started. */
  BASE_URL: z.url().optional(),
  /** Port of the bundled demo app. */
  DEMO_APP_PORT: z.coerce.number().int().min(1024).max(65_535).default(5300),
  /** Python interpreter that starts the bundled demo app. */
  PYTHON: z.string().min(1).default('python'),
  /** An installed Chrome to use instead of the browser downloaded by Playwright. */
  PW_CHROME_PATH: z.string().min(1).optional(),
  /** Set by GitHub Actions and most other CI systems. */
  CI: z.string().optional(),
});

export interface Environment {
  /** Where the tests send their requests. */
  baseURL: string;
  /** True when the application is started by the test run, false for an external deployment. */
  managesApp: boolean;
  port: number;
  python: string;
  chromePath: string | undefined;
  isCI: boolean;
}

/** Empty values count as unset: GitHub Actions passes an undefined variable as "". */
function withoutEmptyValues(source: NodeJS.ProcessEnv): Record<string, string> {
  return Object.fromEntries(
    Object.entries(source).filter((entry): entry is [string, string] => entry[1]?.trim() !== ''),
  );
}

export function parseEnvironment(source: NodeJS.ProcessEnv): Environment {
  const parsed = schema.safeParse(withoutEmptyValues(source));
  if (!parsed.success) {
    throw new Error(`Invalid test environment:\n${z.prettifyError(parsed.error)}`);
  }
  const { BASE_URL, DEMO_APP_PORT, PYTHON, PW_CHROME_PATH, CI } = parsed.data;
  return {
    baseURL: BASE_URL ?? `http://127.0.0.1:${String(DEMO_APP_PORT)}`,
    managesApp: BASE_URL === undefined,
    port: DEMO_APP_PORT,
    python: PYTHON,
    chromePath: PW_CHROME_PATH,
    isCI: CI !== undefined && CI !== 'false',
  };
}

/** The environment of this run: the shell and the CI first, then the optional `.env` file. */
export function loadEnvironment(): Environment {
  loadDotenv({ path: path.resolve(__dirname, '../.env'), quiet: true });
  return parseEnvironment(process.env);
}
