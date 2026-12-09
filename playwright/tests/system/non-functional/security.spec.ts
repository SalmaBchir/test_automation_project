import { AccountStage, expect, test } from '@/fixtures';
import { user as newUser, validPassword } from '@/factories';
import { trace } from '@/utils/traceability';

const PUBLIC_PAGES = ['/login', '/register', '/forgot-password'];
const XSS_PAYLOADS = [
  { name: 'script tag', value: '<script>window.__injected = true</script>' },
  { name: 'image onerror', value: '<img src="x" onerror="window.__injected = true">' },
  { name: 'attribute break-out', value: '"><svg onload="window.__injected = true">' },
];

test.describe('Security (black-box)', () => {
  for (const path of PUBLIC_PAGES) {
    test(
      `${path} carries the protective headers and reveals no server version`,
      trace('REQ-SEC-01'),
      async ({ page }) => {
        const response = await page.goto(path);
        const headers = response?.headers() ?? {};

        expect(headers['x-content-type-options']).toBe('nosniff');
        expect(headers['x-frame-options']).toMatch(/^(DENY|SAMEORIGIN)$/);
        expect(headers['content-security-policy']).toContain('default-src');
        expect(headers['server'] ?? '').not.toMatch(/\d+\.\d+/);
      },
    );
  }

  test(
    'private pages forbid caching, so the Back button cannot restore them after logout',
    trace('REQ-SEC-01'),
    async ({ signIn, page }) => {
      await signIn(AccountStage.Subscribed);

      const response = await page.goto('/dashboard');

      expect(response?.headers()['cache-control']).toContain('no-store');
    },
  );

  test(
    'the session cookie cannot be read by scripts and is restricted to same-site requests',
    trace('REQ-SEC-02'),
    async ({ page, context }) => {
      await page.goto('/login');

      const [cookie] = await context.cookies();

      expect(cookie?.httpOnly).toBe(true);
      expect(['Lax', 'Strict']).toContain(cookie?.sameSite);
    },
  );

  for (const path of PUBLIC_PAGES) {
    test(
      `a form posted to ${path} without a CSRF token is rejected`,
      trace('REQ-SEC-03'),
      async ({ app }) => {
        const response = await app.submit(
          path,
          { email: 'qa@example.com', password: 'x' },
          { csrf: false },
        );

        expect(response.status()).toBe(400);
      },
    );
  }

  test('a guessed CSRF token is rejected as well', trace('REQ-SEC-03'), async ({ app }) => {
    await app.get('/login');

    const response = await app.http.post('/login', {
      form: { email: 'qa@example.com', password: 'x', _csrf: '0'.repeat(32) },
      maxRedirects: 0,
    });

    expect(response.status()).toBe(400);
  });

  for (const { name, value } of XSS_PAYLOADS) {
    test(
      `a value echoed back by the form cannot inject markup (${name})`,
      trace('REQ-SEC-04'),
      async ({ registerPage, page }) => {
        await registerPage.open();
        // A too-short password makes the server show the form again with the submitted values.
        await registerPage.register(newUser({ lastname: value }), { password: validPassword(7) });

        await expect(registerPage.notifications.all).toHaveCount(1);
        await expect(registerPage.lastname).toHaveValue(value);
        expect(await page.evaluate(() => '__injected' in window)).toBe(false);
        await expect(page.locator('script:not([src]), img[src="x"], svg[onload]')).toHaveCount(0);
      },
    );
  }

  test(
    'a SQL injection payload in the login form is just a refused login',
    trace('REQ-SEC-04'),
    async ({ loginPage, page }) => {
      await loginPage.open();
      await loginPage.logIn("' OR '1'='1' --", "' OR '1'='1");

      await expect(loginPage.notifications.all).toBeVisible();
      await expect(page).toHaveURL(/\/login$/);
    },
  );
});
