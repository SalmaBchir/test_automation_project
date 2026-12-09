import type { User } from '@/factories';
import { BasePage } from './BasePage';

export class RegisterPage extends BasePage {
  readonly path = '/register';

  readonly lastname = this.page.getByLabel('Nom', { exact: true });
  readonly firstname = this.page.getByLabel('Prénom', { exact: true });
  readonly email = this.page.getByLabel('E-mail', { exact: true });
  readonly password = this.page.getByLabel('Mot de passe', { exact: true });
  readonly passwordConfirmation = this.page.getByLabel('Confirmation du mot de passe', {
    exact: true,
  });
  readonly submit = this.page.getByRole('button', { name: 'Suivant' });
  readonly loginLink = this.page.getByRole('link', { name: 's’identifier' });

  /** Fill and submit the form; a field left out of `overrides` gets the user's value. */
  async register(
    user: User,
    overrides: Partial<Record<keyof User | 'passwordConfirmation', string>> = {},
  ): Promise<void> {
    await this.lastname.fill(overrides.lastname ?? user.lastname);
    await this.firstname.fill(overrides.firstname ?? user.firstname);
    await this.email.fill(overrides.email ?? user.email);
    await this.password.fill(overrides.password ?? user.password);
    await this.passwordConfirmation.fill(
      overrides.passwordConfirmation ?? overrides.password ?? user.password,
    );
    await this.submit.click();
  }
}
