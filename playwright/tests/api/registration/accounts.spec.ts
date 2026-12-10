import { expect, test } from '@/fixtures';
import { accountPayload, API_PREFIX, bodyOf, schemas, without } from '@/api';
import { user, validPassword } from '@/factories';
import { trace } from '@/utils/traceability';

const REQUIRED_FIELDS = ['lastname', 'firstname', 'email', 'password', 'password_confirmation'];

test.describe('Registering an account through the API', () => {
  test(
    'a valid registration creates the account and says where it is',
    trace('REQ-API-02', { smoke: true }),
    async ({ api }) => {
      const registered = user();

      const response = await api.register(registered);

      expect(response.status()).toBe(201);
      const created = await bodyOf(response, schemas.account);
      expect(created).toMatchObject({
        email: registered.email,
        lastname: registered.lastname,
        firstname: registered.firstname,
        stage: 'registered',
        company: null,
        subscribed: false,
      });
      expect(response.headers()['location']).toBe(`${API_PREFIX}/accounts/${created.id}`);
    },
  );

  test('the answer never contains the password', trace('REQ-API-02'), async ({ api }) => {
    const registered = user();

    const response = await api.register(registered);

    expect(await response.text()).not.toContain(registered.password);
  });

  test(
    'the credentials given at registration open a session',
    trace('REQ-API-02', { smoke: true }),
    async ({ api }) => {
      const registered = user();
      await api.register(registered);

      const response = await api.signIn(registered.email, registered.password);

      expect(response.status()).toBe(201);
    },
  );

  test(
    'a registration missing any required field is refused and the field is named',
    trace('REQ-API-02'),
    async ({ api }) => {
      for (const field of REQUIRED_FIELDS) {
        const response = await api.createAccount(without(accountPayload(user()), field));

        expect.soft(response.status(), field).toBe(422);
        const { errors = {} } = await bodyOf(response, schemas.problem);
        expect.soft(Object.keys(errors), field).toContain(field);
      }
    },
  );

  const invalidData = [
    { name: 'a password of 7 characters', change: { password: 'Aa1!xyz' }, field: 'password' },
    {
      name: 'a password of 129 characters',
      change: { password: validPassword(129) },
      field: 'password',
    },
    {
      name: 'a password confirmation that differs',
      change: { password_confirmation: 'Different1!' },
      field: 'password_confirmation',
    },
    {
      name: 'an address without an at sign',
      change: { email: 'no-at-sign.example.com' },
      field: 'email',
    },
    { name: 'an empty last name', change: { lastname: '' }, field: 'lastname' },
    {
      name: 'a first name of 256 characters',
      change: { firstname: 'a'.repeat(256) },
      field: 'firstname',
    },
  ];
  for (const { name, change, field } of invalidData) {
    test(`${name} is refused on the field "${field}"`, trace('REQ-API-02'), async ({ api }) => {
      // A new password comes with its own confirmation: only the rule under test is broken.
      const confirmation = 'password' in change ? { password_confirmation: change.password } : {};
      const response = await api.createAccount({
        ...accountPayload(user()),
        ...confirmation,
        ...change,
      });

      expect(response.status()).toBe(422);
      expect(Object.keys((await bodyOf(response, schemas.problem)).errors ?? {})).toContain(field);
    });
  }

  test(
    'values of the wrong type are refused, not accepted or crashed on',
    trace('REQ-API-02'),
    async ({ api }) => {
      for (const value of [123, null, true, ['a'], { nested: 'object' }]) {
        const response = await api.createAccount({ ...accountPayload(user()), lastname: value });

        expect.soft(response.status(), `lastname: ${JSON.stringify(value)}`).toBe(422);
      }
    },
  );

  test(
    'an address that is already registered is a conflict and the first account is untouched',
    trace('REQ-API-02'),
    async ({ api }) => {
      const first = user();
      await api.register(first);

      const second = await api.createAccount(accountPayload(user({ email: first.email })));

      expect(second.status()).toBe(409);
      expect(Object.keys((await bodyOf(second, schemas.problem)).errors ?? {})).toContain('email');
      expect((await api.signIn(first.email, first.password)).status()).toBe(201);
    },
  );

  test(
    'names with accents, apostrophes and markup are kept exactly as sent',
    trace('REQ-API-02'),
    async ({ api }) => {
      const registered = user({ lastname: "O'Brien-Hélène", firstname: '<b>Zoë</b> & Co' });
      await api.register(registered);
      await api.authenticate(registered);

      const stored = await bodyOf(await api.getAccount(), schemas.account);

      expect([stored.lastname, stored.firstname]).toEqual([
        registered.lastname,
        registered.firstname,
      ]);
    },
  );
});
