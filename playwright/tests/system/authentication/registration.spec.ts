import { expect, test } from '@/fixtures';
import { MIN_PASSWORD_LENGTH, user as newUser, validPassword } from '@/factories';
import { trace } from '@/utils/traceability';

const EMAIL_REQUIRED = 'Le champ E-mail est obligatoire.';
const EMAIL_INVALID = 'Le champ E-mail doit contenir une adresse e-mail valide.';
const PASSWORD_SHORT = 'Le mot de passe doit contenir au moins 8 caractères.';

test.describe('Registration', () => {
  test(
    'a visitor creates an account and continues with the company',
    trace('REQ-REG-01', { smoke: true }),
    async ({ registerPage, companyPage, page }) => {
      await registerPage.open();
      await registerPage.register(newUser());

      await expect(page).toHaveURL(/\/register\/company$/);
      await expect(companyPage.heading).toHaveText('Votre entreprise');
    },
  );

  const requiredFields = [
    { field: 'lastname', message: 'Le champ Nom est obligatoire.' },
    { field: 'firstname', message: 'Le champ Prénom est obligatoire.' },
    { field: 'email', message: EMAIL_REQUIRED },
    { field: 'password', message: 'Le champ Mot de passe est obligatoire.' },
  ] as const;
  for (const { field, message } of requiredFields) {
    test(
      `leaving ${field} empty shows "${message}"`,
      trace('REQ-REG-02'),
      async ({ registerPage, page }) => {
        await registerPage.open();
        await registerPage.register(newUser(), { [field]: '' });

        await expect(registerPage.notifications.all).toHaveText(message);
        await expect(page).toHaveURL(/\/register$/);
      },
    );
  }

  test(
    'an empty form shows one message per required field, in order',
    trace('REQ-REG-02'),
    async ({ registerPage }) => {
      await registerPage.open();
      await registerPage.submit.click();

      await expect(registerPage.notifications.all).toHaveText([
        'Le champ Nom est obligatoire.',
        'Le champ Prénom est obligatoire.',
        EMAIL_REQUIRED,
        'Le champ Mot de passe est obligatoire.',
      ]);
    },
  );

  // The title describes the case: an "@" in a title would be read as a tag by Playwright.
  const invalidEmails = [
    { name: 'without an at sign', email: 'no-at-sign.example.com' },
    { name: 'without a domain', email: 'name@' },
    { name: 'containing a space', email: 'user name@example.com' },
  ];
  for (const { name, email } of invalidEmails) {
    test(`an e-mail address ${name} is refused`, trace('REQ-REG-02'), async ({ registerPage }) => {
      await registerPage.open();
      await registerPage.register(newUser(), { email });

      await expect(registerPage.notifications.all).toHaveText(EMAIL_INVALID);
    });
  }

  test(
    `a password of ${String(MIN_PASSWORD_LENGTH - 1)} characters is refused`,
    trace('REQ-REG-02'),
    async ({ registerPage, page }) => {
      await registerPage.open();
      await registerPage.register(newUser(), { password: validPassword(MIN_PASSWORD_LENGTH - 1) });

      await expect(registerPage.notifications.all).toHaveText(PASSWORD_SHORT);
      await expect(page).toHaveURL(/\/register$/);
    },
  );

  test(
    `a password of ${String(MIN_PASSWORD_LENGTH)} characters is accepted`,
    trace('REQ-REG-02'),
    async ({ registerPage, page }) => {
      await registerPage.open();
      await registerPage.register(newUser(), { password: validPassword(MIN_PASSWORD_LENGTH) });

      await expect(page).toHaveURL(/\/register\/company$/);
    },
  );

  test(
    'a confirmation that differs from the password is refused',
    trace('REQ-REG-02'),
    async ({ registerPage }) => {
      await registerPage.open();
      await registerPage.register(newUser(), { passwordConfirmation: 'Different1!' });

      await expect(registerPage.notifications.all).toHaveText(
        'Le champ Confirmation du mot de passe ne correspond pas.',
      );
    },
  );

  test(
    'an e-mail address that is already registered cannot register again',
    trace('REQ-REG-03'),
    async ({ app, registerPage, page }) => {
      const existing = newUser();
      await app.register(existing);

      await registerPage.open();
      await registerPage.register(newUser({ email: existing.email }));

      await expect(registerPage.notifications.all).toHaveText(
        "L'adresse e-mail est déjà utilisée.",
      );
      await expect(page).toHaveURL(/\/register$/);
    },
  );
});
