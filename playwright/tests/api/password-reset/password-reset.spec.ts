import { expect, test } from '@/fixtures';
import { bodyOf, schemas } from '@/api';
import { user, validPassword } from '@/factories';
import { trace } from '@/utils/traceability';

test.describe('Resetting a password through the API', () => {
  test(
    'a known and an unknown address get exactly the same answer',
    trace('REQ-API-06', { smoke: true }),
    async ({ onboard, api }) => {
      const { user: registered } = await onboard();

      const known = await api.requestPasswordReset(registered.email);
      const unknown = await api.requestPasswordReset(user().email);

      expect(known.status()).toBe(202);
      expect(unknown.status()).toBe(202);
      // The body and the status are the same, so the answer cannot be used to list accounts.
      expect(await bodyOf(known, schemas.accepted)).toEqual(
        await bodyOf(unknown, schemas.accepted),
      );
    },
  );

  test(
    'a missing or malformed address is refused with the field named',
    trace('REQ-API-06'),
    async ({ api }) => {
      for (const payload of [{}, { email: '' }, { email: 'not-an-address' }]) {
        const response = await api.send('POST', '/password-resets', { body: payload });

        expect(response.status(), JSON.stringify(payload)).toBe(422);
        expect(Object.keys((await bodyOf(response, schemas.problem)).errors ?? {})).toContain(
          'email',
        );
      }
    },
  );

  test(
    'the link lets the user choose a new password, which replaces the old one',
    trace('REQ-API-06', { smoke: true }),
    async ({ onboard, api }) => {
      const { user: registered } = await onboard();
      const newPassword = validPassword();
      await api.requestPasswordReset(registered.email);
      const resetToken = await api.resetTokenSentTo(registered.email);

      const reset = await api.resetPassword(resetToken, newPassword, newPassword);

      expect(reset.status()).toBe(204);
      expect((await api.signIn(registered.email, newPassword)).status()).toBe(201);
      expect((await api.signIn(registered.email, registered.password)).status()).toBe(401);
    },
  );

  test('the link works once', trace('REQ-API-06'), async ({ onboard, api }) => {
    const { user: registered } = await onboard();
    const newPassword = validPassword();
    await api.requestPasswordReset(registered.email);
    const resetToken = await api.resetTokenSentTo(registered.email);
    await api.resetPassword(resetToken, newPassword, newPassword);

    const second = await api.resetPassword(resetToken, validPassword(), validPassword());

    expect(second.status()).toBe(404);
    expect(await bodyOf(second, schemas.problem)).toMatchObject({ status: 404 });
  });

  test(
    'a refused new password does not use the link up',
    trace('REQ-API-06'),
    async ({ onboard, api }) => {
      const { user: registered } = await onboard();
      await api.requestPasswordReset(registered.email);
      const resetToken = await api.resetTokenSentTo(registered.email);

      const refused = await api.resetPassword(resetToken, 'Aa1!xyz', 'Aa1!xyz');
      const chosen = validPassword();
      const accepted = await api.resetPassword(resetToken, chosen, chosen);

      expect(refused.status()).toBe(422);
      expect(Object.keys((await bodyOf(refused, schemas.problem)).errors ?? {})).toContain(
        'password',
      );
      expect(accepted.status()).toBe(204);
    },
  );

  test('a link that was never issued is refused', trace('REQ-API-06'), async ({ api }) => {
    const response = await api.resetPassword('0'.repeat(40), validPassword(), validPassword());

    expect(response.status()).toBe(404);
  });

  test(
    'resetting the password signs out the sessions in progress',
    trace('REQ-API-06'),
    async ({ onboard, api }) => {
      const { user: registered, client } = await onboard();
      const newPassword = validPassword();
      await api.requestPasswordReset(registered.email);
      const resetToken = await api.resetTokenSentTo(registered.email);
      expect((await client.getAccount()).status()).toBe(200);

      await api.resetPassword(resetToken, newPassword, newPassword);

      expect((await client.getAccount()).status()).toBe(401);
    },
  );
});
