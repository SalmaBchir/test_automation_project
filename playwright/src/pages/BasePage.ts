import type { Locator, Page } from '@playwright/test';

import { Notifications } from '@/components';

/**
 * Base of every page object. A page object exposes what the user sees (locators) and what the
 * user does (intent-named actions). It never asserts: the checks belong to the tests.
 */
export abstract class BasePage {
  abstract readonly path: string;

  readonly notifications: Notifications;

  constructor(protected readonly page: Page) {
    this.notifications = new Notifications(page);
  }

  /** The main heading of the page. */
  get heading(): Locator {
    return this.page.getByRole('heading', { level: 1 });
  }

  async open(): Promise<void> {
    await this.page.goto(this.path);
  }

  /**
   * Click a submit button and return once the server has answered the form. A click returns as
   * soon as the navigation starts, so the next step (reading the mailbox, opening a link) could
   * otherwise run before the server has handled the form, which WebKit makes visible.
   */
  protected async submitAndWaitForAnswer(button: Locator): Promise<void> {
    await Promise.all([
      this.page.waitForResponse(
        (response) =>
          response.request().method() === 'POST' && response.request().isNavigationRequest(),
      ),
      button.click(),
    ]);
  }
}
