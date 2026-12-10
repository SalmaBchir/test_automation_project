import { expect, test } from '@/fixtures';
import { bodyOf, schemas } from '@/api';
import { user, validPassword } from '@/factories';
import { trace } from '@/utils/traceability';

const PUBLIC_ENDPOINTS = ['/health', '/offers', '/openapi.json'];
const SECRET_MARKERS = ['scrypt', 'pbkdf2', 'password_hash', '$argon', 'secret'];
const MAX_FAILURES = 5;
const LOCK_SECONDS = 60;
const JSON_HEADERS = { 'Content-Type': 'application/json' };

test.describe('What the API sends back', () => {
  test('every answer forbids sniffing and framing', trace('REQ-API-09'), async ({ api }) => {
    for (const path of PUBLIC_ENDPOINTS) {
      const response = await api.send('GET', path, { authenticated: false });

      expect.soft(response.status(), path).toBe(200);
      const headers = response.headers();
      expect.soft(headers['x-content-type-options'], path).toBe('nosniff');
      expect.soft(headers['x-frame-options'], path).toBe('DENY');
      expect.soft(headers['content-security-policy'], path).toContain('default-src');
    }
  });

  test(
    'private answers are never cached',
    trace('REQ-API-09', { smoke: true }),
    async ({ onboard, api }) => {
      const { user: registered, client } = await onboard();

      const signIn = await api.signIn(registered.email, registered.password);
      const account = await client.getAccount();

      expect(signIn.headers()['cache-control']).toBe('no-store');
      expect(account.headers()['cache-control']).toBe('no-store');
    },
  );

  test(
    'the account holds no secret, and the token is never echoed back',
    trace('REQ-API-09'),
    async ({ onboard }) => {
      const { user: registered, client } = await onboard();

      const response = await client.getAccount();
      const text = await response.text();

      // The strict schema already refuses any extra field; this also looks for secrets by value.
      await bodyOf(response, schemas.account);
      expect(text).not.toContain(registered.password);
      expect(SECRET_MARKERS.filter((marker) => text.toLowerCase().includes(marker))).toEqual([]);
      expect(text).not.toContain(client.token ?? '<no token>');
      expect(JSON.stringify(response.headers())).not.toContain(client.token ?? '<no token>');
    },
  );

  test(
    'the API does not open itself to other sites (CORS)',
    trace('REQ-API-09'),
    async ({ api }) => {
      const origin = { Origin: 'https://evil.example', 'Access-Control-Request-Method': 'GET' };

      const simple = await api.send('GET', '/offers', { headers: origin, authenticated: false });
      const preflight = await api.send('OPTIONS', '/accounts/me', {
        headers: origin,
        authenticated: false,
      });

      expect(simple.headers()['access-control-allow-origin']).toBeUndefined();
      expect(preflight.headers()['access-control-allow-origin']).toBeUndefined();
    },
  );

  test(
    'errors are problem documents that reveal nothing about the server',
    trace('REQ-API-08'),
    async ({ api }) => {
      const cases = [
        { name: 'an unknown route', method: 'GET', path: '/no-such-route', status: 404 },
        { name: 'a wrong method', method: 'PATCH', path: '/accounts/me', status: 405 },
        { name: 'a malformed token', method: 'GET', path: '/accounts/me', status: 401 },
      ];
      for (const { name, method, path, status } of cases) {
        const response = await api.send(method, path, {
          headers: { Authorization: 'Bearer x' },
          authenticated: false,
        });

        expect.soft(response.status(), name).toBe(status);
        expect.soft(response.headers()['content-type'], name).toContain('application/problem+json');
        expect
          .soft(await response.text(), name)
          .not.toMatch(/traceback|werkzeug|flask|python|\.py"/i);
        expect.soft(response.headers()['server'] ?? '', name).not.toMatch(/werkzeug|python/i);
      }
    },
  );
});

test.describe('Malformed requests', () => {
  test('a body that is not JSON is refused (415)', trace('REQ-API-08'), async ({ api }) => {
    for (const path of ['/accounts', '/sessions', '/password-resets']) {
      const response = await api.send('POST', path, {
        raw: '{"email": "qa@example.com"}',
        headers: { 'Content-Type': 'text/plain' },
        authenticated: false,
      });

      expect.soft(response.status(), path).toBe(415);
      expect.soft(response.headers()['content-type'], path).toContain('application/problem+json');
    }
  });

  test(
    'text that is not JSON, or JSON that is not an object, gives 400',
    trace('REQ-API-08'),
    async ({ api }) => {
      const bodies = [
        '',
        '{',
        'not json',
        '{"a": }',
        "{'a': 1}",
        '[]',
        '"text"',
        '42',
        'null',
        'true',
      ];
      for (const raw of bodies) {
        const response = await api.send('POST', '/sessions', {
          raw,
          headers: JSON_HEADERS,
          authenticated: false,
        });

        expect.soft(response.status(), JSON.stringify(raw)).toBe(400);
      }
    },
  );

  test(
    'a body over 16 KiB is refused (413) and a deeply nested one is not a crash',
    trace('REQ-API-08'),
    async ({ api }) => {
      const oversized = JSON.stringify({ email: 'a'.repeat(20_000), password: 'x' });
      const nested = `${'['.repeat(5000)}${']'.repeat(5000)}`;

      const tooLarge = await api.send('POST', '/sessions', {
        raw: oversized,
        headers: JSON_HEADERS,
        authenticated: false,
      });
      const deep = await api.send('POST', '/accounts', {
        raw: nested,
        headers: JSON_HEADERS,
        authenticated: false,
      });

      expect(tooLarge.status()).toBe(413);
      expect(deep.status()).toBe(400);
    },
  );
});

test.describe('Brute force', () => {
  test(
    'the sixth sign-in is throttled, even with the right password',
    trace('REQ-API-07', { smoke: true }),
    async ({ onboard, api }) => {
      const { user: registered } = await onboard();
      for (let attempt = 1; attempt <= MAX_FAILURES; attempt += 1) {
        const refused = await api.signIn(registered.email, validPassword());
        expect(refused.status(), `failure ${String(attempt)}`).toBe(401);
      }

      const throttled = await api.signIn(registered.email, registered.password);

      expect(throttled.status()).toBe(429);
      const retryAfter = Number(throttled.headers()['retry-after']);
      expect(retryAfter).toBeGreaterThanOrEqual(1);
      expect(retryAfter).toBeLessThanOrEqual(LOCK_SECONDS);
      expect(await bodyOf(throttled, schemas.problem)).toMatchObject({ status: 429 });
    },
  );

  test(
    'the lock concerns one address only, unknown addresses included',
    trace('REQ-API-07'),
    async ({ onboard, api }) => {
      const { user: locked } = await onboard();
      const { user: bystander } = await onboard();
      const ghost = user().email;
      const statuses: number[] = [];
      for (let attempt = 0; attempt <= MAX_FAILURES; attempt += 1) {
        statuses.push((await api.signIn(ghost, validPassword())).status());
        await api.signIn(locked.email, validPassword());
      }

      expect(statuses).toEqual([...Array<number>(MAX_FAILURES).fill(401), 429]);
      expect((await api.signIn(bystander.email, bystander.password)).status()).toBe(201);
    },
  );
});
