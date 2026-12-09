import { expect, test } from '@/fixtures';
import { trace } from '@/utils/traceability';

// Compatibility: the same checks run in Chromium, Firefox and WebKit (the three projects of
// playwright.config.ts), so a difference between browsers shows up as a failure in one of them.

test.describe('Compatibility (the same behaviour in every browser)', () => {
  test(
    'the login page exposes the same accessible structure',
    trace('REQ-CMP-01'),
    async ({ loginPage, page }) => {
      await loginPage.open();

      await expect(page.locator('body')).toMatchAriaSnapshot(`
        - heading "Connexion" [level=1]
        - textbox "E-mail"
        - textbox "Mot de passe"
        - button "Connexion"
        - paragraph:
          - link "Mot de passe oublié ?"
        - paragraph:
          - link "créer un compte"
      `);
    },
  );

  test(
    'the registration page exposes the same accessible structure',
    trace('REQ-CMP-01'),
    async ({ registerPage, page }) => {
      await registerPage.open();

      await expect(page.locator('body')).toMatchAriaSnapshot(`
        - heading "S'inscrire" [level=1]
        - textbox "Nom"
        - textbox "Prénom"
        - textbox "E-mail"
        - textbox "Mot de passe"
        - textbox "Confirmation du mot de passe"
        - button "Suivant"
        - paragraph:
          - link "s’identifier"
      `);
    },
  );

  test(
    'the forgotten-password page exposes the same accessible structure',
    trace('REQ-CMP-01'),
    async ({ forgotPasswordPage, page }) => {
      await forgotPasswordPage.open();

      await expect(page.locator('body')).toMatchAriaSnapshot(`
        - heading "Mot de passe oublié" [level=1]
        - textbox "E-mail"
        - button "Envoyer"
      `);
    },
  );

  test(
    'pressing Enter in the password field submits the login form',
    trace('REQ-CMP-01'),
    async ({ loginPage }) => {
      await loginPage.open();
      await loginPage.email.fill('nobody.at.all@example.com');
      await loginPage.password.fill('Whatever123!');

      await loginPage.password.press('Enter');

      await expect(loginPage.notifications.all).toHaveText(
        "Votre compte n'a pas été trouvé. Veuillez réessayer svp",
      );
    },
  );

  test.describe('on a phone-sized window', () => {
    test.use({ viewport: { width: 375, height: 667 } });

    test(
      'the login form can be completed and submitted',
      trace('REQ-CMP-01'),
      async ({ loginPage }) => {
        await loginPage.open();

        await loginPage.logIn('nobody.at.all@example.com', 'Whatever123!');

        await expect(loginPage.notifications.all).toBeVisible();
      },
    );
  });
});
