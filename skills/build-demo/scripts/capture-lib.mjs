// Helpers for a demo's scenes file: drive the app with Playwright and save one
// 2x screenshot per narration line as SHOTS/<id>.png.
//
//   import { start } from '<skill>/scripts/capture-lib.mjs';
//   const d = await start({ shots: '/abs/path/shots' });
//   await d.card('why', 'Background', 'Title', 'One paragraph.');
//   await d.page.goto('http://localhost:3000');
//   await d.shot('open');
//   await d.done();
//
// Uses any installed playwright-core and the newest Playwright Chromium.
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, readdirSync } from 'node:fs';
import { execSync } from 'node:child_process';
import { join } from 'node:path';

function playwright() {
  const require = createRequire(import.meta.url);
  try {
    return require('playwright-core');
  } catch {}
  // npx caches: pick the newest playwright-core there.
  const found = execSync(`find "${process.env.HOME}/.npm/_npx" -maxdepth 4 -type d -name playwright-core 2>/dev/null || true`).toString().trim().split('\n').filter(Boolean);
  if (!found.length) throw new Error('No playwright-core: run `npx playwright-core --version` once, or npm i playwright-core');
  return require(found[found.length - 1]);
}

function chromiumPath() {
  const cache = join(process.env.HOME, 'Library/Caches/ms-playwright');
  const dirs = existsSync(cache) ? readdirSync(cache).filter((d) => /^chromium-\d+$/.test(d)).sort((a, b) => Number(b.split('-')[1]) - Number(a.split('-')[1])) : [];
  for (const d of dirs) {
    const exe = join(cache, d, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
    if (existsSync(exe)) return exe;
  }
  return undefined; // let Playwright find its own
}

export async function start({ shots, width = 1440, height = 880, headless = true } = {}) {
  mkdirSync(shots, { recursive: true });
  const { chromium } = playwright();
  // SwiftShader keeps WebGL (maps) rendering in headless mode.
  const browser = await chromium.launch({ executablePath: chromiumPath(), headless, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 2 });
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

  const shot = async (id) => {
    await page.screenshot({ path: join(shots, id + '.png') });
    log('shot', id);
  };

  // Waits while `busy` (a selector, e.g. a spinner or [role=status]) shows, up to maxMs.
  const idle = async (busy = '[role=status]', maxMs = 180000) => {
    const t0 = Date.now();
    await sleep(2500);
    while (Date.now() - t0 < maxMs) {
      if (!(await page.locator(busy).count())) return true;
      await sleep(2000);
    }
    log('still busy after', maxMs, 'ms');
    return false;
  };

  // A title card: kicker, title and a short body, in the brand color given.
  const card = async (id, kicker, title, body, color = '#ff2929') => {
    await page.setContent(`<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:#0f1115;font-family:Inter,system-ui,sans-serif;color:#fff">
    <div style="max-width:1000px;padding:0 60px">
      <div style="color:${color};font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:20px">${kicker}</div>
      <h1 style="font-size:64px;line-height:1.1;margin:18px 0 28px">${title}</h1>
      <div style="font-size:28px;line-height:1.5;color:#c9ced8">${body}</div>
    </div></body></html>`);
    await shot(id);
  };

  return { browser, page, sleep, log, shot, idle, card, done: () => browser.close() };
}
