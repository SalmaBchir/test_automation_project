import { describe, expect, it } from 'vitest';

import { MIN_PASSWORD_LENGTH, uniqueEmail, validPassword } from '@/factories';

describe('uniqueEmail', () => {
  it('never repeats and stays on the reserved example.com domain', () => {
    const emails = Array.from({ length: 200 }, () => uniqueEmail());

    expect(new Set(emails).size).toBe(emails.length);
    expect(emails.every((email) => email.endsWith('@example.com'))).toBe(true);
  });

  it('starts with the prefix, which makes the data of a test easy to recognise', () => {
    expect(uniqueEmail('company')).toMatch(/^company\.[0-9a-f-]{12}@example\.com$/);
  });
});

describe('validPassword', () => {
  it('meets the policy of the application by default', () => {
    const password = validPassword();

    expect(password.length).toBeGreaterThanOrEqual(MIN_PASSWORD_LENGTH);
    expect(password).toMatch(/[a-z]/);
    expect(password).toMatch(/[A-Z]/);
    expect(password).toMatch(/\d/);
    expect(password).toMatch(/[^a-zA-Z0-9]/);
  });

  it.each([4, 7, 8, 12, 64])('has exactly the requested length of %i characters', (length) => {
    expect(validPassword(length)).toHaveLength(length);
  });
});
