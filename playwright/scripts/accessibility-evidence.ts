/**
 * Evidence collector of the manual accessibility campaign (docs/accessibility).
 *
 * It does not judge anything. It opens the five audited pages in a real Chrome, presses real keys
 * (Tab, Shift+Tab, Enter, Space, Escape), narrows the window to the sizes of a 200 % and a 400 %
 * zoom, measures what the browser computes (focus outline, colours, sizes, accessible names) and
 * writes what it saw as screenshots and JSON under docs/accessibility/evidence/<ACCESS-id>/.
 * The verdicts (PASS / FAIL ...) are written by the tester in docs/accessibility/execution-results.md,
 * from these observations. An axe-core run on the same pages is saved apart, to compare the two.
 *
 *     npm run accessibility-evidence            (starts the bundled demo app itself)
 *     BASE_URL=http://127.0.0.1:5000 npm run accessibility-evidence
 *
 * Nothing here replaces a check with a screen reader: those test cases stay NOT TESTED until a
 * person runs them (the accessibility tree saved for them is what to compare the speech with).
 */
import { type ChildProcess, spawn } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import AxeBuilder from '@axe-core/playwright';
import { type Browser, type BrowserContext, chromium, type Page, request } from '@playwright/test';

import { AccountStage, AppClient, type Onboarded } from '../src/api/AppClient';

// ---------------------------------------------------------------------------------------------
// What the in-page toolkit reports
// ---------------------------------------------------------------------------------------------

interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

interface ElementInfo {
  tag: string;
  type: string | null;
  testid: string | null;
  /** Label, aria-label or text as a quick reference; the real accessible names come from the tree. */
  label: string;
  box: Box;
}

interface FocusStyle {
  outlineStyle: string;
  outlineWidth: string;
  outlineColor: string;
  outlineOffset: string;
  boxShadow: string;
}

interface TextContrast {
  text: string;
  element: string;
  foreground: string;
  background: string;
  ratio: number;
  fontSizePx: number;
  large: boolean;
  required: number;
  passes: boolean;
}

interface BoundaryContrast {
  element: string;
  kind: string;
  boundary: string;
  against: string;
  ratio: number | null;
}

interface LayoutReport {
  viewport: { width: number; height: number };
  horizontalScroll: boolean;
  scrollWidth: number;
  clientWidth: number;
  outsideViewport: string[];
  overlappingControls: string[];
  clippedText: string[];
}

interface FieldReport {
  tag: string;
  type: string | null;
  testid: string | null;
  name: string | null;
  autocomplete: string | null;
  required: boolean;
  ariaRequired: string | null;
  ariaInvalid: string | null;
  ariaDescribedby: string | null;
  labelText: string | null;
  placeholder: string | null;
}

interface StructureReport {
  title: string;
  lang: string | null;
  headings: { level: number; text: string }[];
  landmarks: { main: number; header: number; footer: number; nav: number; navLabelled: number };
  skipLinks: string[];
  forms: number;
  formsWithName: number;
  novalidate: number;
}

interface MessageReport {
  text: string;
  tag: string;
  role: string | null;
  ariaLive: string | null;
  className: string;
  testid: string | null;
  foreground: string;
  background: string;
  ratio: number;
  /** The control the message sits next to, when it follows one. */
  previousControl: string | null;
}

interface TargetReport {
  element: string;
  width: number;
  height: number;
  /** A link inside a sentence: exempt from the minimum size. */
  inline: boolean;
  undersized: boolean;
  /** For an undersized target: no other target within a 24 px circle centred on it. */
  spacingExceptionMet: boolean | null;
  nearTo: string[];
}

interface Toolkit {
  focusables: () => HTMLElement[];
  describe: (element: Element) => ElementInfo;
  activeIndex: () => number;
  focusStyle: (element: Element) => FocusStyle;
  textContrast: () => TextContrast[];
  boundaryContrast: () => BoundaryContrast[];
  layout: () => LayoutReport;
  fields: () => FieldReport[];
  structure: () => StructureReport;
  messages: () => MessageReport[];
  targets: () => TargetReport[];
  linkDecoration: () => { text: string; underline: boolean; insideText: boolean }[];
}

declare global {
  interface Window {
    a11y: Toolkit;
  }
}

/** Installed in every page before its scripts run. It must stay self-contained (it is serialised). */
function installToolkit(): void {
  type Rgba = [number, number, number, number];

  const parse = (value: string): Rgba => {
    const match = /rgba?\(([^)]+)\)/.exec(value);
    const parts = (match?.[1] ?? '0,0,0,0')
      .split(/[ ,/]+/)
      .filter(Boolean)
      .map(Number);
    return [parts[0] ?? 0, parts[1] ?? 0, parts[2] ?? 0, parts[3] ?? 1];
  };
  const blend = (top: Rgba, bottom: Rgba): Rgba => {
    const alpha = top[3] + bottom[3] * (1 - top[3]);
    if (alpha === 0) return [0, 0, 0, 0];
    const mix = (index: 0 | 1 | 2): number =>
      (top[index] * top[3] + bottom[index] * bottom[3] * (1 - top[3])) / alpha;
    return [mix(0), mix(1), mix(2), alpha];
  };
  const channel = (value: number): number => {
    const scaled = value / 255;
    return scaled <= 0.03928 ? scaled / 12.92 : Math.pow((scaled + 0.055) / 1.055, 2.4);
  };
  const luminance = (color: Rgba): number =>
    0.2126 * channel(color[0]) + 0.7152 * channel(color[1]) + 0.0722 * channel(color[2]);
  const ratioOf = (first: Rgba, second: Rgba): number => {
    const [light, dark] = [luminance(first), luminance(second)].sort((a, b) => b - a);
    return ((light ?? 0) + 0.05) / ((dark ?? 0) + 0.05);
  };
  const round = (value: number): number => Math.round(value * 100) / 100;
  const css = (color: Rgba): string =>
    `rgb(${String(Math.round(color[0]))}, ${String(Math.round(color[1]))}, ${String(Math.round(color[2]))})`;

  /** What is painted behind an element: its own and its ancestors' backgrounds, over white. */
  const backgroundOf = (element: Element): Rgba => {
    const layers: Rgba[] = [];
    for (let node: Element | null = element; node; node = node.parentElement) {
      const color = parse(getComputedStyle(node).backgroundColor);
      if (color[3] > 0) layers.push(color);
      if (color[3] === 1) break;
    }
    return layers.reduceRight<Rgba>((below, layer) => blend(layer, below), [255, 255, 255, 1]);
  };

  const visible = (element: Element): boolean => {
    const style = getComputedStyle(element);
    return (
      style.display !== 'none' &&
      style.visibility !== 'hidden' &&
      element.getClientRects().length > 0
    );
  };
  const named = (element: Element): string => {
    const testid = element.getAttribute('data-testid');
    const id = element.getAttribute('id');
    return `${element.tagName.toLowerCase()}${testid ? `[${testid}]` : id ? `#${id}` : ''}`;
  };
  const labelOf = (element: Element): string => {
    const own = element.getAttribute('aria-label');
    if (own) return own;
    const labels = (element as HTMLInputElement).labels;
    const first = labels?.[0];
    if (first) return first.textContent.replace(/\s+/g, ' ').trim();
    return element.textContent.replace(/\s+/g, ' ').trim();
  };
  const boxOf = (element: Element): Box => {
    const rect = element.getBoundingClientRect();
    return {
      x: round(rect.x),
      y: round(rect.y),
      width: round(rect.width),
      height: round(rect.height),
    };
  };

  /** A link in the middle of a sentence: the text around it is part of the same paragraph. */
  const insideSentence = (link: Element): boolean =>
    [...(link.parentElement?.childNodes ?? [])].some(
      (node) => node.nodeType === Node.TEXT_NODE && (node.textContent ?? '').trim() !== '',
    );

  const focusables = (): HTMLElement[] =>
    [
      ...document.querySelectorAll<HTMLElement>(
        'a[href], button, input:not([type=hidden]), select, textarea, [tabindex]',
      ),
    ].filter(
      (element) =>
        visible(element) &&
        !(element as HTMLInputElement).disabled &&
        element.getAttribute('tabindex') !== '-1',
    );

  const textElements = (): HTMLElement[] =>
    [...document.body.querySelectorAll<HTMLElement>('*')].filter(
      (element) =>
        visible(element) &&
        ![...element.childNodes].every((node) => node.nodeType !== Node.TEXT_NODE) &&
        [...element.childNodes].some(
          (node) => node.nodeType === Node.TEXT_NODE && (node.textContent ?? '').trim() !== '',
        ),
    );

  const interactive = (): HTMLElement[] => focusables();

  window.a11y = {
    focusables,
    describe: (element) => {
      const input = element as HTMLInputElement;
      return {
        tag: element.tagName.toLowerCase(),
        type: input.type || null,
        testid: element.getAttribute('data-testid'),
        label: labelOf(element),
        box: boxOf(element),
      };
    },
    activeIndex: () =>
      document.activeElement instanceof HTMLElement
        ? focusables().indexOf(document.activeElement)
        : -1,
    focusStyle: (element) => {
      const style = getComputedStyle(element);
      return {
        outlineStyle: style.outlineStyle,
        outlineWidth: style.outlineWidth,
        outlineColor: style.outlineColor,
        outlineOffset: style.outlineOffset,
        boxShadow: style.boxShadow,
      };
    },
    textContrast: () =>
      textElements().map((element) => {
        const style = getComputedStyle(element);
        const background = backgroundOf(element);
        const foreground = blend(parse(style.color), background);
        const size = Number.parseFloat(style.fontSize);
        const bold = Number.parseInt(style.fontWeight, 10) >= 700;
        const large = size >= 24 || (size >= 18.66 && bold);
        const ratio = ratioOf(foreground, background);
        const required = large ? 3 : 4.5;
        const own = [...element.childNodes]
          .filter((node) => node.nodeType === Node.TEXT_NODE)
          .map((node) => node.textContent ?? '')
          .join(' ')
          .replace(/\s+/g, ' ')
          .trim();
        return {
          text: own.slice(0, 60),
          element: named(element),
          foreground: css(foreground),
          background: css(background),
          ratio: round(ratio),
          fontSizePx: round(size),
          large,
          required,
          passes: ratio >= required,
        };
      }),
    boundaryContrast: () =>
      interactive()
        .filter((element) => !(element instanceof HTMLAnchorElement))
        .map((element) => {
          const style = getComputedStyle(element);
          const around = backgroundOf(element.parentElement ?? element);
          const border = parse(style.borderTopColor);
          const hasBorder =
            style.borderTopStyle !== 'none' && Number.parseFloat(style.borderTopWidth) > 0;
          const fill = parse(style.backgroundColor);
          const fillOpaque = fill[3] > 0;
          const against = css(around);
          if (hasBorder) {
            return {
              element: named(element),
              kind: element.tagName.toLowerCase(),
              boundary: `${style.borderTopWidth} ${style.borderTopStyle} ${css(border)}`,
              against,
              ratio: round(ratioOf(blend(border, around), around)),
            };
          }
          return {
            element: named(element),
            kind: element.tagName.toLowerCase(),
            boundary: fillOpaque ? `fill ${css(fill)}` : 'none',
            against,
            ratio: fillOpaque ? round(ratioOf(blend(fill, around), around)) : null,
          };
        }),
    layout: () => {
      const width = document.documentElement.clientWidth;
      const controls = interactive();
      const boxes = controls.map((element) => ({ element, rect: element.getBoundingClientRect() }));
      const overlapping: string[] = [];
      boxes.forEach((first, index) => {
        boxes.slice(index + 1).forEach((second) => {
          const a = first.rect;
          const b = second.rect;
          const overlap =
            Math.min(a.right, b.right) > Math.max(a.left, b.left) + 1 &&
            Math.min(a.bottom, b.bottom) > Math.max(a.top, b.top) + 1;
          if (overlap) overlapping.push(`${named(first.element)} / ${named(second.element)}`);
        });
      });
      return {
        viewport: { width: window.innerWidth, height: window.innerHeight },
        horizontalScroll: document.documentElement.scrollWidth > width,
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: width,
        outsideViewport: boxes
          .filter(({ rect }) => rect.left < -1 || rect.right > width + 1)
          .map(({ element }) => named(element)),
        overlappingControls: overlapping,
        clippedText: textElements()
          .filter((element) => {
            const style = getComputedStyle(element);
            return (
              (style.overflow !== 'visible' || style.overflowX !== 'visible') &&
              (element.scrollWidth > element.clientWidth + 1 ||
                element.scrollHeight > element.clientHeight + 1)
            );
          })
          .map(named),
      };
    },
    fields: () =>
      [...document.querySelectorAll<HTMLElement>('input:not([type=hidden]), select, textarea')]
        .filter(visible)
        .map((element) => {
          const input = element as HTMLInputElement;
          return {
            tag: element.tagName.toLowerCase(),
            type: input.type || null,
            testid: element.getAttribute('data-testid'),
            name: element.getAttribute('name'),
            autocomplete: element.getAttribute('autocomplete'),
            required: input.required,
            ariaRequired: element.getAttribute('aria-required'),
            ariaInvalid: element.getAttribute('aria-invalid'),
            ariaDescribedby: element.getAttribute('aria-describedby'),
            labelText: input.labels?.[0]
              ? input.labels[0].textContent.replace(/\s+/g, ' ').trim()
              : null,
            placeholder: element.getAttribute('placeholder'),
          };
        }),
    structure: () => {
      const forms = [...document.querySelectorAll('form')];
      const navs = [...document.querySelectorAll('nav, [role=navigation]')];
      return {
        title: document.title,
        lang: document.documentElement.getAttribute('lang'),
        headings: [...document.querySelectorAll('h1, h2, h3, h4, h5, h6, [role=heading]')]
          .filter(visible)
          .map((heading) => ({
            level: Number(heading.tagName.slice(1)) || Number(heading.getAttribute('aria-level')),
            text: heading.textContent.replace(/\s+/g, ' ').trim(),
          })),
        landmarks: {
          main: document.querySelectorAll('main, [role=main]').length,
          header: document.querySelectorAll('header, [role=banner]').length,
          footer: document.querySelectorAll('footer, [role=contentinfo]').length,
          nav: navs.length,
          navLabelled: navs.filter(
            (nav) => nav.hasAttribute('aria-label') || nav.hasAttribute('aria-labelledby'),
          ).length,
        },
        skipLinks: [...document.querySelectorAll<HTMLAnchorElement>('a[href^="#"]')].map(
          (link) => `${link.textContent.trim()} -> ${link.getAttribute('href') ?? ''}`,
        ),
        forms: forms.length,
        formsWithName: forms.filter(
          (form) => form.hasAttribute('aria-label') || form.hasAttribute('aria-labelledby'),
        ).length,
        novalidate: forms.filter((form) => form.noValidate).length,
      };
    },
    messages: () =>
      [
        ...document.querySelectorAll<HTMLElement>(
          '[role=alert], [role=status], [aria-live], .alert, .invalid-feedback',
        ),
      ]
        .filter(visible)
        .map((element) => {
          const style = getComputedStyle(element);
          const background = backgroundOf(element);
          const foreground = blend(parse(style.color), background);
          let previous: Element | null = element.previousElementSibling;
          while (previous && !previous.matches('input, select, textarea, label')) {
            previous = previous.previousElementSibling;
          }
          return {
            text: element.textContent.replace(/\s+/g, ' ').trim(),
            tag: element.tagName.toLowerCase(),
            role: element.getAttribute('role'),
            ariaLive: element.getAttribute('aria-live'),
            className: element.className,
            testid: element.getAttribute('data-testid'),
            foreground: css(foreground),
            background: css(background),
            ratio: round(ratioOf(foreground, background)),
            previousControl: previous ? named(previous) : null,
          };
        }),
    targets: () => {
      const items = interactive().map((element) => {
        const rect = element.getBoundingClientRect();
        const inline =
          element instanceof HTMLAnchorElement &&
          getComputedStyle(element).display === 'inline' &&
          insideSentence(element);
        return { element, rect, inline };
      });
      const small = (rect: DOMRect): boolean => rect.width < 24 || rect.height < 24;
      const centre = (rect: DOMRect): { x: number; y: number } => ({
        x: rect.left + rect.width / 2,
        y: rect.top + rect.height / 2,
      });
      return items.map((item, index) => {
        const undersized = small(item.rect);
        const middle = centre(item.rect);
        // WCAG 2.5.8 spacing exception: a 24 px circle centred on the target must not touch
        // another target (its box, or its own circle when that one is undersized too).
        const nearTo = items
          .filter((other, otherIndex) => {
            if (otherIndex === index) return false;
            if (small(other.rect)) {
              const otherMiddle = centre(other.rect);
              return Math.hypot(middle.x - otherMiddle.x, middle.y - otherMiddle.y) < 24;
            }
            const nearestX = Math.max(other.rect.left, Math.min(middle.x, other.rect.right));
            const nearestY = Math.max(other.rect.top, Math.min(middle.y, other.rect.bottom));
            return Math.hypot(middle.x - nearestX, middle.y - nearestY) < 12;
          })
          .map((other) => named(other.element));
        return {
          element: named(item.element),
          width: round(item.rect.width),
          height: round(item.rect.height),
          inline: item.inline,
          undersized,
          spacingExceptionMet: undersized ? nearTo.length === 0 : null,
          nearTo,
        };
      });
    },
    linkDecoration: () =>
      [...document.querySelectorAll<HTMLAnchorElement>('a[href]')].filter(visible).map((link) => ({
        text: link.textContent.trim(),
        underline: getComputedStyle(link).textDecorationLine.includes('underline'),
        insideText: insideSentence(link),
      })),
  };
}

// ---------------------------------------------------------------------------------------------
// Pages in the scope of the campaign (docs/accessibility/audit-scope.md)
// ---------------------------------------------------------------------------------------------

interface AuditedPage {
  id: string;
  label: string;
  path: string;
  stage: AccountStage;
}

const PAGES: AuditedPage[] = [
  { id: 'login', label: 'Login', path: '/login', stage: AccountStage.Anonymous },
  {
    id: 'registration',
    label: 'Registration, step 1 (account)',
    path: '/register',
    stage: AccountStage.Anonymous,
  },
  {
    id: 'registration-company',
    label: 'Registration, step 2 (company)',
    path: '/register/company',
    stage: AccountStage.Registered,
  },
  {
    id: 'forgot-password',
    label: 'Forgotten password',
    path: '/forgot-password',
    stage: AccountStage.Anonymous,
  },
  { id: 'dashboard', label: 'Dashboard', path: '/dashboard', stage: AccountStage.Subscribed },
  {
    id: 'subscription',
    label: 'Subscription',
    path: '/change-forfait',
    stage: AccountStage.CompanyCreated,
  },
];

function pageById(id: string): AuditedPage {
  const found = PAGES.find((candidate) => candidate.id === id);
  if (!found) throw new Error(`Unknown audited page: ${id}`);
  return found;
}

const PORT = process.env['A11Y_PORT'] ?? '5320';
const BASE_URL = process.env['BASE_URL'] ?? `http://127.0.0.1:${PORT}`;
const EVIDENCE = path.resolve('..', 'docs', 'accessibility', 'evidence');

const OBSERVATIONS: Record<string, unknown> = {};

function record(id: string, observation: unknown): void {
  OBSERVATIONS[id] = observation;
  const folder = path.join(EVIDENCE, id);
  mkdirSync(folder, { recursive: true });
  writeFileSync(
    path.join(folder, 'observations.json'),
    `${JSON.stringify(observation, null, 2)}\n`,
  );
}

function save(id: string, name: string, content: string): void {
  const folder = path.join(EVIDENCE, id);
  mkdirSync(folder, { recursive: true });
  writeFileSync(path.join(folder, name), content);
}

async function shot(page: Page, id: string, name: string, clip?: Box): Promise<void> {
  const folder = path.join(EVIDENCE, id);
  mkdirSync(folder, { recursive: true });
  await page.screenshot({
    path: path.join(folder, `${name}.png`),
    ...(clip ? { clip } : { fullPage: true }),
  });
}

/** The area around a control (with a margin) so a focus ring is visible on the picture. */
function around(box: Box, margin = 14): Box {
  return {
    x: Math.max(0, box.x - margin),
    y: Math.max(0, box.y - margin),
    width: box.width + 2 * margin,
    height: box.height + 2 * margin,
  };
}

// ---------------------------------------------------------------------------------------------
// Browser plumbing
// ---------------------------------------------------------------------------------------------

async function startApp(): Promise<ChildProcess | undefined> {
  if (process.env['BASE_URL']) return undefined;
  const child = spawn(process.env['PYTHON'] ?? 'python', ['-m', 'demo_app', '--port', PORT], {
    cwd: path.resolve('..'),
    stdio: 'ignore',
  });
  for (let attempt = 0; attempt < 60; attempt += 1) {
    try {
      if ((await fetch(`${BASE_URL}/login`)).ok) return child;
    } catch {
      // not listening yet
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  child.kill();
  throw new Error('The demo application did not start');
}

interface Session {
  context: BrowserContext;
  page: Page;
  onboarded: Onboarded;
}

/** A browser context signed in at the given stage (an account created through HTTP). */
async function openSession(browser: Browser, stage: AccountStage): Promise<Session> {
  const http = await request.newContext({ baseURL: BASE_URL });
  const client = new AppClient(http);
  const onboarded = await client.advanceTo(stage);
  const context = await browser.newContext({
    baseURL: BASE_URL,
    viewport: { width: 1280, height: 720 },
    locale: 'fr-FR',
    permissions: ['clipboard-read', 'clipboard-write'],
  });
  if (stage > AccountStage.Anonymous) {
    await context.addCookies((await http.storageState()).cookies);
  }
  await http.dispose();
  // tsx keeps function names with a helper that does not exist in the page: give it one.
  await context.addInitScript('globalThis.__name = (target) => target;');
  await context.addInitScript(installToolkit);
  const page = await context.newPage();
  return { context, page, onboarded };
}

async function openPage(browser: Browser, target: AuditedPage): Promise<Session> {
  const session = await openSession(browser, target.stage);
  await session.page.goto(target.path);
  return session;
}

interface Stop extends ElementInfo {
  index: number;
  style: FocusStyle;
}

interface Tabbing {
  stops: Stop[];
  /** Why the walk stopped: a trap shows as `limit reached`. */
  ended: 'focus left the page' | 'focus came back to a stop already visited' | 'limit reached';
}

/** Press Tab (or Shift+Tab) from a fresh page until focus leaves the page or comes back round. */
async function tabThrough(page: Page, backwards: boolean, limit = 30): Promise<Tabbing> {
  await page.evaluate(() => {
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
    window.scrollTo(0, 0);
  });
  const stops: Stop[] = [];
  let ended: Tabbing['ended'] = 'limit reached';
  for (let press = 0; press < limit; press += 1) {
    await page.keyboard.press(backwards ? 'Shift+Tab' : 'Tab');
    const stop = await page.evaluate(() => {
      const active = document.activeElement;
      if (!(active instanceof HTMLElement) || active === document.body) return null;
      return {
        index: window.a11y.activeIndex(),
        style: window.a11y.focusStyle(active),
        ...window.a11y.describe(active),
      };
    });
    if (stop === null) {
      ended = 'focus left the page';
      break;
    }
    if (stops.some((seen) => seen.index === stop.index)) {
      ended = 'focus came back to a stop already visited';
      break;
    }
    stops.push(stop);
  }
  return { stops, ended };
}

const nameOf = (stop: Stop): string => `${stop.tag}${stop.testid ? `[${stop.testid}]` : ''}`;

/** Submit a form and wait until the page that answers has been loaded. */
async function sendForm(page: Page, action: () => Promise<void>): Promise<void> {
  await Promise.all([
    page.waitForEvent('framenavigated', (frame) => frame === page.mainFrame()),
    action(),
  ]);
  await page.waitForLoadState('load');
}

function ariaTree(page: Page): Promise<string> {
  return page.locator('body').ariaSnapshot();
}

// ---------------------------------------------------------------------------------------------
// The test cases (ids as in docs/accessibility/test-cases.md)
// ---------------------------------------------------------------------------------------------

async function keyboardJourneys(browser: Browser): Promise<void> {
  // ACCESS-001: sign in with the keyboard only.
  {
    const { page, context, onboarded } = await openSession(browser, AccountStage.Subscribed);
    await context.clearCookies();
    await page.goto('/login');
    const steps: { key: string; focus: string }[] = [];
    const focusNow = (): Promise<string> =>
      page.evaluate(() => {
        const active = document.activeElement;
        return active instanceof HTMLElement && active !== document.body
          ? `${active.tagName.toLowerCase()}[${active.getAttribute('data-testid') ?? ''}]`
          : 'document';
      });
    await page.keyboard.press('Tab');
    steps.push({ key: 'Tab', focus: await focusNow() });
    await page.keyboard.type(onboarded.user.email);
    await page.keyboard.press('Tab');
    steps.push({ key: 'Tab', focus: await focusNow() });
    await page.keyboard.type(onboarded.user.password);
    await page.keyboard.press('Tab');
    steps.push({ key: 'Tab', focus: await focusNow() });
    await shot(page, 'ACCESS-001', '1-focus-on-submit-button', around(await boxOfFocus(page), 24));
    await page.keyboard.press('Enter');
    await page.waitForURL('**/dashboard');
    record('ACCESS-001', {
      mouseUsed: false,
      steps,
      landedOn: new URL(page.url()).pathname,
      title: await page.title(),
    });
    await shot(page, 'ACCESS-001', '2-after-enter');
    await context.close();
  }
}

async function boxOfFocus(page: Page): Promise<Box> {
  return page.evaluate(() => {
    const active = document.activeElement;
    if (!(active instanceof HTMLElement)) throw new Error('Nothing has the focus');
    return window.a11y.describe(active).box;
  });
}

interface PageRun {
  target: AuditedPage;
  forward: Stop[];
  backward: Stop[];
  forwardEnded: Tabbing['ended'];
  backwardEnded: Tabbing['ended'];
  /** Elements that could cover the focused control (fixed or sticky). */
  positioned: number;
}

async function tabOrderAndFocus(browser: Browser): Promise<PageRun[]> {
  const runs: PageRun[] = [];
  for (const target of PAGES) {
    const { page, context } = await openPage(browser, target);
    const positioned = await page.evaluate(
      () =>
        [...document.querySelectorAll('*')].filter((element) =>
          ['fixed', 'sticky'].includes(getComputedStyle(element).position),
        ).length,
    );
    const { stops: forward, ended: forwardEnded } = await tabThrough(page, false);
    // Capture a picture of the first and the last stop, with the focus on them.
    await page.goto(target.path);
    await tabThrough(page, false, 1);
    const first = forward[0];
    const last = forward[forward.length - 1];
    if (first) await shot(page, 'ACCESS-004', `${target.id}-first-stop`, around(first.box));
    await page.goto(target.path);
    const { stops: backward, ended: backwardEnded } = await tabThrough(page, true);
    if (last) {
      await page.goto(target.path);
      await tabThrough(page, true, 1);
      await shot(page, 'ACCESS-004', `${target.id}-last-stop`, around(last.box));
    }
    runs.push({ target, forward, backward, forwardEnded, backwardEnded, positioned });
    await context.close();
  }

  record(
    'ACCESS-002',
    runs.map(({ target, forward, backward }) => ({
      page: target.label,
      forward: forward.map(nameOf),
      backwardFromTheEnd: backward.map(nameOf),
      backwardIsTheReverse:
        JSON.stringify(forward.map(nameOf)) === JSON.stringify([...backward.map(nameOf)].reverse()),
      stopsThatAreNotControls: forward.filter(
        (stop) => !['a', 'button', 'input', 'select', 'textarea'].includes(stop.tag),
      ).length,
      focusOrderMatchesTopToBottom: forward.every(
        (stop, index) => index === 0 || stop.box.y >= (forward[index - 1]?.box.y ?? 0) - 1,
      ),
    })),
  );
  record(
    'ACCESS-003',
    runs.map(({ target, forward, backward, forwardEnded, backwardEnded }) => ({
      page: target.label,
      focusableControls: forward.length,
      forwardWalk: { stops: forward.length, ended: forwardEnded },
      backwardWalk: { stops: backward.length, ended: backwardEnded },
      trapped: forwardEnded === 'limit reached' || backwardEnded === 'limit reached',
    })),
  );
  record(
    'ACCESS-004',
    runs.map(({ target, forward, positioned }) => ({
      page: target.label,
      fixedOrStickyElements: positioned,
      stops: forward.map((stop) => ({
        control: nameOf(stop),
        outlineStyle: stop.style.outlineStyle,
        outlineWidth: stop.style.outlineWidth,
        outlineColor: stop.style.outlineColor,
        outlineOffset: stop.style.outlineOffset,
        boxShadow: stop.style.boxShadow,
        indicatorDrawn: stop.style.outlineStyle !== 'none' && stop.style.outlineWidth !== '0px',
      })),
    })),
  );
  return runs;
}

async function accountMenu(browser: Browser): Promise<void> {
  const { page, context } = await openPage(browser, pageById('dashboard'));
  const state = (): Promise<{ expanded: string | null; open: boolean; focus: string }> =>
    page.evaluate(() => {
      const toggle = document.querySelector('[data-testid=profile-menu]');
      const menu = document.getElementById('menu');
      const active = document.activeElement;
      return {
        expanded: toggle?.getAttribute('aria-expanded') ?? null,
        open: menu ? getComputedStyle(menu).display !== 'none' : false,
        focus:
          active instanceof HTMLElement && active !== document.body
            ? `${active.tagName.toLowerCase()}[${active.getAttribute('data-testid') ?? ''}]`
            : 'document',
      };
    });
  const log: { action: string; state: Awaited<ReturnType<typeof state>> }[] = [];
  const step = async (action: string, key?: string): Promise<void> => {
    if (key) await page.keyboard.press(key);
    log.push({ action, state: await state() });
  };

  await step('page loaded');
  await step('Tab', 'Tab');
  await step('Enter on the menu button', 'Enter');
  const toggleBox = await page.locator('[data-testid=profile-menu]').boundingBox();
  const menuBox = await page.locator('#menu').boundingBox();
  if (toggleBox && menuBox) {
    await shot(
      page,
      'ACCESS-005',
      '1-menu-open-with-keyboard',
      around(
        {
          x: toggleBox.x,
          y: toggleBox.y,
          width: Math.max(toggleBox.width, menuBox.width),
          height: toggleBox.height + menuBox.height,
        },
        20,
      ),
    );
  }
  save('ACCESS-030', 'expected-accessibility-tree-menu-open.yml', `${await ariaTree(page)}\n`);
  await step('Tab (into the menu: first link)', 'Tab');
  await step('Tab (second link)', 'Tab');
  await step('Tab (third link)', 'Tab');
  await step('Tab (past the last link)', 'Tab');
  await step('Shift+Tab (back on the third link)', 'Shift+Tab');
  await step('Shift+Tab (second link)', 'Shift+Tab');
  await step('Shift+Tab (first link)', 'Shift+Tab');
  await step('Shift+Tab (the menu button)', 'Shift+Tab');
  await step('Escape while the menu is open', 'Escape');
  await step('Space on the menu button (close)', 'Space');
  await step('Space again (open)', 'Space');
  await step('Enter (close)', 'Enter');
  record('ACCESS-005', {
    log,
    note: 'Focus stays on the menu button while the menu opens; Tab then enters the menu links in order.',
    ariaControls: await page.locator('[data-testid=profile-menu]').getAttribute('aria-controls'),
    linksReachableWhileClosed: await page.evaluate(
      () => window.a11y.focusables().filter((el) => el.closest('#menu')).length,
    ),
  });
  await context.close();
}

async function structureAndForms(browser: Browser): Promise<void> {
  const structure: Record<string, StructureReport & { firstStop: string | null }> = {};
  const fields: Record<string, FieldReport[]> = {};
  const trees: Record<string, string> = {};
  const targets: Record<string, Awaited<ReturnType<Toolkit['targets']>>> = {};
  const decoration: Record<string, ReturnType<Toolkit['linkDecoration']>> = {};
  for (const target of PAGES) {
    const { page, context } = await openPage(browser, target);
    const { stops } = await tabThrough(page, false, 1);
    await page.goto(target.path);
    const report = await page.evaluate(() => window.a11y.structure());
    structure[target.id] = { ...report, firstStop: stops[0] ? nameOf(stops[0]) : null };
    fields[target.id] = await page.evaluate(() => window.a11y.fields());
    targets[target.id] = await page.evaluate(() => window.a11y.targets());
    if ((await page.locator('[data-testid=profile-menu]').count()) > 0) {
      await page.locator('[data-testid=profile-menu]').click();
      targets[`${target.id} (menu open)`] = await page.evaluate(() => window.a11y.targets());
    }
    decoration[target.id] = await page.evaluate(() => window.a11y.linkDecoration());
    trees[target.id] = await ariaTree(page);
    await shot(page, 'ACCESS-024', `${target.id}-page`);
    if (target.id === 'registration-company' || target.id === 'subscription') {
      await shot(page, 'ACCESS-014', `${target.id}-buttons`);
    }
    if (target.id === 'subscription') await shot(page, 'ACCESS-026', 'subscription-headings');
    await context.close();
  }
  record(
    'ACCESS-006',
    Object.fromEntries(
      Object.entries(structure).map(([id, s]) => [
        id,
        {
          firstTabStop: s.firstStop,
          skipLinks: s.skipLinks,
          mainLandmarks: s.landmarks.main,
          navigationLandmarks: s.landmarks.nav,
          navigationLandmarksWithAName: s.landmarks.navLabelled,
        },
      ]),
    ),
  );
  record(
    'ACCESS-007',
    Object.fromEntries(
      Object.keys(fields).map((id) => [
        id,
        {
          fields: fields[id],
          namesInTheAccessibilityTree: (trees[id] ?? '')
            .split('\n')
            .filter((line) => /- (textbox|button|link|checkbox|combobox)/.test(line))
            .map((line) => line.trim()),
          formsWithAnAccessibleName: `${String(structure[id]?.formsWithName)} of ${String(structure[id]?.forms)}`,
        },
      ]),
    ),
  );
  record(
    'ACCESS-008',
    Object.fromEntries(
      Object.entries(fields).map(([id, list]) => [
        id,
        list.map((f) => ({
          field: f.testid,
          type: f.type,
          autocomplete: f.autocomplete,
        })),
      ]),
    ),
  );
  record(
    'ACCESS-009',
    Object.fromEntries(
      Object.entries(fields).map(([id, list]) => [
        id,
        {
          fields: list.map((f) => ({
            field: f.testid,
            label: f.labelText,
            requiredAttribute: f.required,
            ariaRequired: f.ariaRequired,
          })),
          formsWithNoValidate: structure[id]?.novalidate,
        },
      ]),
    ),
  );
  record('ACCESS-019', {
    linksInsideSentences: Object.fromEntries(
      Object.entries(decoration).map(([id, links]) => [id, links.filter((l) => l.insideText)]),
    ),
  });
  record(
    'ACCESS-023',
    Object.fromEntries(
      Object.entries(targets).map(([id, list]) => [
        id,
        {
          targets: list.length,
          undersized: list
            .filter((t) => t.undersized)
            .map((t) => ({
              element: t.element,
              size: `${String(t.width)}x${String(t.height)}`,
              inlineInASentence: t.inline,
              spacingExceptionMet: t.spacingExceptionMet,
              nearTo: t.nearTo,
            })),
          failing: list
            .filter((t) => t.undersized && !t.inline && t.spacingExceptionMet === false)
            .map((t) => t.element),
        },
      ]),
    ),
  );
  record(
    'ACCESS-024',
    Object.fromEntries(Object.entries(structure).map(([id, s]) => [id, { title: s.title }])),
  );
  record(
    'ACCESS-025',
    Object.fromEntries(Object.entries(structure).map(([id, s]) => [id, { lang: s.lang }])),
  );
  record(
    'ACCESS-026',
    Object.fromEntries(Object.entries(structure).map(([id, s]) => [id, { headings: s.headings }])),
  );

  // What a screen reader is expected to be given, to compare with what NVDA says.
  const nvda: [string, string][] = [
    ['ACCESS-027', 'login'],
    ['ACCESS-029', 'forgot-password'],
    ['ACCESS-030', 'dashboard'],
    ['ACCESS-031', 'subscription'],
  ];
  for (const [id, pageId] of nvda) {
    save(id, 'expected-accessibility-tree.yml', `${trees[pageId] ?? ''}\n`);
  }
  record('ACCESS-014', {
    buttonsInTheAccessibilityTree: Object.fromEntries(
      Object.entries(trees).map(([id, tree]) => [
        id,
        tree
          .split('\n')
          .filter((line) => line.includes('- button'))
          .map((line) => line.trim()),
      ]),
    ),
  });
}

async function formErrors(browser: Browser): Promise<void> {
  // ACCESS-010 / ACCESS-011: registration, empty submission then partial correction.
  {
    const target = pageById('registration');
    const { page, context, onboarded } = await openPage(browser, target);
    const { stops } = await tabThrough(page, false);
    const submitPosition = stops.findIndex((stop) => stop.testid === 'submit');
    const submit = stops[submitPosition];
    await page.goto(target.path);
    for (let press = 0; press <= submitPosition; press += 1) await page.keyboard.press('Tab');
    await sendForm(page, () => page.keyboard.press('Enter'));
    const after = {
      title: await page.title(),
      messages: await page.evaluate(() => window.a11y.messages()),
      fieldsAfter: await page.evaluate(() => window.a11y.fields()),
      focusAfterSubmit: await page.evaluate(() => {
        const active = document.activeElement;
        return active instanceof HTMLElement && active !== document.body
          ? `${active.tagName.toLowerCase()}[${active.getAttribute('data-testid') ?? ''}]`
          : 'document (nothing focused)';
      }),
      submitButton: submit ? nameOf(submit) : null,
    };
    await shot(page, 'ACCESS-010', '1-empty-submission');
    save('ACCESS-010', 'accessibility-tree.yml', `${await ariaTree(page)}\n`);
    save('ACCESS-028', 'expected-accessibility-tree.yml', `${await ariaTree(page)}\n`);
    record('ACCESS-010', after);

    // Correct three fields only, then submit again.
    await page.locator('[data-testid=nom]').fill(onboarded.user.lastname);
    await page.locator('[data-testid=prenom]').fill(onboarded.user.firstname);
    await page.locator('[data-testid=email]').fill(`new.${onboarded.user.email}`);
    await sendForm(page, () => page.locator('[data-testid=submit]').press('Enter'));
    record('ACCESS-011', {
      messagesBeforeCorrection: after.messages.map((m) => m.text),
      messagesAfterCorrectingNameFirstNameAndEmail: (
        await page.evaluate(() => window.a11y.messages())
      ).map((m) => m.text),
      enteredValuesKept: await page.evaluate(() =>
        [...document.querySelectorAll<HTMLInputElement>('input:not([type=hidden])')].map(
          (input) => ({
            field: input.getAttribute('data-testid'),
            type: input.type,
            kept: input.value !== '',
          }),
        ),
      ),
    });
    await shot(page, 'ACCESS-011', '1-after-partial-correction');
    await context.close();
  }

  // ACCESS-012: invalid credentials on the login page.
  {
    const { page, context, onboarded } = await openPage(browser, pageById('login'));
    await page.locator('[data-testid=email]').fill(onboarded.user.email);
    await page.locator('[data-testid=password]').fill('Not-the-password-1!');
    await sendForm(page, () => page.locator('[data-testid=submit]').press('Enter'));
    record('ACCESS-012', {
      messages: await page.evaluate(() => window.a11y.messages()),
      focusAfterSubmit: await page.evaluate(() =>
        document.activeElement === document.body ? 'document (nothing focused)' : 'an element',
      ),
      fieldsAfter: (await page.evaluate(() => window.a11y.fields())).map((f) => ({
        field: f.testid,
        ariaInvalid: f.ariaInvalid,
        ariaDescribedby: f.ariaDescribedby,
      })),
    });
    await shot(page, 'ACCESS-012', '1-invalid-credentials');
    save('ACCESS-012', 'accessibility-tree.yml', `${await ariaTree(page)}\n`);
    save('ACCESS-027', 'expected-accessibility-tree-after-error.yml', `${await ariaTree(page)}\n`);
    await context.close();
  }

  // ACCESS-013: forgotten password, a known address and an empty submission.
  {
    const target = pageById('forgot-password');
    const { page, context, onboarded } = await openPage(browser, target);
    const instructions = await page.evaluate(() =>
      document.body.innerText.replace(/\s+/g, ' ').trim(),
    );
    await sendForm(page, () => page.locator('[data-testid=submit]').press('Enter'));
    const empty = await page.evaluate(() => window.a11y.messages());
    await page.locator('[data-testid=email]').fill('someone@example.com');
    await sendForm(page, () => page.locator('[data-testid=submit]').press('Enter'));
    const unknown = await page.evaluate(() => window.a11y.messages());
    await shot(page, 'ACCESS-013', '2-unknown-address');
    await page.locator('[data-testid=email]').fill(onboarded.user.email);
    await sendForm(page, () => page.locator('[data-testid=submit]').press('Enter'));
    const known = await page.evaluate(() => window.a11y.messages());
    await shot(page, 'ACCESS-013', '1-confirmation');
    save('ACCESS-013', 'accessibility-tree.yml', `${await ariaTree(page)}\n`);
    save(
      'ACCESS-029',
      'expected-accessibility-tree-after-confirmation.yml',
      `${await ariaTree(page)}\n`,
    );
    record('ACCESS-013', {
      instructionsShownBeforeSubmitting: instructions,
      emptySubmission: empty,
      unknownAddress: unknown,
      registeredAddress: known,
    });
    await context.close();
  }

  // ACCESS-014 (company step) and ACCESS-016: the second registration step.
  {
    const target = pageById('registration-company');
    const { page, context, onboarded } = await openPage(browser, target);
    const prefilled = await page.evaluate(() =>
      [...document.querySelectorAll<HTMLInputElement>('input:not([type=hidden])')].map((input) => ({
        field: input.getAttribute('data-testid'),
        value: input.value,
      })),
    );
    await sendForm(page, () => page.locator('[data-testid=submit]').press('Enter'));
    record('ACCESS-016', {
      accountEmailTypedInStepOne: onboarded.user.email,
      step2FieldsPrefilled: prefilled,
      step2AsksForAnEmail: prefilled.some((f) => f.field === 'email'),
    });
    save('ACCESS-016', 'step-2-errors-accessibility-tree.yml', `${await ariaTree(page)}\n`);
    await shot(page, 'ACCESS-016', '1-step-2');
    await shot(page, 'ACCESS-010', '2-company-step-empty-submission');
    save(
      'ACCESS-010',
      'company-step-errors.json',
      `${JSON.stringify(await page.evaluate(() => window.a11y.messages()), null, 2)}\n`,
    );
    await context.close();
  }
}

async function authentication(browser: Browser): Promise<void> {
  const { page, context } = await openPage(browser, pageById('login'));
  await page.evaluate(() => navigator.clipboard.writeText('Pasted-Secret-1!'));
  await page.locator('[data-testid=password]').focus();
  await page.keyboard.press('Control+V');
  const pasted = await page.locator('[data-testid=password]').inputValue();
  const fieldType = await page.locator('[data-testid=password]').getAttribute('type');
  const challenge = await page.evaluate(
    () => document.querySelectorAll('iframe, canvas, [class*=captcha], [id*=captcha]').length,
  );
  record('ACCESS-015', {
    pasteIntoPasswordField:
      pasted === 'Pasted-Secret-1!' ? 'accepted' : `blocked (value: "${pasted}")`,
    passwordFieldType: fieldType,
    cognitiveFunctionTests: challenge,
  });
  await context.close();
}

interface PaintedBoundary {
  element: string;
  boundaryPixel: string;
  againstPixel: string;
  ratio: number;
}

const channelOf = (value: number): number => {
  const scaled = value / 255;
  return scaled <= 0.03928 ? scaled / 12.92 : Math.pow((scaled + 0.055) / 1.055, 2.4);
};
const luminanceOf = (pixel: number[]): number =>
  0.2126 * channelOf(pixel[0] ?? 0) +
  0.7152 * channelOf(pixel[1] ?? 0) +
  0.0722 * channelOf(pixel[2] ?? 0);

function contrastBetween(first: number[], second: number[]): number {
  const [light, dark] = [luminanceOf(first), luminanceOf(second)].sort((a, b) => b - a);
  return Math.round((((light ?? 0) + 0.05) / ((dark ?? 0) + 0.05)) * 100) / 100;
}

/**
 * What is really painted at the edge of each control: Chrome draws the border of native fields
 * and buttons itself, so the computed CSS says little. A picture of the control is decoded in a
 * scratch page and the most contrasting pixel at its left edge is compared with the page behind.
 */
async function paintedBoundaries(page: Page, decoder: Page): Promise<PaintedBoundary[]> {
  const controls = await page.evaluate(() =>
    window.a11y
      .focusables()
      .filter((element) => !(element instanceof HTMLAnchorElement))
      .map((element) => window.a11y.describe(element)),
  );
  const measured: PaintedBoundary[] = [];
  for (const control of controls) {
    const picture = await page.screenshot({ clip: around(control.box, 4) });
    const edge = await decoder.evaluate(async (data) => {
      const image = new Image();
      image.src = `data:image/png;base64,${data}`;
      await image.decode();
      const canvas = document.createElement('canvas');
      canvas.width = image.width;
      canvas.height = image.height;
      const drawing = canvas.getContext('2d');
      if (!drawing) throw new Error('No canvas');
      drawing.drawImage(image, 0, 0);
      return [...drawing.getImageData(0, Math.floor(image.height / 2), 10, 1).data];
    }, picture.toString('base64'));
    const pixels = Array.from({ length: 10 }, (_, index) => edge.slice(index * 4, index * 4 + 3));
    const outside = pixels[0] ?? [255, 255, 255];
    const strongest = pixels
      .slice(1)
      .reduce((best, pixel) =>
        contrastBetween(pixel, outside) > contrastBetween(best, outside) ? pixel : best,
      );
    measured.push({
      element: `${control.tag}${control.testid ? `[${control.testid}]` : ''}`,
      boundaryPixel: `rgb(${strongest.join(', ')})`,
      againstPixel: `rgb(${outside.join(', ')})`,
      ratio: contrastBetween(strongest, outside),
    });
  }
  return measured;
}

async function contrast(browser: Browser): Promise<void> {
  const text: Record<string, TextContrast[]> = {};
  const boundaries: Record<string, BoundaryContrast[]> = {};
  const states: {
    label: string;
    target: AuditedPage;
    act: (page: Page, email: string) => Promise<void>;
  }[] = [];
  for (const target of PAGES) {
    states.push({ label: target.id, target, act: () => Promise.resolve() });
  }
  states.push({
    label: 'login-error',
    target: pageById('login'),
    act: async (page) => {
      await page.locator('[data-testid=email]').fill('nobody@example.com');
      await page.locator('[data-testid=password]').fill('Not-the-password-1!');
      await sendForm(page, () => page.locator('[data-testid=submit]').click());
    },
  });
  states.push({
    label: 'registration-errors',
    target: pageById('registration'),
    act: async (page) => {
      await sendForm(page, () => page.locator('[data-testid=submit]').click());
    },
  });
  states.push({
    label: 'forgot-password-confirmation',
    target: pageById('forgot-password'),
    act: async (page, email) => {
      await page.locator('[data-testid=email]').fill(email);
      await sendForm(page, () => page.locator('[data-testid=submit]').click());
    },
  });
  const decoderContext = await browser.newContext();
  const decoder = await decoderContext.newPage();
  const painted: Record<string, PaintedBoundary[]> = {};
  for (const { label, target, act } of states) {
    const { page, context, onboarded } = await openPage(browser, target);
    await act(page, onboarded.user.email);
    text[label] = await page.evaluate(() => window.a11y.textContrast());
    boundaries[label] = await page.evaluate(() => window.a11y.boundaryContrast());
    if (PAGES.some((candidate) => candidate.id === label)) {
      painted[label] = await paintedBoundaries(page, decoder);
    }
    await context.close();
  }
  await decoderContext.close();
  const summary = (
    list: TextContrast[],
  ): { texts: number; lowest: TextContrast | undefined; failing: TextContrast[] } => ({
    texts: list.length,
    lowest: [...list].sort((a, b) => a.ratio - b.ratio)[0],
    failing: list.filter((entry) => !entry.passes),
  });
  record(
    'ACCESS-017',
    Object.fromEntries(Object.entries(text).map(([label, list]) => [label, summary(list)])),
  );
  record(
    'ACCESS-018',
    Object.fromEntries(
      Object.entries(boundaries)
        .filter(([label]) => PAGES.some((p) => p.id === label))
        .map(([label, list]) => [label, { computedStyle: list, paintedPixels: painted[label] }]),
    ),
  );
}

async function presentation(browser: Browser): Promise<void> {
  const sizes = [
    { id: 'ACCESS-020', name: 'zoom-200', width: 640, height: 360 },
    { id: 'ACCESS-021', name: 'reflow-320', width: 320, height: 256 },
  ];
  const spacing = `* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; }
p { margin-bottom: 2em !important; }`;
  const results: Record<string, Record<string, LayoutReport>> = {};
  for (const size of sizes) results[size.id] = {};
  results['ACCESS-022'] = {};
  for (const target of PAGES) {
    const { page, context } = await openPage(browser, target);
    for (const size of sizes) {
      await page.setViewportSize({ width: size.width, height: size.height });
      const report = await page.evaluate(() => window.a11y.layout());
      (results[size.id] ?? {})[target.id] = report;
      await shot(page, size.id, `${target.id}-${size.name}`);
    }
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.addStyleTag({ content: spacing });
    (results['ACCESS-022'] ??= {})[target.id] = await page.evaluate(() => window.a11y.layout());
    await shot(page, 'ACCESS-022', `${target.id}-text-spacing`);
    await context.close();
  }
  // The account menu, open, at 200 %.
  const dashboard = pageById('dashboard');
  const { page, context } = await openPage(browser, dashboard);
  await page.setViewportSize({ width: 640, height: 360 });
  await page.locator('[data-testid=profile-menu]').click();
  results['ACCESS-020'] = {
    ...results['ACCESS-020'],
    'dashboard-menu-open': await page.evaluate(() => window.a11y.layout()),
  };
  await shot(page, 'ACCESS-020', 'dashboard-menu-open-zoom-200');
  await context.close();
  for (const [id, report] of Object.entries(results)) record(id, report);
}

async function axeComparison(browser: Browser): Promise<void> {
  const comparison: Record<string, unknown> = {};
  for (const target of PAGES) {
    const { page, context } = await openPage(browser, target);
    const result = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'])
      .analyze();
    comparison[target.id] = {
      violations: result.violations.map((v) => ({
        rule: v.id,
        impact: v.impact,
        tags: v.tags.filter((tag) => tag.startsWith('wcag') || tag === 'best-practice'),
        elements: v.nodes.length,
      })),
      needsReview: result.incomplete.map((v) => v.id),
    };
    await context.close();
  }
  mkdirSync(EVIDENCE, { recursive: true });
  writeFileSync(
    path.join(EVIDENCE, 'axe-comparison.json'),
    `${JSON.stringify(comparison, null, 2)}\n`,
  );
}

/** Remove what a previous run wrote, but keep the folders: evidence a person adds goes in them. */
function clean(): void {
  mkdirSync(EVIDENCE, { recursive: true });
  for (const entry of readdirSync(EVIDENCE, { withFileTypes: true })) {
    const entryPath = path.join(EVIDENCE, entry.name);
    if (!entry.isDirectory()) {
      rmSync(entryPath);
      continue;
    }
    for (const file of readdirSync(entryPath, { withFileTypes: true })) {
      if (file.isFile()) rmSync(path.join(entryPath, file.name));
    }
  }
  if (!existsSync(EVIDENCE)) mkdirSync(EVIDENCE, { recursive: true });
}

async function main(): Promise<void> {
  clean();
  const app = await startApp();
  const chrome = process.env['PW_CHROME_PATH'];
  const browser = await chromium.launch({ ...(chrome ? { executablePath: chrome } : {}) });
  try {
    await keyboardJourneys(browser);
    await tabOrderAndFocus(browser);
    await accountMenu(browser);
    await structureAndForms(browser);
    await formErrors(browser);
    await authentication(browser);
    await contrast(browser);
    await presentation(browser);
    await axeComparison(browser);
    writeFileSync(
      path.join(EVIDENCE, 'environment.json'),
      `${JSON.stringify(
        {
          browser: `Chrome ${browser.version()}`,
          platform: process.platform,
          viewport: '1280x720 (640x360 for 200 % zoom, 320x256 for 400 % zoom)',
          application: BASE_URL,
          collectedFor: Object.keys(OBSERVATIONS).sort(),
        },
        null,
        2,
      )}\n`,
    );
  } finally {
    await browser.close();
    app?.kill();
  }
}

main().catch((error: unknown) => {
  console.error(error);
  process.exitCode = 1;
});
