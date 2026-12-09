import type { Company } from '@/factories';
import { BasePage } from './BasePage';

export class CompanyPage extends BasePage {
  readonly path = '/register/company';

  readonly name = this.page.getByLabel('Nom', { exact: true });
  readonly email = this.page.getByLabel('E-mail', { exact: true });
  readonly siret = this.page.getByLabel('SIRET', { exact: true });
  // The original application labels this button "Connexion"; the demo app keeps that wording.
  readonly submit = this.page.getByRole('button', { name: 'Connexion' });

  async register(company: Partial<Company>): Promise<void> {
    await this.name.fill(company.name ?? '');
    await this.email.fill(company.email ?? '');
    await this.siret.fill(company.siret ?? '');
    await this.submit.click();
  }
}
