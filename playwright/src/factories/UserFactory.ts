import { faker } from '@faker-js/faker/locale/fr';

import { uniqueEmail, validPassword } from './credentials';

export interface User {
  lastname: string;
  firstname: string;
  email: string;
  password: string;
}

/** Data is generated per test, so tests never collide on unique fields. */
export function user(overrides: Partial<User> = {}): User {
  return {
    lastname: faker.person.lastName(),
    firstname: faker.person.firstName(),
    email: uniqueEmail(),
    password: validPassword(),
    ...overrides,
  };
}
