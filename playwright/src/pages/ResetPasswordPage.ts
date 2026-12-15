import { BasePage } from './BasePage';

/** Opened from the link in the e-mail, so it has no fixed path of its own. */
export class ResetPasswordPage extends BasePage {
  readonly path = '/reset-password';

  readonly password = this.page.getByLabel('Mot de passe', { exact: true });
  readonly passwordConfirmation = this.page.getByLabel('Confirmation du mot de passe', {
    exact: true,
  });
  readonly submit = this.page.getByRole('button', { name: 'Réinitialiser' });

  async openLink(link: string): Promise<void> {
    await this.page.goto(link);
  }

  async chooseNewPassword(password: string, confirmation = password): Promise<void> {
    await this.password.fill(password);
    await this.passwordConfirmation.fill(confirmation);
    await this.submitAndWaitForAnswer(this.submit);
  }
}
