import type { APIRequestContext, APIResponse } from '@playwright/test';

import type { Company, User } from '@/factories';
import { company as newCompany, user as newUser } from '@/factories';

import { AccountStage } from './AppClient';
import { bodyOf, account, token } from './schemas';

/** Where the JSON API lives; the HTML application is served from the root. */
export const API_PREFIX = '/api/v1';

const TRIAL_OFFER_ID = 1;
const RESET_TOKEN = /\/reset-password\/([\w-]+)/;

export interface RequestOptions {
  /** A JSON body (an object, or any value to send as JSON). */
  body?: unknown;
  /** A body sent as is, with the content type given in `headers`. */
  raw?: string;
  headers?: Record<string, string>;
  /** Send the bearer token of this client (default), or nothing. */
  authenticated?: boolean;
}

export interface Onboarding {
  user: User;
  company: Company | undefined;
  accountId: string;
}

/**
 * Typed access to the JSON API (`/api/v1`) through Playwright's `APIRequestContext`: no browser,
 * its own cookie jar (so the cookies of the website never leak into a test by accident), and a
 * bearer token kept per client, so a test can hold several users at once.
 */
export class ApiClient {
  /** The access token sent with authenticated requests. */
  token: string | undefined;
  private readonly registered: User[] = [];

  constructor(readonly http: APIRequestContext) {}

  async send(method: string, path: string, options: RequestOptions = {}): Promise<APIResponse> {
    const { body, raw, headers = {}, authenticated = true } = options;
    const sent: Record<string, string> = { ...headers };
    if (authenticated && this.token !== undefined) {
      sent['Authorization'] = `Bearer ${this.token}`;
    }
    return this.http.fetch(`${API_PREFIX}${path}`, {
      method,
      headers: sent,
      ...(raw === undefined ? (body === undefined ? {} : { data: body }) : { data: raw }),
      maxRedirects: 0,
    });
  }

  health(): Promise<APIResponse> {
    return this.send('GET', '/health', { authenticated: false });
  }

  offers(): Promise<APIResponse> {
    return this.send('GET', '/offers', { authenticated: false });
  }

  createAccount(payload: unknown): Promise<APIResponse> {
    return this.send('POST', '/accounts', { body: payload, authenticated: false });
  }

  /**
   * Register `user` (with `extra` fields added to the body); an account that was created is
   * deleted when the test ends (`cleanUp`).
   */
  async register(user: User, extra: Record<string, unknown> = {}): Promise<APIResponse> {
    const response = await this.createAccount({ ...accountPayload(user), ...extra });
    if (response.status() === 201) {
      this.registered.push(user);
    }
    return response;
  }

  signIn(email: string, password: string): Promise<APIResponse> {
    return this.send('POST', '/sessions', { body: { email, password }, authenticated: false });
  }

  /** Sign in and keep the token on this client. */
  async authenticate(user: User): Promise<string> {
    const response = await this.signIn(user.email, user.password);
    const { access_token: accessToken } = await bodyOf(response, token);
    this.token = accessToken;
    return accessToken;
  }

  signOut(): Promise<APIResponse> {
    return this.send('DELETE', '/sessions/current');
  }

  getAccount(id = 'me'): Promise<APIResponse> {
    return this.send('GET', `/accounts/${id}`);
  }

  deleteAccount(id = 'me'): Promise<APIResponse> {
    return this.send('DELETE', `/accounts/${id}`);
  }

  createCompany(payload: unknown, id = 'me'): Promise<APIResponse> {
    return this.send('POST', `/accounts/${id}/company`, { body: payload });
  }

  chooseOffer(offerId: unknown, id = 'me'): Promise<APIResponse> {
    return this.send('PUT', `/accounts/${id}/subscription`, { body: { offer_id: offerId } });
  }

  requestPasswordReset(email: string): Promise<APIResponse> {
    return this.send('POST', '/password-resets', { body: { email }, authenticated: false });
  }

  resetPassword(resetToken: string, password: string, confirmation: string): Promise<APIResponse> {
    return this.send('PUT', `/password-resets/${resetToken}`, {
      body: { password, password_confirmation: confirmation },
      authenticated: false,
    });
  }

  /** The token of the reset link in the last e-mail the application sent to `email`. */
  async resetTokenSentTo(email: string): Promise<string> {
    const response = await this.http.get(`/_dev/mailbox?to=${encodeURIComponent(email)}`);
    const mails = (await response.json()) as { body: string }[];
    const found = RESET_TOKEN.exec(mails.at(-1)?.body ?? '')?.[1];
    if (found === undefined) {
      throw new Error(`No reset link in the mailbox of ${email}`);
    }
    return found;
  }

  /**
   * Make an access token, a reset link or a login lock `seconds` older (demo-app helper: lets a
   * test cross the 15-minute expiry without waiting). Answers 404 where the helper is absent.
   */
  age(kind: string, key: string, seconds: number): Promise<APIResponse> {
    return this.http.post('/_dev/age', { data: { kind, key, seconds } });
  }

  /** Create an account that has reached `stage`; the client is signed in as that account. */
  async advanceTo(stage: AccountStage): Promise<Onboarding> {
    const user = newUser();
    await expectStatus(await this.register(user), 201, 'registration');
    await this.authenticate(user);
    const { id: accountId } = await bodyOf(await this.getAccount(), account);
    let company: Company | undefined;
    if (stage >= AccountStage.CompanyCreated) {
      company = newCompany();
      await expectStatus(await this.createCompany(company), 201, 'company registration');
    }
    if (stage >= AccountStage.Subscribed) {
      await expectStatus(await this.chooseOffer(TRIAL_OFFER_ID), 200, 'offer choice');
    }
    return { user, company, accountId };
  }

  /**
   * Delete the accounts this client registered, so a test leaves nothing behind. An account that
   * can no longer be signed in to (deleted by the test, password changed, address locked) is left
   * alone: only a server error is reported.
   */
  async cleanUp(): Promise<void> {
    for (const user of this.registered.splice(0)) {
      const response = await this.signIn(user.email, user.password);
      if (response.status() >= 500) {
        throw new Error(`Clean-up: sign-in of ${user.email} answered ${String(response.status())}`);
      }
      if (response.status() === 201) {
        const { access_token: accessToken } = await bodyOf(response, token);
        const deleted = await this.send('DELETE', '/accounts/me', {
          headers: { Authorization: `Bearer ${accessToken}` },
          authenticated: false,
        });
        if (deleted.status() >= 500) {
          throw new Error(`Clean-up: deleting ${user.email} answered ${String(deleted.status())}`);
        }
      }
    }
  }
}

/** The JSON body of a registration, with the field names of the API. */
export function accountPayload(user: User): Record<string, string> {
  return {
    lastname: user.lastname,
    firstname: user.firstname,
    email: user.email,
    password: user.password,
    password_confirmation: user.password,
  };
}

/** A copy of `payload` without the field `name`: how a test sends an incomplete body. */
export function without(payload: Record<string, unknown>, name: string): Record<string, unknown> {
  return Object.fromEntries(Object.entries(payload).filter(([key]) => key !== name));
}

async function expectStatus(response: APIResponse, expected: number, step: string): Promise<void> {
  if (response.status() !== expected) {
    throw new Error(
      `Set-up failed: ${step} answered ${String(response.status())}, expected ${String(expected)}: ${await response.text()}`,
    );
  }
}
