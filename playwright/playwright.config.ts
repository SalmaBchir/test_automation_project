import { defineConfig, devices } from '@playwright/test';

import { loadEnvironment } from './config/environments';

const { baseURL, chromePath, isCI, managesApp, port, python } = loadEnvironment();

export default defineConfig({
  testDir: './tests/system',
  outputDir: 'test-results',
  // Every test creates its own data and its own browser context, so tests can run in parallel.
  fullyParallel: true,
  forbidOnly: isCI,
  // One retry on CI only, and a test that passes on retry is reported as "flaky", never hidden.
  retries: isCI ? 1 : 0,
  // Two workers on the shared CI runners (stability first); every core on a developer machine.
  workers: isCI ? 2 : undefined,
  timeout: 30_000,
  expect: { timeout: 5_000 },
  // Recorded in the JSON report, so a result says where it was obtained.
  metadata: { application: managesApp ? 'bundled demo app' : baseURL, baseURL },
  reporter: isCI
    ? [
        ['github'],
        ['list'],
        // Each browser job writes a blob; the merge job turns them into one HTML/JUnit/JSON report.
        ['blob', { outputDir: 'blob-report' }],
      ]
    : [
        ['list'],
        ['html', { open: 'never' }],
        ['junit', { outputFile: 'test-results/junit.xml' }],
        ['json', { outputFile: 'test-results/results.json' }],
      ],
  use: {
    baseURL,
    locale: 'fr-FR',
    timezoneId: 'Europe/Paris',
    actionTimeout: 5_000,
    navigationTimeout: 10_000,
    // Evidence of a failure: trace (DOM snapshots, network, console), screenshot and, on CI, video.
    trace: isCI ? 'on-first-retry' : 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: isCI ? 'retain-on-failure' : 'off',
  },
  projects: [
    {
      // The JSON API tested through requests alone: no browser is started, so it needs no
      // download, runs in seconds and fails first, before the slower browser projects start.
      name: 'api',
      testDir: './tests/api',
    },
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        // Where the browsers cannot be downloaded, PW_CHROME_PATH points at an installed Chrome.
        ...(chromePath ? { launchOptions: { executablePath: chromePath } } : {}),
      },
    },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  // The bundled demo app is started for the run and stopped afterwards; with BASE_URL the tests
  // target an existing deployment instead.
  webServer: managesApp
    ? {
        command: `${python} -m demo_app --port ${String(port)}`,
        cwd: '..',
        url: `${baseURL}/login`,
        reuseExistingServer: !isCI,
        timeout: 30_000,
      }
    : undefined,
});
