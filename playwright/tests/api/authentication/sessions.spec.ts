import { expect, test } from '@/fixtures';
import { AccountStage } from '@/api/AppClient';
import { bodyOf, schemas } from '@/api';
import { user } from '@/factories';
import { trace } from '@/utils/traceability';

const TOKEN_LIFETIME_SECONDS = 900;

test.describe('Signing in to the API', () => {
  test(
    'valid credentials give a bearer token that is never cached',
    trace('REQ-API-03', { smoke: true }),
    async ({ onboard, api }) => {
      const { user: registered } = await onboard();

      const response = await api.signIn(registered.email, registered.password);

      expect(response.status()).toBe(201);
      const issued = await bodyOf(response, schemas.token);
      expect(issued.expires_in).toBe(TOKEN_LIFETIME_SECONDS);
      expect(response.headers()['cache-control']).toBe('no-store');
    },
  );

  test('every sign-in gives a new token', trace('REQ-API-03'), async ({ onboard, api }) => {
    const { user: registered } = await onboard();

    const first = await bodyOf(
      await api.signIn(registered.email, registered.password),
      schemas.token,
    );
    const second = await bodyOf(
      await api.signIn(registered.email, registered.password),
      schemas.token,
    );

    expect(first.access_token).not.toBe(second.access_token);
  });

  test(
    'the token opens the account of its owner, and only its data',
    trace('REQ-API-03', { smoke: true }),
    async ({ onboard }) => {
      const { user: registered, client, accountId } = await onboard();

      const response = await client.getAccount();

      expect(response.status()).toBe(200);
      const read = await bodyOf(response, schemas.account);
      expect(read).toMatchObject({
        id: accountId,
        email: registered.email,
        lastname: registered.lastname,
        firstname: registered.firstname,
        stage: 'registered',
        company: null,
        subscribed: false,
      });
    },
  );

  test(
    '"me" and the id of the account designate the same account',
    trace('REQ-API-03'),
    async ({ onboard }) => {
      const { client, accountId } = await onboard(AccountStage.Subscribed);

      const byAlias = await bodyOf(await client.getAccount('me'), schemas.account);
      const byId = await bodyOf(await client.getAccount(accountId), schemas.account);

      expect(byId).toEqual(byAlias);
    },
  );

  test(
    'a wrong password and an unknown address are refused identically',
    trace('REQ-API-03'),
    async ({ onboard, api }) => {
      const { user: registered } = await onboard();

      const wrongPassword = await api.signIn(registered.email, `${registered.password}x`);
      const unknownAddress = await api.signIn(user().email, registered.password);

      expect(wrongPassword.status()).toBe(401);
      expect(unknownAddress.status()).toBe(401);
      expect(wrongPassword.headers()['www-authenticate']).toBe('Bearer');
      // The same answer, word for word: nothing tells whether the address has an account.
      expect(await bodyOf(wrongPassword, schemas.problem)).toEqual(
        await bodyOf(unknownAddress, schemas.problem),
      );
    },
  );

  test(
    'incomplete credentials are a validation error naming the missing fields',
    trace('REQ-API-03'),
    async ({ api }) => {
      const cases = [
        { payload: {}, fields: ['email', 'password'] },
        { payload: { email: 'qa@example.com' }, fields: ['password'] },
        { payload: { password: 'Aa1!aaaaaaaa' }, fields: ['email'] },
      ];
      for (const { payload, fields } of cases) {
        const label = JSON.stringify(payload);

        const response = await api.send('POST', '/sessions', { body: payload });

        expect.soft(response.status(), label).toBe(422);
        expect
          .soft(response.headers()['content-type'], label)
          .toContain('application/problem+json');
        const { errors = {} } = await bodyOf(response, schemas.problem);
        expect.soft(Object.keys(errors), label).toEqual(expect.arrayContaining(fields));
      }
    },
  );

  test(
    'signing out revokes the token that was used, and only that one',
    trace('REQ-API-03', { smoke: true }),
    async ({ onboard, newApi }) => {
      const { user: registered, client } = await onboard();
      const otherSession = await newApi();
      await otherSession.authenticate(registered);

      const signOut = await client.signOut();

      expect(signOut.status()).toBe(204);
      expect((await client.getAccount()).status()).toBe(401);
      expect((await otherSession.getAccount()).status()).toBe(200);
    },
  );

  test(
    'a token works for 15 minutes and is refused after that',
    trace('REQ-API-03'),
    async ({ onboard }) => {
      const { client } = await onboard();
      const token = client.token ?? '';

      // Deployments without the demo helper cannot be made to wait 15 minutes.
      const justBefore = await client.age('access_token', token, TOKEN_LIFETIME_SECONDS - 1);
      test.skip(justBefore.status() === 404, 'this deployment has no /_dev/age helper');
      expect((await client.getAccount()).status(), '899 seconds old').toBe(200);

      await client.age('access_token', token, 2);
      expect((await client.getAccount()).status(), '901 seconds old').toBe(401);
    },
  );
});
