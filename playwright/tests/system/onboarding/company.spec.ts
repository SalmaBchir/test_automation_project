import { AccountStage, expect, test } from '@/fixtures';
import { company as newCompany } from '@/factories';
import { trace } from '@/utils/traceability';

test.describe('Company registration', () => {
  test(
    'a registered user registers their company and continues with the offer',
    trace('REQ-COM-01', { smoke: true }),
    async ({ signIn, companyPage, subscriptionPage, page }) => {
      await signIn(AccountStage.Registered);

      await companyPage.open();
      await companyPage.register(newCompany());

      await expect(page).toHaveURL(/\/change-forfait$/);
      await expect(subscriptionPage.heading).toHaveText('Choisissez votre offre');
    },
  );

  test(
    'an empty form shows one message per required field',
    trace('REQ-COM-02'),
    async ({ signIn, companyPage }) => {
      await signIn(AccountStage.Registered);

      await companyPage.open();
      await companyPage.submit.click();

      await expect(companyPage.notifications.all).toHaveText([
        'Le champ nom est obligatoire.',
        'Le champ E-mail est obligatoire.',
        'Le champ siret est obligatoire.',
      ]);
    },
  );

  test(
    'an invalid e-mail address is refused',
    trace('REQ-COM-02'),
    async ({ signIn, companyPage }) => {
      await signIn(AccountStage.Registered);

      await companyPage.open();
      await companyPage.register(newCompany({ email: 'not-an-address' }));

      await expect(companyPage.notifications.all).toHaveText(
        "Le format de l'adresse email est invalide.",
      );
    },
  );

  test(
    'a company that is already registered cannot be registered again',
    trace('REQ-COM-03'),
    async ({ newClient, signIn, companyPage, page }) => {
      const other = await newClient();
      const { company } = await other.advanceTo(AccountStage.CompanyCreated);
      await signIn(AccountStage.Registered);

      await companyPage.open();
      await companyPage.register(newCompany({ email: company?.email ?? '' }));

      await expect(companyPage.notifications.all).toHaveText(
        'La valeur du champ E-mail est déjà utilisée.',
      );
      await expect(page).toHaveURL(/\/register\/company$/);
    },
  );
});
