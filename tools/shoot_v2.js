// Screenshots of the V2 viewer for the README (needs Playwright with Chromium, and docs/ served locally):
//   (cd docs && python3 -m http.server 8771) &
//   node tools/shoot_v2.js http://localhost:8771/v2.html build/v2_shots
const { chromium } = require('playwright');
(async () => {
  const [url, out] = process.argv.slice(2);
  require('fs').mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 760 }, deviceScaleFactor: 2, colorScheme: 'dark', reducedMotion: 'reduce' })).newPage();
  page.on('console', (m) => { if (m.type() === 'error') { console.log('console:', m.text()); } });
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => window.MARROW_V2 && window.MARROW_V2.ready, null, { timeout: 240000 });
  const shots = [['glass', 0, true], ['glass-bare', 0, false], ['undock', 1, false], ['bone', 0, true]];
  for (const [name, k, host] of shots) {
    await page.evaluate(([n, k_, h]) => { const M = window.MARROW_V2; M.setLook(n.startsWith('bone') ? 'bone' : 'glass'); M.setHost(h); M.setUndock(k_); }, [name, k, host]);
    await page.waitForTimeout(6000);
    await page.screenshot({ path: `${out}/v2-${name}.png`, timeout: 180000 });
    console.log('shot', name);
  }
  await browser.close();
})();
