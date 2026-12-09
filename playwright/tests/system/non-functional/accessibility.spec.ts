import AxeBuilder from '@axe-core/playwright';
import type { Page } from '@playwright/test';

import { AccountStage, expect, test } from '@/fixtures';
import { trace } from '@/utils/traceability';

const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'];
const BLOCKING_IMPACTS = ['serious', 'critical'];

/** Serious and critical WCAG 2.x A/AA violations of the page shown (same bar as the Selenium suite). */
async function blockingViolations(page: Page): Promise<string[]> {
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  return violations
    .filter((violation) => BLOCKING_IMPACTS.includes(violation.impact ?? ''))
    .map(
      (violation) =>
        `[${violation.impact ?? '?'}] ${violation.id}: ${violation.help} (${String(violation.nodes.length)})`,
    );
}

test.describe('Accessibility (automated, WCAG 2.x A and AA)', () => {
  for (const path of ['/login', '/register', '/forgot-password']) {
    test(
      `${path} has no serious accessibility violation`,
      trace('REQ-A11Y-01'),
      async ({ page }) => {
        await page.goto(path);

        expect(await blockingViolations(page)).toEqual([]);
      },
    );
  }

  const privatePages = [
    { stage: AccountStage.Registered, path: '/register/company' },
    { stage: AccountStage.CompanyCreated, path: '/change-forfait' },
    { stage: AccountStage.Subscribed, path: '/dashboard' },
    { stage: AccountStage.Subscribed, path: '/profil' },
    { stage: AccountStage.Subscribed, path: '/historiques' },
  ];
  for (const { stage, path } of privatePages) {
    test(
      `${path} has no serious accessibility violation`,
      trace('REQ-A11Y-01'),
      async ({ signIn, page }) => {
        await signIn(stage);
        await page.goto(path);

        expect(await blockingViolations(page)).toEqual([]);
      },
    );
  }

  test(
    'the audit itself detects violations (it is not silent)',
    trace('REQ-A11Y-01'),
    async ({ page }) => {
      await page.setContent('<html><body><img src="x.png"><input></body></html>');

      const found = await blockingViolations(page);

      expect(found.join('\n')).toMatch(/image-alt|label/);
    },
  );
});
