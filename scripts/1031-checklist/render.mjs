// Renders scripts/1031-checklist/checklist.html to the published PDF.
// Needs Playwright, e.g. the copy the site checks install:
//   (cd .github/checks && npm install --no-save --no-package-lock playwright@1.63.0 && npx playwright install chromium)
//   node scripts/1031-checklist/render.mjs
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..', '..');
const require = createRequire(path.join(root, '.github', 'checks', 'package.json'));
const { chromium } = require('playwright');

const OUT = path.join(root, 'assets', '2026-12-09_savingsre_doc_1031-45-day-identification-checklist_v01.pdf');
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(pathToFileURL(path.join(here, 'checklist.html')).href);
await page.pdf({ path: OUT, format: 'Letter', printBackground: true, preferCSSPageSize: true });
await browser.close();
console.log('wrote', OUT);
