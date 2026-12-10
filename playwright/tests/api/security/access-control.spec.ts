import { expect, test } from '@/fixtures';
import { AccountStage } from '@/api/AppClient';
import { bodyOf, schemas } from '@/api';
import { company, user } from '@/factories';
import { trace } from '@/utils/traceability';

/** Every operation that needs a token, with a body where one is required. */
const SECURED = [
  { operation: 'GET /accounts/me', method: 'GET', path: '/accounts/me' },
  { operation: 'DELETE /accounts/me', method: 'DELETE', path: '/accounts/me' },
  { operation: 'POST /accounts/me/company', method: 'POST', path: '/accounts/me/company' },
  { operation: 'PUT /accounts/me/subscription', method: 'PUT', path: '/accounts/me/subscription' },
  { operation: 'DELETE /sessions/current', method: 'DELETE', path: '/sessions/current' },
];

const BAD_AUTHORIZATION_HEADERS = [
  'Bearer',
  'Bearer ',
  'bearer',
  'Basic dXNlcjpwYXNz',
  'Token abc123',
  'Bearer not-a-real-token',
  `Bearer ${'a'.repeat(5000)}`,
];

test.describe('Access control of the API', () => {
  test(
    'every protected operation refuses a call without a token',
    trace('REQ-API-04', { smoke: true }),
    async ({ api }) => {
      for (const { operation, method, path } of SECURED) {
        const response = await api.send(method, path, { body: {}, authenticated: false });

        expect.soft(response.status(), operation).toBe(401);
        expect.soft(response.headers()['www-authenticate'], operation).toBe('Bearer');
        await bodyOf(response, schemas.problem);
      }
    },
  );

  test(
    'an Authorization header that is not a valid token is refused, never a server error',
    trace('REQ-API-04'),
    async ({ api }) => {
      for (const header of BAD_AUTHORIZATION_HEADERS) {
        const response = await api.send('GET', '/accounts/me', {
          headers: { Authorization: header },
          authenticated: false,
        });

        expect.soft(response.status(), header.slice(0, 30)).toBe(401);
      }
    },
  );

  test(
    'the session cookie of the website is not a credential for the API',
    trace('REQ-API-04'),
    async ({ app }) => {
      await app.advanceTo(AccountStage.Subscribed);

      // `app.http` holds the website's session cookie and sends it to every request it makes.
      const response = await app.http.get('/api/v1/accounts/me', { maxRedirects: 0 });

      expect(response.status()).toBe(401);
    },
  );

  test(
    'a user cannot read the account of another user',
    trace('REQ-API-04', { smoke: true }),
    async ({ onboard }) => {
      const { client } = await onboard();
      const { user: victim, accountId } = await onboard();

      const response = await client.getAccount(accountId);

      expect(response.status()).toBe(403);
      expect(await response.text()).not.toContain(victim.email);
    },
  );

  test(
    'a user cannot delete, or change the company or the offer of, another account',
    trace('REQ-API-04'),
    async ({ onboard }) => {
      const { client } = await onboard();
      const { client: victim, accountId } = await onboard();

      expect((await client.deleteAccount(accountId)).status()).toBe(403);
      expect((await client.createCompany(company(), accountId)).status()).toBe(403);
      expect((await client.chooseOffer(1, accountId)).status()).toBe(403);

      // Nothing happened to the victim's account.
      expect(await bodyOf(await victim.getAccount(), schemas.account)).toMatchObject({
        stage: 'registered',
        company: null,
        subscribed: false,
      });
    },
  );

  test(
    'another account and an invented one cannot be told apart',
    trace('REQ-API-04'),
    async ({ onboard }) => {
      const { client } = await onboard();
      const { accountId } = await onboard();

      const existing = await client.getAccount(accountId);
      const invented = await client.getAccount('0'.repeat(24));

      expect(existing.status()).toBe(403);
      expect(invented.status()).toBe(403);
      expect(await existing.json()).toEqual(await invented.json());
    },
  );

  test(
    'fields a client must not set are ignored at registration',
    trace('REQ-API-02'),
    async ({ api }) => {
      const registered = user();
      const extra = {
        id: 'chosen-by-the-client',
        stage: 'subscribed',
        subscribed: true,
        role: 'admin',
        company: { name: 'x', email: 'x@example.com', siret: '1' },
      };

      const created = await bodyOf(await api.register(registered, extra), schemas.account);
      await api.authenticate(registered);
      const stored = await bodyOf(await api.getAccount(), schemas.account);

      expect(created.id).not.toBe('chosen-by-the-client');
      expect([stored.stage, stored.subscribed, stored.company]).toEqual([
        'registered',
        false,
        null,
      ]);
    },
  );
});
