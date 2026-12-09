import { randomUUID } from 'node:crypto';

/** The password policy of the application: at least this many characters. */
export const MIN_PASSWORD_LENGTH = 8;

/** A unique address on the reserved example.com domain: nothing real is ever contacted. */
export function uniqueEmail(prefix = 'qa'): string {
  return `${prefix}.${randomUUID().slice(0, 12)}@example.com`;
}

/** A password that satisfies the policy (length, letters, digit, symbol). */
export function validPassword(length = MIN_PASSWORD_LENGTH + 4): string {
  const missing = Math.max(length - 4, 0);
  let filler = '';
  while (filler.length < missing) {
    filler += randomUUID().replaceAll('-', '');
  }
  return `Aa1!${filler.slice(0, missing)}`;
}
