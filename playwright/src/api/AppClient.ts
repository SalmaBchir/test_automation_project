import type { APIRequestContext, APIResponse } from '@playwright/test';

import type { Company, User } from '@/factories';
import { company as newCompany, user as newUser } from '@/factories';

const CSRF_FIELD = /name="_csrf"\s+value="([^"]+)"/;
const RESET_LINK = /https?:\/\/\S+\/reset-password\/[\w-]+/;
const TRIAL_OFFER_ID = '1';

/** How far an account has progressed through the onboarding, in order. */
export enum AccountStage {
  Anonymous = 0,
  Registered = 1,
  CompanyCreated = 2,
  Subscribed = 3,
}

export interface Onboarded {
  user: User;
  company: Company | undefined;
}

/**
 * Browser-less access to the application's forms: fast, reliable set-up (an account created
 * without clicking through the UI) and request-level checks. It has its own cookie jar, so the
 * session it creates can be handed to a browser context.
 */
export class AppClient {
  constructor(readonly http: APIRequestContext) {}

  /** GET without following redirects, so the status code stays visible. */
  get(path: string): Promise<APIResponse> {
    return this.http.get(path, { maxRedirects: 0 });
  }

  async csrfToken(path: string): Promise<string> {
    const token = CSRF_FIELD.exec(await (await this.http.get(path)).text())?.[1];
    if (token === undefined) {
      throw new Error(`No CSRF token in the form at ${path}`);
    }
    return token;
  }

  /** POST a form. The CSRF token of the page is added unless `csrf` is false. */
  async submit(
    path: string,
    fields: Record<string, string>,
    { csrf = true, formPath = path }: { csrf?: boolean; formPath?: string } = {},
  ): Promise<APIResponse> {
    const form = csrf ? { ...fields, _csrf: await this.csrfToken(formPath) } : fields;
    return this.http.post(path, { form, maxRedirects: 0 });
  }

  async register(user: User): Promise<void> {
    const response = await this.submit('/register', {
      nom: user.lastname,
      prenom: user.firstname,
      email: user.email,
      password: user.password,
      password_confirmation: user.password,
    });
    expectRedirect(response, 'registration');
  }

  async createCompany(company: Company): Promise<void> {
    const response = await this.submit('/register/company', {
      nom: company.name,
      email: company.email,
      siret: company.siret,
    });
    expectRedirect(response, 'company registration');
  }

  async chooseTrialOffer(): Promise<void> {
    const response = await this.submit('/change-forfait', { abonnement_id: TRIAL_OFFER_ID });
    expectRedirect(response, 'offer choice');
  }

  async logIn(user: User): Promise<void> {
    const response = await this.submit('/login', { email: user.email, password: user.password });
    expectRedirect(response, 'login');
  }

  async logOut(): Promise<void> {
    await this.get('/logout');
  }

  /** Create an account that has reached `stage`, signed in on this client. */
  async advanceTo(stage: AccountStage): Promise<Onboarded> {
    const user = newUser();
    await this.register(user);
    let company: Company | undefined;
    if (stage >= AccountStage.CompanyCreated) {
      company = newCompany();
      await this.createCompany(company);
    }
    if (stage >= AccountStage.Subscribed) {
      await this.chooseTrialOffer();
    }
    return { user, company };
  }

  async requestPasswordReset(email: string): Promise<void> {
    const response = await this.submit('/forgot-password', { email });
    if (response.status() !== 200) {
      throw new Error(`Password reset request answered ${String(response.status())}`);
    }
  }

  /** The reset link of the last e-mail sent to `email`, read from the demo app's mail outbox. */
  async resetLink(email: string): Promise<string> {
    const response = await this.http.get(`/_dev/mailbox?to=${encodeURIComponent(email)}`);
    const mails = (await response.json()) as { body: string }[];
    const link = RESET_LINK.exec(mails.at(-1)?.body ?? '')?.[0];
    if (link === undefined) {
      throw new Error(`No reset link in the mailbox of ${email}`);
    }
    return link;
  }
}

function expectRedirect(response: APIResponse, what: string): void {
  if (response.status() !== 302) {
    throw new Error(`Set-up failed: ${what} answered ${String(response.status())}, expected 302`);
  }
}
