import { defineConfig } from '@playwright/test';

/**
 * Turns the blob reports of the browser jobs into the final reports:
 *     npx playwright merge-reports --config=merge.config.ts blob-reports
 */
export default defineConfig({
  testDir: './tests/system',
  reporter: [
    ['html', { open: 'never' }],
    ['junit', { outputFile: 'test-results/junit.xml' }],
    ['json', { outputFile: 'test-results/results.json' }],
  ],
});
