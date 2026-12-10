import { AccountStage, expect, test } from '@/fixtures';
import { bodyOf, schemas } from '@/api';
import { company as newCompany, user as newUser } from '@/factories';
import { trace } from '@/utils/traceability';

/**
 * The website and the JSON API serve the same accounts. These tests use each channel for what it
 * does best: the API prepares data and reads back what the screens did to it (fast, exact), the
 * browser does what only a browser can. They complement the Selenium tests of the same name in
 * tests/integration/ and the API-only tests in tests/api/: here the journey crosses the two
 * channels several times within one test, and the browser session is judged from the screen.
 */
test.describe('The website and the API together', () => {
  test(
    'an account created through the API is carried through the whole onboarding on the website',
    trace(['REQ-INT-01', 'REQ-INT-02'], { level: 'integration', smoke: true }),
    async ({ api, loginPage, companyPage, subscriptionPage, dashboardPage, page }) => {
      const user = newUser();
      const company = newCompany();
      expect((await api.register(user)).status()).toBe(201);
      await api.authenticate(user);

      // The website accepts the credentials chosen through the API, and asks for the next step.
      await loginPage.open();
      await loginPage.logIn(user.email, user.password);
      await expect(page).toHaveURL(/\/register\/company$/);

      // The company typed on the screen is what the API reports.
      await companyPage.register(company);
      await expect(page).toHaveURL(/\/change-forfait$/);
      expect(await bodyOf(await api.getAccount(), schemas.account)).toMatchObject({
        stage: 'company_registered',
        company,
      });

      // The offer chosen on the screen is what the API reports.
      await subscriptionPage.chooseTrial();
      await expect(dashboardPage.heading).toHaveText('Tableau de bord');
      expect(await bodyOf(await api.getAccount(), schemas.account)).toMatchObject({
        stage: 'subscribed',
        subscribed: true,
      });
    },
  );

  test(
    'the offers shown on the website are the offers the API publishes',
    trace('REQ-INT-02', { level: 'integration' }),
    async ({ api, signIn, subscriptionPage }) => {
      const { offers } = await bodyOf(await api.offers(), schemas.offerList);
      await signIn(AccountStage.CompanyCreated);

      await subscriptionPage.open();

      await expect(subscriptionPage.offers).toHaveText(offers.map(({ name }) => name));
    },
  );

  test(
    'signing out of one channel ends that credential only',
    trace('REQ-INT-03', { level: 'integration' }),
    async ({ api, signIn, dashboardPage, loginPage, page }) => {
      const { user } = await signIn(AccountStage.Subscribed);
      await api.authenticate(user);

      // Leaving the website does not revoke the API token...
      await dashboardPage.open();
      await dashboardPage.logOut();
      await expect(page).toHaveURL(/\/login$/);
      expect((await api.getAccount()).status()).toBe(200);

      // ...and signing out of the API does not close the browser session.
      await loginPage.logIn(user.email, user.password);
      await expect(dashboardPage.heading).toHaveText('Tableau de bord');
      expect((await api.signOut()).status()).toBe(204);
      await dashboardPage.open();
      await expect(dashboardPage.heading).toHaveText('Tableau de bord');
    },
  );
});
