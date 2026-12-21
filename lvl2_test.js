const { chromium } = require('playwright-core');
(async () => {
  const browser = await chromium.launch({ executablePath: 'C:/Users/Ahsen Syed/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe' });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  await page.goto('http://127.0.0.1:8322/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(600);
  // unlock level 2 in save
  await page.evaluate(() => {
    const save = JSON.parse(localStorage.getItem('eggsecutioner-save') || '{}');
    save.unlockedLevel = 3;
    localStorage.setItem('eggsecutioner-save', JSON.stringify(save));
  });
  await page.reload({ waitUntil: 'networkidle' });
  await page.click('#playButton');
  await page.waitForTimeout(400);
  await page.screenshot({ path: 'shot-lvlselect.png' });
  // click level 2 tile (second)
  await page.evaluate(() => {
    document.querySelectorAll('.level-tile:not(.locked)')[1].click();
  });
  await page.waitForTimeout(600);
  // run right for a while to reach crow territory
  await page.keyboard.down('ArrowRight');
  await page.waitForTimeout(3200);
  await page.keyboard.up('ArrowRight');
  await page.screenshot({ path: 'shot-lvl2.png' });
  // test armory
  console.log('errors:', errors.length ? errors.join(' | ') : 'none');
  await browser.close();
})().catch(e => { console.error('FAIL:', e.message); process.exit(1); });
