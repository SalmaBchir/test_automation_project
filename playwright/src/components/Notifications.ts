import type { Locator, Page } from '@playwright/test';

/** The validation and status messages of a page: they carry role="alert". */
export class Notifications {
  constructor(private readonly page: Page) {}

  get all(): Locator {
    return this.page.getByRole('alert');
  }
}
