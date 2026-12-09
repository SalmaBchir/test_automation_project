import { AccountStage, expect, test } from '@/fixtures';
import { trace } from '@/utils/traceability';

const PRIVATE_PATHS = [
  '/dashboard',
  '/profil',
  '/historiques',
  '/change-forfait',
  '/register/company',
];

test.describe('Access control', () => {
  for (const path of PRIVATE_PATHS) {
    test(
      `an anonymous visitor opening ${path} is sent to the login page`,
      trace('REQ-ACC-01'),
      async ({ page, loginPage }) => {
        await page.goto(path);

        await expect(page).toHaveURL(/\/login$/);
        await expect(loginPage.heading).toHaveText('Connexion');
      },
    );
  }

  const stages = [
    { stage: AccountStage.Registered, path: '/dashboard', lands: /\/register\/company$/ },
    { stage: AccountStage.CompanyCreated, path: '/dashboard', lands: /\/change-forfait$/ },
    { stage: AccountStage.Subscribed, path: '/register/company', lands: /\/dashboard$/ },
  ];
  for (const { stage, path, lands } of stages) {
    test(
      `a user at "${AccountStage[stage]}" opening ${path} is sent to the right step`,
      trace('REQ-ACC-01'),
      async ({ signIn, page }) => {
        await signIn(stage);

        await page.goto(path);

        await expect(page).toHaveURL(lands);
      },
    );
  }
});

test.describe('Session', () => {
  test(
    'after logging out, the Back button does not show the private page',
    trace('REQ-SES-01'),
    async ({ signIn, dashboardPage, loginPage, page }) => {
      await signIn(AccountStage.Subscribed);
      await dashboardPage.open();
      await expect(dashboardPage.heading).toHaveText('Tableau de bord');

      await dashboardPage.logOut();
      await expect(page).toHaveURL(/\/login$/);
      await page.goBack();

      await expect(loginPage.heading).toHaveText('Connexion');
      await expect(dashboardPage.heading).not.toHaveText('Tableau de bord');
    },
  );

  test(
    'an old session cookie is useless once the user has logged out',
    trace('REQ-SES-01'),
    async ({ app, context, signIn, page }) => {
      await signIn(AccountStage.Subscribed);
      const cookies = await context.cookies();
      await app.logOut();

      await context.clearCookies();
      await context.addCookies(cookies);
      await page.goto('/dashboard');

      await expect(page).toHaveURL(/\/login$/);
    },
  );

  test(
    'a session that is deleted in the browser ends the access',
    trace('REQ-SES-01'),
    async ({ signIn, context, page }) => {
      await signIn(AccountStage.Subscribed);
      await context.clearCookies();

      await page.goto('/dashboard');

      await expect(page).toHaveURL(/\/login$/);
    },
  );

  test(
    'two tabs share the session: logging out in one ends it in the other',
    trace('REQ-SES-01'),
    async ({ signIn, context, page, dashboardPage }) => {
      await signIn(AccountStage.Subscribed);
      const otherTab = await context.newPage();
      await otherTab.goto('/dashboard');
      await expect(otherTab).toHaveURL(/\/dashboard$/);

      await page.goto('/dashboard');
      await dashboardPage.logOut();
      await otherTab.reload();

      await expect(otherTab).toHaveURL(/\/login$/);
    },
  );
});
