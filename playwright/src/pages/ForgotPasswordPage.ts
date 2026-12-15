import { BasePage } from './BasePage';

export class ForgotPasswordPage extends BasePage {
  readonly path = '/forgot-password';

  readonly email = this.page.getByLabel('E-mail', { exact: true });
  readonly submit = this.page.getByRole('button', { name: 'Envoyer' });

  async requestLink(email: string): Promise<void> {
    await this.email.fill(email);
    await this.submitAndWaitForAnswer(this.submit);
  }
}
