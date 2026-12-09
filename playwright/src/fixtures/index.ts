import { test as base, type APIRequestContext } from '@playwright/test';

import {
  CompanyPage,
  DashboardPage,
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
  SubscriptionPage,
} from '@/pages';
import { AppClient, type AccountStage, type Onboarded } from '@/api/AppClient';

interface Fixtures {
  /** Fails any test that does not declare the requirement it verifies (see `trace`). */
  requirementDeclared: undefined;
  /** Creates another HTTP client with its own cookie jar (a second user, for example). */
  newClient: () => Promise<AppClient>;
  /** HTTP access to the application, with its own cookie jar (isolated per test). */
  app: AppClient;
  /** Create an account that has reached a stage and sign the browser in as that user. */
  signIn: (stage: AccountStage) => Promise<Onboarded>;
  loginPage: LoginPage;
  registerPage: RegisterPage;
  companyPage: CompanyPage;
  subscriptionPage: SubscriptionPage;
  dashboardPage: DashboardPage;
  forgotPasswordPage: ForgotPasswordPage;
  resetPasswordPage: ResetPasswordPage;
}

export const test = base.extend<Fixtures>({
  requirementDeclared: [
    // Playwright requires the first argument to be an object pattern, even when empty.
    // eslint-disable-next-line no-empty-pattern
    async ({}, use, testInfo) => {
      const declared = testInfo.annotations.some(({ type }) => type === 'requirement');
      if (!declared) {
        throw new Error(
          `"${testInfo.title}" declares no requirement: use trace('REQ-…') in its details`,
        );
      }
      await use(undefined);
    },
    { auto: true },
  ],

  newClient: async ({ playwright, baseURL }, use) => {
    const contexts: APIRequestContext[] = [];
    await use(async () => {
      const http = await playwright.request.newContext({ ...(baseURL ? { baseURL } : {}) });
      contexts.push(http);
      return new AppClient(http);
    });
    await Promise.all(contexts.map((http) => http.dispose()));
  },

  app: async ({ newClient }, use) => {
    await use(await newClient());
  },

  // Preconditions are created through HTTP and the session cookie is handed to the browser:
  // the UI is only used for what the test is about.
  signIn: async ({ app, context }, use) => {
    await use(async (stage) => {
      const onboarded = await app.advanceTo(stage);
      await context.addCookies((await app.http.storageState()).cookies);
      return onboarded;
    });
  },

  loginPage: ({ page }, use) => use(new LoginPage(page)),
  registerPage: ({ page }, use) => use(new RegisterPage(page)),
  companyPage: ({ page }, use) => use(new CompanyPage(page)),
  subscriptionPage: ({ page }, use) => use(new SubscriptionPage(page)),
  dashboardPage: ({ page }, use) => use(new DashboardPage(page)),
  forgotPasswordPage: ({ page }, use) => use(new ForgotPasswordPage(page)),
  resetPasswordPage: ({ page }, use) => use(new ResetPasswordPage(page)),
});

export { expect } from '@playwright/test';
export { AccountStage } from '@/api/AppClient';
