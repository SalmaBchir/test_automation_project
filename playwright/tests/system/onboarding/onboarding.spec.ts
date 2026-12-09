import { AccountStage, expect, test } from '@/fixtures';
import { company as newCompany, user as newUser } from '@/factories';
import { trace } from '@/utils/traceability';

test.describe('Subscription and onboarding', () => {
  test(
    'the whole onboarding through the UI, then logging out and back in',
    trace(['REQ-ONB-01', 'REQ-SUB-01'], { smoke: true }),
    async ({ registerPage, companyPage, subscriptionPage, dashboardPage, loginPage, page }) => {
      const user = newUser();

      await registerPage.open();
      await registerPage.register(user);
      await companyPage.register(newCompany());
      await subscriptionPage.chooseTrial();
      await expect(dashboardPage.heading).toHaveText('Tableau de bord');

      await dashboardPage.logOut();
      await expect(page).toHaveURL(/\/login$/);

      await loginPage.logIn(user.email, user.password);
      await expect(page).toHaveURL(/\/dashboard$/);
      await expect(dashboardPage.heading).toHaveText('Tableau de bord');
    },
  );

  test(
    'the offer page proposes the four offers',
    trace('REQ-SUB-01'),
    async ({ signIn, subscriptionPage }) => {
      await signIn(AccountStage.CompanyCreated);

      await subscriptionPage.open();

      await expect(subscriptionPage.offers).toHaveText(['Essai', 'Standard', 'Medium', 'Premium']);
    },
  );

  test(
    'a paid offer sends the customer to the payment provider',
    trace('REQ-SUB-01'),
    async ({ signIn, subscriptionPage, page }) => {
      // The payment page is out of scope (and external): the request is answered locally.
      await page.route('https://checkout.stripe.com/**', (route) =>
        route.fulfill({ status: 200, contentType: 'text/html', body: '<h1>Paiement</h1>' }),
      );
      await signIn(AccountStage.CompanyCreated);

      await subscriptionPage.open();
      await subscriptionPage.chooseButton('Standard').click();

      await expect(page).toHaveURL(/^https:\/\/checkout\.stripe\.com\//);
    },
  );
});
