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
import { ApiClient, type Onboarding } from '@/api/ApiClient';
import { AccountStage, AppClient, type Onboarded } from '@/api/AppClient';

interface Fixtures {
  /** Fails any test that does not declare the requirement it verifies (see `trace`). */
  requirementDeclared: undefined;
  /** Creates another HTTP client with its own cookie jar (a second user, for example). */
  newClient: () => Promise<AppClient>;
  /** HTTP access to the application, with its own cookie jar (isolated per test). */
  app: AppClient;
  /** Another client of the JSON API, with its own token and cookie jar (a second user, say). */
  newApi: () => Promise<ApiClient>;
  /** The JSON API, not signed in. The accounts it registers are deleted when the test ends. */
  api: ApiClient;
  /** Create an account through the API, advanced to a stage and signed in on its own client. */
  onboard: (stage?: AccountStage) => Promise<Onboarding & { client: ApiClient }>;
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

  newApi: async ({ playwright, baseURL }, use) => {
    const clients: ApiClient[] = [];
    await use(async () => {
      const http = await playwright.request.newContext({ ...(baseURL ? { baseURL } : {}) });
      const client = new ApiClient(http);
      clients.push(client);
      return client;
    });
    // Whatever the test registered is deleted, so runs against a shared deployment stay clean.
    try {
      for (const client of clients) {
        await client.cleanUp();
      }
    } finally {
      await Promise.all(clients.map((client) => client.http.dispose()));
    }
  },

  api: async ({ newApi }, use) => {
    await use(await newApi());
  },

  onboard: async ({ newApi }, use) => {
    await use(async (stage = AccountStage.Registered) => {
      const client = await newApi();
      return { ...(await client.advanceTo(stage)), client };
    });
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
