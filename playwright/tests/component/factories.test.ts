import { describe, expect, it } from 'vitest';

import { company, user } from '@/factories';

describe('user', () => {
  it('generates a complete user with a valid unique e-mail address', () => {
    const generated = user();

    expect(generated.lastname).not.toBe('');
    expect(generated.firstname).not.toBe('');
    expect(generated.email).toMatch(/^[^@\s]+@example\.com$/);
    expect(generated.password.length).toBeGreaterThanOrEqual(8);
  });

  it('keeps what a test overrides and generates the rest', () => {
    const generated = user({ email: 'fixed@example.com' });

    expect(generated.email).toBe('fixed@example.com');
    expect(generated.password).not.toBe('');
  });

  it('does not return the same user twice', () => {
    expect(user().email).not.toBe(user().email);
  });
});

describe('company', () => {
  it('generates a SIRET of 14 digits', () => {
    expect(company().siret).toMatch(/^\d{14}$/);
  });

  it('keeps what a test overrides', () => {
    expect(company({ siret: '123' }).siret).toBe('123');
  });
});
