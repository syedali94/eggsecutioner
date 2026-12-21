const { chromium } = require('playwright-core');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push('PAGEERROR: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('CONSOLE: ' + m.text()); });

  await page.goto('http://127.0.0.1:8931/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(2500);
  await page.screenshot({ path: 'shot-title.png' });

  // into level select -> level 1
  await page.click('#playButton');
  await page.waitForTimeout(500);
  await page.screenshot({ path: 'shot-select.png' });
  await page.click('.level-tile:not(.locked)');
  await page.waitForTimeout(1200);
  await page.screenshot({ path: 'shot-game-start.png' });

  // run right and shoot for a few seconds
  await page.keyboard.down('ArrowRight');
  await page.keyboard.down('KeyX');
  await page.waitForTimeout(2600);
  await page.screenshot({ path: 'shot-game-run.png' });
  await page.keyboard.press('Space');
  await page.waitForTimeout(350);
  await page.screenshot({ path: 'shot-game-jump.png' });
  await page.waitForTimeout(2200);
  await page.screenshot({ path: 'shot-game-mid.png' });
  await page.keyboard.up('ArrowRight');
  await page.keyboard.up('KeyX');

  console.log('errors:', errors.length ? errors.join('\n') : 'none');
  await browser.close();
})();
