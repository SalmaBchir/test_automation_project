import { z } from 'zod';

import { expect, test } from '@/fixtures';
import { bodyOf, schemas } from '@/api';
import { trace } from '@/utils/traceability';

const openApiDocument = z.looseObject({
  openapi: z.string(),
  info: z.looseObject({ title: z.string(), version: z.string() }),
  paths: z.record(z.string(), z.record(z.string(), z.unknown())),
  components: z.looseObject({
    schemas: z.record(z.string(), z.looseObject({ properties: z.record(z.string(), z.unknown()) })),
  }),
});

test.describe('The published contract', () => {
  test('the API is alive and says so', trace('REQ-API-01', { smoke: true }), async ({ api }) => {
    const response = await api.health();

    expect(response.status()).toBe(200);
    expect(await bodyOf(response, schemas.health)).toEqual({ status: 'ok' });
  });

  test(
    'an OpenAPI 3.1 document describes every operation',
    trace('REQ-API-01'),
    async ({ api }) => {
      const response = await api.send('GET', '/openapi.json', { authenticated: false });

      expect(response.status()).toBe(200);
      const document = await bodyOf(response, openApiDocument);
      expect(document.openapi).toMatch(/^3\.1\./);
      const operations = Object.entries(document.paths).flatMap(([path, methods]) =>
        Object.keys(methods).map((method) => `${method.toUpperCase()} ${path}`),
      );
      expect(operations).toEqual(
        expect.arrayContaining([
          'POST /accounts',
          'POST /sessions',
          'GET /accounts/{account_id}',
          'POST /accounts/{account_id}/company',
          'PUT /accounts/{account_id}/subscription',
          'POST /password-resets',
          'PUT /password-resets/{token}',
        ]),
      );
    },
  );

  test(
    'what these tests expect of a response is what the document promises',
    trace('REQ-API-01'),
    async ({ api }) => {
      const document = await bodyOf(
        await api.send('GET', '/openapi.json', { authenticated: false }),
        openApiDocument,
      );
      const published = (name: string): string[] =>
        Object.keys(document.components.schemas[name]?.properties ?? {}).sort();
      const expected: Record<string, string[]> = {
        Account: Object.keys(schemas.account.shape),
        Company: Object.keys(schemas.company.shape),
        Token: Object.keys(schemas.token.shape),
        Subscription: Object.keys(schemas.subscription.shape),
      };

      // A field added to or removed from the document without these schemas, or the reverse,
      // is a change of contract that someone must acknowledge.
      for (const [name, fields] of Object.entries(expected)) {
        expect.soft(published(name), name).toEqual([...fields].sort());
      }
    },
  );
});
