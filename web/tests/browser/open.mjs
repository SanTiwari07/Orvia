// Opens the site in installed Chrome and fails the run on any page error or console message.
import { chromium } from 'playwright-core';
export const BASE = process.env.BASE ?? 'http://localhost:5180';
export const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--ignore-gpu-blocklist'] });
export const noise = [];
export async function open(path = '/', { width = 1440, height = width < 700 ? 844 : 900, ...options } = {}) {
  const phone = width < 700;
  const context = await browser.newContext({ viewport: { width, height }, isMobile: phone, hasTouch: phone, deviceScaleFactor: phone ? 2 : 1, ...options });
  const page = await context.newPage();
  page.on('pageerror', (e) => noise.push(`${path} ${width}: ${e.message}`));
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && noise.push(`${path} ${width}: ${m.text()}`));
  await page.goto(BASE + path);
  await page.locator('h1').first().waitFor();
  return page;
}
