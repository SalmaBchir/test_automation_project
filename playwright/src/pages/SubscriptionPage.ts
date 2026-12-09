import type { Locator } from '@playwright/test';

import { BasePage } from './BasePage';

export class SubscriptionPage extends BasePage {
  readonly path = '/change-forfait';

  /** The "Choisir" button of the offer called `name` (Essai, Standard, Medium, Premium). */
  chooseButton(name: string): Locator {
    return this.page
      .locator('form')
      .filter({ has: this.page.getByRole('heading', { name, exact: true }) })
      .getByRole('button', { name: 'Choisir' });
  }

  get offers(): Locator {
    return this.page.getByRole('heading', { level: 4 });
  }

  async chooseTrial(): Promise<void> {
    await this.chooseButton('Essai').click();
  }
}
