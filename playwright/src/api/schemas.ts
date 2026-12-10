import type { APIResponse } from '@playwright/test';
import { z } from 'zod';

/**
 * What a client of the API relies on, written as Zod schemas.
 *
 * This is the consumer's view of the contract (what a front end or a partner needs), kept next to
 * the tests and independent of the Python suite, which validates every response against the
 * OpenAPI document itself. `strictObject` makes an unexpected field a failure: that is how a
 * leaked password hash or a mass-assigned field is caught by the schema alone, without a
 * dedicated assertion.
 */
export const STAGES = ['registered', 'company_registered', 'subscribed'] as const;

export const company = z.strictObject({
  name: z.string().min(1).max(255),
  email: z.string().min(1).max(255),
  siret: z.string().min(1).max(255),
});

export const account = z.strictObject({
  id: z.string().min(16),
  email: z.email(),
  lastname: z.string().max(255),
  firstname: z.string().max(255),
  company: company.nullable(),
  subscribed: z.boolean(),
  stage: z.enum(STAGES),
});

export const token = z.strictObject({
  access_token: z.string().min(32),
  token_type: z.literal('Bearer'),
  expires_in: z.int().positive(),
  account_id: z.string().min(16),
});

export const offerList = z.strictObject({
  offers: z
    .array(z.strictObject({ id: z.int(), name: z.string().min(1), free: z.boolean() }))
    .min(1),
});

export const subscription = z.strictObject({
  offer: z.strictObject({ id: z.int(), name: z.string().min(1) }),
  status: z.enum(['active', 'payment_required']),
  checkout_url: z.url().optional(),
});

export const health = z.strictObject({ status: z.literal('ok') });

export const accepted = z.strictObject({ message: z.string().min(1) });

/** RFC 9457 problem details; `errors` names each refused field (validation failures only). */
export const problem = z.looseObject({
  type: z.string(),
  title: z.string().min(1),
  status: z.int(),
  detail: z.string().optional(),
  errors: z.record(z.string(), z.string()).optional(),
});

/**
 * The body of `response` as `schema` describes it. A mismatch fails the test with every
 * offending field listed, instead of a bare "expected true, received false".
 */
export async function bodyOf<S extends z.ZodType>(
  response: APIResponse,
  schema: S,
): Promise<z.infer<S>> {
  const url = new URL(response.url());
  const origin = `${String(response.status())} ${url.pathname}`;
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new Error(`${origin}: the body is not JSON:\n${await response.text()}`);
  }
  const parsed = schema.safeParse(body);
  if (!parsed.success) {
    throw new Error(`${origin}: the body breaks the contract:\n${z.prettifyError(parsed.error)}`);
  }
  return parsed.data;
}
