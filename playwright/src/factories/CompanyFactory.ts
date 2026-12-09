import { faker } from '@faker-js/faker/locale/fr';

import { uniqueEmail } from './credentials';

export interface Company {
  name: string;
  email: string;
  siret: string;
}

export function company(overrides: Partial<Company> = {}): Company {
  return {
    name: faker.company.name(),
    email: uniqueEmail('company'),
    siret: faker.string.numeric(14),
    ...overrides,
  };
}
