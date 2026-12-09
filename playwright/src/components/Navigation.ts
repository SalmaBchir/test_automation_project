import type { Locator, Page } from '@playwright/test';

/** The account menu of the signed-in pages. */
export class Navigation {
  readonly accountMenu: Locator;
  readonly logoutLink: Locator;

  constructor(page: Page) {
    this.accountMenu = page.getByRole('button', { name: 'Mon compte' });
    this.logoutLink = page.getByRole('link', { name: 'Déconnexion' });
  }

  async logOut(): Promise<void> {
    await this.accountMenu.click();
    await this.logoutLink.click();
  }
}
