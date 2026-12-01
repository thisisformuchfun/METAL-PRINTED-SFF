// Screenshots of the 3-D theatre for the README (needs Playwright with Chromium, and docs/ served locally):
//   (cd docs && python3 -m http.server 8770) &
//   node tools/shoot_theatre.js http://localhost:8770/theatre.html build/theatre_shots
// then tools/build_site.sh turns them into docs/readme/theatre-*.jpg
const { chromium } = require('playwright');
(async () => {
  const [url, out] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 760 }, deviceScaleFactor: 2, colorScheme: 'dark', reducedMotion: 'reduce' })).newPage();
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => window.MARROW_THEATRE && window.MARROW_THEATRE.S.ready, null, { timeout: 180000 });
  for (const mode of ['whole', 'exploded', 'heat', 'flow', 'inside']) {
    await page.evaluate((m) => window.MARROW_THEATRE.setMode(m, { instant: true }), mode);
    await page.waitForTimeout(mode === 'inside' || mode === 'flow' ? 12000 : 5000);
    await page.screenshot({ path: `${out}/theatre-${mode}.png`, timeout: 180000 });
    console.log('shot', mode);
  }
  await browser.close();
})();
