import type { APIResponse } from '@playwright/test';
import { describe, expect, it } from 'vitest';

import { accountPayload, without } from '@/api/ApiClient';
import { account, bodyOf, problem, subscription, token } from '@/api/schemas';
import { user } from '@/factories';

const ACCOUNT = {
  id: 'a'.repeat(24),
  email: 'qa@example.com',
  lastname: 'Martin',
  firstname: 'Léa',
  company: null,
  subscribed: false,
  stage: 'registered',
};

/** The part of an APIResponse that `bodyOf` reads. */
function respond(body: unknown, status = 200): APIResponse {
  const text = typeof body === 'string' ? body : JSON.stringify(body);
  return {
    status: () => status,
    url: () => 'http://127.0.0.1:5300/api/v1/accounts/me',
    text: () => Promise.resolve(text),
    json: () => Promise.resolve(JSON.parse(text) as unknown),
  } as unknown as APIResponse;
}

describe('the consumer schemas of the API', () => {
  it('accept what the contract allows', () => {
    expect(account.safeParse(ACCOUNT).success).toBe(true);
    expect(
      subscription.safeParse({ offer: { id: 1, name: 'Essai' }, status: 'active' }).success,
    ).toBe(true);
  });

  it('refuse a field the contract does not list, which is how a leaked secret is caught', () => {
    expect(account.safeParse({ ...ACCOUNT, password_hash: 'scrypt:…' }).success).toBe(false);
    expect(token.safeParse({ access_token: 'x'.repeat(40), token_type: 'Bearer' }).success).toBe(
      false,
    );
  });

  it('refuse a value outside its enumeration or of the wrong type', () => {
    expect(account.safeParse({ ...ACCOUNT, stage: 'admin' }).success).toBe(false);
    expect(account.safeParse({ ...ACCOUNT, subscribed: 'no' }).success).toBe(false);
  });

  it('let a problem document carry members the contract does not know', () => {
    const parsed = problem.safeParse({ type: 'about:blank', title: 'x', status: 422, trace: 'y' });

    expect(parsed.success).toBe(true);
  });
});

describe('bodyOf', () => {
  it('returns the body when it matches', async () => {
    expect(await bodyOf(respond(ACCOUNT), account)).toEqual(ACCOUNT);
  });

  it('names the status, the path and every offending field when it does not', async () => {
    const failure = bodyOf(respond({ ...ACCOUNT, stage: 'admin', extra: 1 }, 201), account);

    await expect(failure).rejects.toThrow(/201 \/api\/v1\/accounts\/me/);
    await expect(failure).rejects.toThrow(/stage/);
  });

  it('says so when the body is not JSON', async () => {
    await expect(bodyOf(respond('<html>'), account)).rejects.toThrow(/not JSON/);
  });
});

describe('request payloads', () => {
  it('build the registration body with the field names of the API', () => {
    const registered = user();

    expect(accountPayload(registered)).toEqual({
      lastname: registered.lastname,
      firstname: registered.firstname,
      email: registered.email,
      password: registered.password,
      password_confirmation: registered.password,
    });
  });

  it('can leave one field out without touching the original', () => {
    const payload = accountPayload(user());

    expect(Object.keys(without(payload, 'email'))).not.toContain('email');
    expect(Object.keys(payload)).toContain('email');
  });
});
