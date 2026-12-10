import { expect, test } from '@/fixtures';
import { AccountStage } from '@/api/AppClient';
import { bodyOf, schemas, without } from '@/api';
import { company, user } from '@/factories';
import { trace } from '@/utils/traceability';

const TRIAL = 1;
const PAID_OFFERS = [2, 3, 4];

test.describe('Offers', () => {
  test(
    'the four offers are public and only the trial is free',
    trace('REQ-API-05'),
    async ({ api }) => {
      const response = await api.offers();

      expect(response.status()).toBe(200);
      const { offers } = await bodyOf(response, schemas.offerList);
      expect(offers.map(({ id }) => id)).toEqual([TRIAL, ...PAID_OFFERS]);
      expect(offers.filter(({ free }) => free).map(({ id }) => id)).toEqual([TRIAL]);
    },
  );
});

test.describe('Company and subscription through the API', () => {
  test(
    'the whole onboarding moves the account from step to step',
    trace('REQ-API-05', { smoke: true }),
    async ({ onboard }) => {
      const { client } = await onboard();
      const registered = company();

      const created = await client.createCompany(registered);
      expect(created.status()).toBe(201);
      expect(await bodyOf(created, schemas.company)).toEqual(registered);
      expect(await bodyOf(await client.getAccount(), schemas.account)).toMatchObject({
        stage: 'company_registered',
        company: registered,
      });

      const trial = await client.chooseOffer(TRIAL);
      expect(trial.status()).toBe(200);
      expect(await bodyOf(trial, schemas.subscription)).toEqual({
        offer: { id: TRIAL, name: 'Essai' },
        status: 'active',
      });
      expect(await bodyOf(await client.getAccount(), schemas.account)).toMatchObject({
        stage: 'subscribed',
        subscribed: true,
      });
    },
  );

  test(
    'a paid offer sends the customer to the payment page without subscribing',
    trace('REQ-API-05'),
    async ({ onboard }) => {
      const { client } = await onboard(AccountStage.CompanyCreated);

      for (const offerId of PAID_OFFERS) {
        const label = `offer ${String(offerId)}`;

        const response = await client.chooseOffer(offerId);

        expect.soft(response.status(), label).toBe(200);
        const chosen = await bodyOf(response, schemas.subscription);
        expect.soft(chosen.status, label).toBe('payment_required');
        expect.soft(chosen.checkout_url, label).toMatch(/^https:\/\/checkout\.stripe\.com\//);
      }
      expect(await bodyOf(await client.getAccount(), schemas.account)).toMatchObject({
        subscribed: false,
      });
    },
  );

  test(
    'an offer cannot be chosen before the company exists',
    trace('REQ-API-05'),
    async ({ onboard }) => {
      const { client } = await onboard();

      const response = await client.chooseOffer(TRIAL);

      expect(response.status()).toBe(409);
      expect(await bodyOf(response, schemas.problem)).toMatchObject({ status: 409 });
    },
  );

  test('only the integers 1 to 4 are offers', trace('REQ-API-05'), async ({ onboard }) => {
    const { client } = await onboard(AccountStage.CompanyCreated);

    for (const offerId of [0, 5, -1, '1', 1.5, true, null, [1]]) {
      const label = JSON.stringify(offerId);

      const response = await client.chooseOffer(offerId);

      expect.soft(response.status(), label).toBe(422);
      const { errors = {} } = await bodyOf(response, schemas.problem);
      expect.soft(Object.keys(errors), label).toContain('offer_id');
    }
  });

  test(
    'a company missing any required field is refused and the field is named',
    trace('REQ-API-05'),
    async ({ onboard }) => {
      const { client } = await onboard();

      for (const field of ['name', 'email', 'siret']) {
        const response = await client.createCompany(without({ ...company() }, field));

        expect.soft(response.status(), field).toBe(422);
        const { errors = {} } = await bodyOf(response, schemas.problem);
        expect.soft(Object.keys(errors), field).toContain(field);
      }
    },
  );

  test('an account has one company only', trace('REQ-API-05'), async ({ onboard }) => {
    const { client } = await onboard(AccountStage.CompanyCreated);

    expect((await client.createCompany(company())).status()).toBe(409);
  });

  test(
    'a company address can belong to one company only',
    trace('REQ-API-05'),
    async ({ onboard }) => {
      const { company: first } = await onboard(AccountStage.CompanyCreated);
      const { client: other } = await onboard();

      const response = await other.createCompany(company({ email: first?.email ?? '' }));

      expect(response.status()).toBe(409);
    },
  );

  test(
    'deleting an account ends its sessions and frees its address',
    trace('REQ-API-05'),
    async ({ onboard, api }) => {
      const { user: registered, client } = await onboard();

      const deleted = await client.deleteAccount();

      expect(deleted.status()).toBe(204);
      expect((await client.getAccount()).status()).toBe(401);
      expect((await api.signIn(registered.email, registered.password)).status()).toBe(401);
      expect((await api.register(user({ email: registered.email }))).status()).toBe(201);
    },
  );
});
