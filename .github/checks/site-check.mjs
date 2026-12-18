// playwright: loads every page a change adds or touches (plus the homepage as a
// smoke test) at desktop width and at 390px, and reports problems the change
// INTRODUCES.
//
//   node site-check.mjs <head-port> <base-port> <path> [<path> ...]
//
// Two local servers: <head-port> serves the site after the change, <base-port>
// the site before it. Every page is checked on both, and only problems found
// after but not before count as failures. The live site already has contrast
// and overflow problems (2026-10-04); without this comparison every commit
// would alert on them and the check would be noise. Problems already there are
// counted in the summary, not failed on.
//
// Checks: a non-200 page, a console error or uncaught exception from the
// site's own files, a broken internal link, a broken image, a broken external
// link on a changed page, an axe colour-contrast violation, horizontal
// overflow at 390px.
//
// Paths are repo paths (about.html, market/index.html). The browser resolves
// savingsre.com to the local server, so pages run under their real hostname.

import { appendFileSync } from 'node:fs';
import { chromium } from 'playwright';
import { AxeBuilder } from '@axe-core/playwright';

const [headPort, basePort, ...paths] = process.argv.slice(2);
const base = 'http://savingsre.com';
const toUrl = (p) => (p === 'index.html' ? '/' : p.endsWith('/index.html')
  ? '/' + p.slice(0, -'index.html'.length) : '/' + p);
const pages = [...new Set(['/', ...paths.map(toUrl)])];
const changed = new Set(paths.map(toUrl));

const VIEWPORTS = [
  { name: 'desktop', width: 1280, height: 900 },
  { name: '390px', width: 390, height: 844 },
];
// Hosts that refuse automated requests outright. A 401/403/429/999 from them
// is reported as a note, not a failure; a 404 or a dead host still fails.
const BOT_WALL = new Set([401, 403, 429, 999]);
const linkCache = new Map();

// A problem's identity, stable across unrelated edits: list positions and
// pixel counts move whenever a news item is added, so they are not part of it.
const keyOf = (text) => text
  .replace(/:nth-child\(\d+\)/g, ':nth-child(n)')
  .replace(/\d+px/g, 'Npx');

// External hosts that have already timed out once in this run. flsenate.gov
// drops every request from GitHub's runners; one full wait per host is enough
// evidence, so later links on that host go straight to the timeout note.
const timedOutHosts = new Set();

async function checkLink(request, href, external) {
  if (linkCache.has(href)) return linkCache.get(href);
  const host = external ? new URL(href).host : null;
  if (host && timedOutHosts.has(host)) {
    const skipped = `unreachable (Timeout: ${host} already timed out in this run)`;
    linkCache.set(href, skipped);
    return skipped;
  }
  let result;
  try {
    // Some hosts never answer a HEAD from the runner, so a HEAD that throws
    // falls back to GET exactly as a HEAD that returns 4xx/5xx does.
    let res = null;
    try {
      res = await request.head(href, { timeout: 20000, maxRedirects: 10 });
    } catch {}
    if (!res || res.status() >= 400) res = await request.get(href, { timeout: 20000, maxRedirects: 10 });
    result = res.status();
  } catch (e) {
    if (host && /timeout/i.test(e.message)) timedOutHosts.add(host);
    result = external ? `unreachable (${e.message.split('\n')[0]})` : 'unreachable';
  }
  linkCache.set(href, result);
  return result;
}

async function checkSite(port) {
  const problems = new Map(); // key -> text
  const notes = [];
  const add = (where, msg) => { const t = `\`${where}\`: ${msg}`; problems.set(keyOf(t), t); };
  const browser = await chromium.launch({
    args: [`--host-resolver-rules=MAP savingsre.com 127.0.0.1:${port}, MAP www.savingsre.com 127.0.0.1:${port}`],
  });

  for (const path of pages) {
    for (const vp of VIEWPORTS) {
      const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height } });
      const page = await context.newPage();
      const where = `${path} @ ${vp.name}`;
      const errors = [];
      // A console error from the site's own files counts; one from a third
      // party (Google Tag Manager dropping a connection, say) is a note.
      page.on('console', (m) => {
        if (m.type() !== 'error') return;
        const src = m.location().url || '';
        if (src && !src.startsWith(base)) notes.push(`\`${where}\`: third-party console error from ${new URL(src).host}: ${m.text().slice(0, 120)}`);
        else errors.push(m.text());
      });
      page.on('pageerror', (e) => errors.push(`uncaught: ${e.message}`));

      let res;
      try {
        res = await page.goto(base + path, { waitUntil: 'domcontentloaded', timeout: 45000 });
        // 'load' also waits for third-party embeds. The flexmls frames on
        // /luxury-rentals.html sometimes never finish on a runner, which the
        // change cannot fix, so a slow 'load' is a note. Our own images, links
        // and console errors are still checked below.
        await page.waitForLoadState('load', { timeout: 45000 }).catch(() => {
          notes.push(`\`${where}\`: not fully loaded after 45s (usually a third-party embed) — check it by hand`);
        });
      } catch (e) {
        add(where, `did not load (${e.message.split('\n')[0]})`);
        await context.close();
        continue;
      }
      if (!res || res.status() !== 200) {
        add(where, `returned ${res ? res.status() : 'no response'}`);
        await context.close();
        continue;
      }
      await page.waitForTimeout(1500);

      for (const e of errors) add(where, `console error: ${e.slice(0, 200)}`);

      const badImgs = await page.$$eval('img', (imgs) => imgs
        .filter((i) => i.complete && i.naturalWidth === 0)
        .map((i) => i.getAttribute('src')));
      for (const src of badImgs) add(where, `broken image ${src}`);

      if (vp.width === 390) {
        const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        if (over > 0) add(where, `horizontal overflow of ${over}px at 390px`);
      }

      const axe = await new AxeBuilder({ page }).withRules(['color-contrast']).analyze();
      for (const v of axe.violations) {
        for (const n of v.nodes) add(where, `contrast: ${n.target.join(' ')} — ${n.any[0]?.message ?? v.help}`);
      }

      // Links once per page (desktop pass). Internal links on every tested
      // page; external links only on pages this change touched.
      if (vp.name === 'desktop') {
        const hrefs = await page.$$eval('a[href]', (as) => as.map((a) => a.href));
        for (const href of [...new Set(hrefs)]) {
          if (!/^https?:/.test(href)) continue;
          const url = href.split('#')[0];
          const internal = /^https?:\/\/(www\.)?savingsre\.com\//.test(url);
          if (!internal && !changed.has(path)) continue;
          const target = internal ? url.replace(/^https?:\/\/(www\.)?savingsre\.com/, `http://127.0.0.1:${port}`) : url;
          const status = await checkLink(page.request, target, !internal);
          if (typeof status === 'number' && status < 400) continue;
          if (!internal && BOT_WALL.has(status)) {
            notes.push(`\`${path}\`: ${url} answered ${status} to an automated request — check it by hand`);
          } else if (!internal && typeof status === 'string' && /timeout|ECONNRESET/i.test(status)) {
            // A host that drops the runner's requests instead of refusing them
            // is a bot wall too: a timeout or a reset is not evidence that the
            // page is gone. A 404 or an unknown domain (ENOTFOUND) still fails.
            // Same rule as alphagen-website's copy of this check.
            const why = /ECONNRESET/i.test(status) ? 'connection reset' : 'timeout';
            notes.push(`\`${path}\`: ${url} did not answer an automated request (${why}) — check it by hand`);
          } else {
            add(path, `broken link ${url} (${status})`);
          }
        }
      }
      await context.close();
    }
  }
  await browser.close();
  return { problems, notes };
}

const after = await checkSite(headPort);
const before = await checkSite(basePort);
const introduced = [...after.problems].filter(([k]) => !before.problems.has(k)).map(([, t]) => t);
const preexisting = [...after.problems.keys()].filter((k) => before.problems.has(k)).length;
const fixed = [...before.problems.keys()].filter((k) => !after.problems.has(k)).length;
const notes = [...new Set(after.notes)];

const lines = [`### playwright: ${introduced.length ? '**failed — this change introduced problems**' : '**passed**'}`, '',
  `Pages: ${pages.map((p) => '`' + p + '`').join(', ')} at desktop and 390px.`,
  `Problems already on the site before this change (not counted): ${preexisting}. Fixed by this change: ${fixed}.`, ''];
lines.push(...introduced.map((f) => `- ${f}`));
if (notes.length) lines.push('', '**Notes (not failures)**', ...notes.map((n) => `- ${n}`));
const text = lines.join('\n');
console.log(text);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, text + '\n');
process.exit(introduced.length ? 1 : 0);
