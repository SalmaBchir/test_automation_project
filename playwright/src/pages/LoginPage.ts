import { BasePage } from './BasePage';

export class LoginPage extends BasePage {
  readonly path = '/login';

  readonly email = this.page.getByLabel('E-mail', { exact: true });
  readonly password = this.page.getByLabel('Mot de passe', { exact: true });
  readonly submit = this.page.getByRole('button', { name: 'Connexion' });
  readonly forgotPasswordLink = this.page.getByRole('link', { name: 'Mot de passe oublié ?' });
  readonly createAccountLink = this.page.getByRole('link', { name: 'créer un compte' });

  async logIn(email: string, password: string): Promise<void> {
    await this.email.fill(email);
    await this.password.fill(password);
    await this.submit.click();
  }
}
