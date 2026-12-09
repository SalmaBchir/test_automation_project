import { AccountStage, expect, test } from '@/fixtures';
import { validPassword } from '@/factories';
import { trace } from '@/utils/traceability';

test.describe('Password reset', () => {
  test(
    'a registered user is told that the link was sent',
    trace('REQ-PWD-01', { smoke: true }),
    async ({ app, forgotPasswordPage }) => {
      const { user } = await app.advanceTo(AccountStage.Registered);

      await forgotPasswordPage.open();
      await forgotPasswordPage.requestLink(user.email);

      await expect(forgotPasswordPage.notifications.all).toHaveText(
        'Nous avons envoyé par e-mail le lien de réinitialisation de votre mot de passe!',
      );
    },
  );

  const invalidRequests = [
    { name: 'no e-mail', email: '', message: 'Le champ E-mail est obligatoire.' },
    {
      name: 'an e-mail without an at sign',
      email: 'no-at-sign.example.com',
      message: 'Le champ E-mail doit contenir une adresse e-mail valide.',
    },
  ];
  for (const { name, email, message } of invalidRequests) {
    test(
      `asking for a link with ${name} shows "${message}"`,
      trace('REQ-PWD-01'),
      async ({ forgotPasswordPage }) => {
        await forgotPasswordPage.open();
        await forgotPasswordPage.requestLink(email);

        await expect(forgotPasswordPage.notifications.all).toHaveText(message);
      },
    );
  }

  test(
    'the link lets the user choose a new password and log in with it',
    trace('REQ-PWD-02', { smoke: true }),
    async ({ app, forgotPasswordPage, resetPasswordPage, loginPage, page }) => {
      const { user } = await app.advanceTo(AccountStage.Registered);
      const newPassword = validPassword();
      await forgotPasswordPage.open();
      await forgotPasswordPage.requestLink(user.email);

      await resetPasswordPage.openLink(await app.resetLink(user.email));
      await resetPasswordPage.chooseNewPassword(newPassword);
      await expect(loginPage.notifications.all).toHaveText('Votre mot de passe a été modifié !');

      await loginPage.logIn(user.email, newPassword);
      await expect(page).toHaveURL(/\/register\/company$/);
    },
  );

  const invalidPasswords = [
    {
      name: 'a password that is too short',
      password: 'Abc12?!',
      confirmation: 'Abc12?!',
      message: 'Le mot de passe doit contenir au moins 8 caractères.',
    },
    {
      name: 'a confirmation that differs',
      password: 'Abcdef12!',
      confirmation: 'Different12!',
      message: 'Le champ Confirmation du mot de passe ne correspond pas.',
    },
    {
      name: 'no password',
      password: '',
      confirmation: '',
      message: 'Le champ Mot de passe est obligatoire.',
    },
  ];
  for (const { name, password, confirmation, message } of invalidPasswords) {
    test(`choosing ${name} is refused`, trace('REQ-PWD-02'), async ({ app, resetPasswordPage }) => {
      const { user } = await app.advanceTo(AccountStage.Registered);
      await app.requestPasswordReset(user.email);

      await resetPasswordPage.openLink(await app.resetLink(user.email));
      await resetPasswordPage.chooseNewPassword(password, confirmation);

      await expect(resetPasswordPage.notifications.all).toHaveText(message);
    });
  }

  test(
    'a reset link works only once',
    trace('REQ-SEC-06'),
    async ({ app, resetPasswordPage, page }) => {
      const { user } = await app.advanceTo(AccountStage.Registered);
      await app.requestPasswordReset(user.email);
      const link = await app.resetLink(user.email);
      await resetPasswordPage.openLink(link);
      await resetPasswordPage.chooseNewPassword(validPassword());

      const second = await page.goto(link);

      expect(second?.status()).toBe(404);
    },
  );
});
