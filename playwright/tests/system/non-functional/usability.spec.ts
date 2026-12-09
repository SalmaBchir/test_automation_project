import type { Page } from '@playwright/test';

import { AccountStage, expect, test } from '@/fixtures';
import { trace } from '@/utils/traceability';

const PUBLIC_PAGES = ['/login', '/register', '/forgot-password'];

/** Collects what the page logs as an error or throws, until the returned function is called. */
function collectErrors(page: Page): () => string[] {
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') {
      errors.push(`console: ${message.text()}`);
    }
  });
  page.on('pageerror', (error) => errors.push(`script: ${error.message}`));
  return () => errors;
}

test.describe('Usability', () => {
  test(
    'the login form can be completed and submitted with the keyboard only',
    trace('REQ-USA-01'),
    async ({ app, loginPage, dashboardPage, page }) => {
      const { user } = await app.advanceTo(AccountStage.Subscribed);
      await loginPage.open();

      await loginPage.email.focus();
      await page.keyboard.type(user.email);
      await page.keyboard.press('Tab');
      await expect(loginPage.password).toBeFocused();
      await page.keyboard.type(user.password);
      await page.keyboard.press('Enter');

      await expect(dashboardPage.heading).toHaveText('Tableau de bord');
    },
  );

  test(
    'the registration form moves through its fields in reading order with Tab',
    trace('REQ-USA-01'),
    async ({ registerPage, page }) => {
      await registerPage.open();

      await registerPage.lastname.focus();
      for (const next of [
        registerPage.firstname,
        registerPage.email,
        registerPage.password,
        registerPage.passwordConfirmation,
      ]) {
        await page.keyboard.press('Tab');
        await expect(next).toBeFocused();
      }
    },
  );

  test('password fields are masked', trace('REQ-USA-02'), async ({ loginPage, registerPage }) => {
    await loginPage.open();
    await expect(loginPage.password).toHaveAttribute('type', 'password');

    await registerPage.open();
    await expect(registerPage.password).toHaveAttribute('type', 'password');
    await expect(registerPage.passwordConfirmation).toHaveAttribute('type', 'password');
  });

  test.describe('on a phone screen', () => {
    test.use({ viewport: { width: 375, height: 667 } });

    for (const path of PUBLIC_PAGES) {
      test(`${path} does not scroll sideways`, trace('REQ-USA-03'), async ({ page }) => {
        await page.goto(path);

        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );

        expect(overflow).toBeLessThanOrEqual(0);
      });
    }
  });

  for (const path of PUBLIC_PAGES) {
    test(
      `${path} runs without JavaScript or console errors`,
      trace('REQ-USA-04'),
      async ({ page }) => {
        const errors = collectErrors(page);

        await page.goto(path);
        await page.waitForLoadState('load');

        expect(errors()).toEqual([]);
      },
    );
  }
});
