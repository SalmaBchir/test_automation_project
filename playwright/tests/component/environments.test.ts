import { describe, expect, it } from 'vitest';

import { parseEnvironment } from '../../config/environments';

describe('parseEnvironment', () => {
  it('starts the bundled demo app on port 5300 by default', () => {
    expect(parseEnvironment({})).toEqual({
      baseURL: 'http://127.0.0.1:5300',
      managesApp: true,
      port: 5300,
      python: 'python',
      chromePath: undefined,
      isCI: false,
    });
  });

  it('tests an external deployment when BASE_URL is set, and then does not start the app', () => {
    const environment = parseEnvironment({ BASE_URL: 'https://staging.example.com' });

    expect(environment.baseURL).toBe('https://staging.example.com');
    expect(environment.managesApp).toBe(false);
  });

  it('treats an empty value as unset (GitHub Actions passes undefined variables as "")', () => {
    const environment = parseEnvironment({ BASE_URL: '', DEMO_APP_PORT: '  ', PYTHON: '' });

    expect(environment.managesApp).toBe(true);
    expect(environment.port).toBe(5300);
    expect(environment.python).toBe('python');
  });

  it('reads the port, the interpreter and the Chrome path', () => {
    const environment = parseEnvironment({
      DEMO_APP_PORT: '5400',
      PYTHON: '/venv/bin/python',
      PW_CHROME_PATH: '/usr/bin/google-chrome',
    });

    expect(environment).toMatchObject({
      baseURL: 'http://127.0.0.1:5400',
      port: 5400,
      python: '/venv/bin/python',
      chromePath: '/usr/bin/google-chrome',
    });
  });

  it.each([
    ['true', true],
    ['1', true],
    ['false', false],
  ])('recognises CI=%s as isCI=%s', (value, expected) => {
    expect(parseEnvironment({ CI: value }).isCI).toBe(expected);
  });

  it('rejects an invalid URL with a readable message', () => {
    expect(() => parseEnvironment({ BASE_URL: 'not a url' })).toThrow(/Invalid test environment/);
    expect(() => parseEnvironment({ BASE_URL: 'not a url' })).toThrow(/BASE_URL/);
  });

  it.each(['80', '70000', 'abc', '5300.5'])('rejects the port "%s"', (port) => {
    expect(() => parseEnvironment({ DEMO_APP_PORT: port })).toThrow(/DEMO_APP_PORT/);
  });
});
