import { Navigation } from '@/components';

import { BasePage } from './BasePage';

export class DashboardPage extends BasePage {
  readonly path = '/dashboard';

  readonly navigation = new Navigation(this.page);

  logOut(): Promise<void> {
    return this.navigation.logOut();
  }
}
