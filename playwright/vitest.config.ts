import { fileURLToPath } from 'node:url';

import { defineConfig } from 'vitest/config';

export default defineConfig({
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: {
    include: ['tests/component/**/*.test.ts'],
    coverage: {
      provider: 'v8',
      // The logic that is not exercised through a browser: data, configuration, traceability,
      // reporting. Page objects and fixtures are covered by the end-to-end tests themselves.
      include: ['src/factories/**', 'src/utils/**', 'src/api/schemas.ts', 'config/**'],
      reporter: ['text', 'json-summary'],
      thresholds: { lines: 90, functions: 90, branches: 85, statements: 90 },
    },
  },
});
