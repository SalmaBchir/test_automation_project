import { AccountStage, expect, test } from '@/fixtures';
import { trace } from '@/utils/traceability';

const NOT_FOUND = "Votre compte n'a pas été trouvé. Veuillez réessayer svp";
const EMAIL_REQUIRED = 'Le champ E-mail est obligatoire.';
const EMAIL_INVALID = 'Le champ E-mail doit contenir une adresse e-mail valide.';
const PASSWORD_REQUIRED = 'Le champ Mot de passe est obligatoire.';

test.describe('Login', () => {
  test(
    'a user who finished the onboarding lands on the dashboard',
    trace('REQ-AUTH-01', { smoke: true }),
    async ({ app, loginPage, dashboardPage, page }) => {
      const { user } = await app.advanceTo(AccountStage.Subscribed);

      await loginPage.open();
      await loginPage.logIn(user.email, user.password);

      await expect(page).toHaveURL(/\/dashboard$/);
      await expect(dashboardPage.heading).toHaveText('Tableau de bord');
    },
  );

  const resumes = [
    { stage: AccountStage.Registered, url: /\/register\/company$/, heading: 'Votre entreprise' },
    {
      stage: AccountStage.CompanyCreated,
      url: /\/change-forfait$/,
      heading: 'Choisissez votre offre',
    },
  ];
  for (const { stage, url, heading } of resumes) {
    test(
      `a user who stopped at "${AccountStage[stage]}" resumes where they left`,
      trace('REQ-AUTH-01'),
      async ({ app, loginPage, page }) => {
        const { user } = await app.advanceTo(stage);

        await loginPage.open();
        await loginPage.logIn(user.email, user.password);

        await expect(page).toHaveURL(url);
        await expect(loginPage.heading).toHaveText(heading);
      },
    );
  }

  test(
    'a wrong password is refused with the same message as an unknown account',
    trace(['REQ-AUTH-02', 'REQ-SEC-05']),
    async ({ app, loginPage, page }) => {
      const { user } = await app.advanceTo(AccountStage.Registered);

      await loginPage.open();
      await loginPage.logIn(user.email, 'NotThePassword1!');

      await expect(loginPage.notifications.all).toHaveText(NOT_FOUND);
      await expect(page).toHaveURL(/\/login$/);
    },
  );

  test('an unknown e-mail address is refused', trace('REQ-AUTH-02'), async ({ loginPage }) => {
    await loginPage.open();
    await loginPage.logIn('nobody.at.all@example.com', 'Whatever123!');

    await expect(loginPage.notifications.all).toHaveText(NOT_FOUND);
  });

  const invalidInputs = [
    { name: 'no e-mail', email: '', password: 'Abcdef12!', message: EMAIL_REQUIRED },
    {
      name: 'an e-mail without an at sign',
      email: 'no-at-sign.example.com',
      password: 'Abcdef12!',
      message: EMAIL_INVALID,
    },
    {
      name: 'an e-mail without domain',
      email: 'name@',
      password: 'Abcdef12!',
      message: EMAIL_INVALID,
    },
    { name: 'no password', email: 'qa@example.com', password: '', message: PASSWORD_REQUIRED },
    {
      name: 'a blank password',
      email: 'qa@example.com',
      password: '   ',
      message: PASSWORD_REQUIRED,
    },
  ];
  for (const { name, email, password, message } of invalidInputs) {
    test(`submitting ${name} shows "${message}"`, trace('REQ-AUTH-02'), async ({ loginPage }) => {
      await loginPage.open();
      await loginPage.logIn(email, password);

      await expect(loginPage.notifications.all).toHaveText(message);
    });
  }

  test(
    'the login page links to password recovery and to account creation',
    trace('REQ-UI-01'),
    async ({ loginPage, page }) => {
      await loginPage.open();
      await expect(loginPage.heading).toHaveText('Connexion');

      await loginPage.forgotPasswordLink.click();
      await expect(page).toHaveURL(/\/forgot-password$/);

      await loginPage.open();
      await loginPage.createAccountLink.click();
      await expect(page).toHaveURL(/\/register$/);
    },
  );
});
