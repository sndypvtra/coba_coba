// Render the mockup pages to pictures: node shoot.js [--1x] [prefix ...]
// html/NN_name.html -> pages/NN_name.png at 1920 x 1080 CSS px (x2 by default). Warns about cards whose content overflows.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const args = process.argv.slice(2);
  const scale = args.includes('--1x') ? 1 : 2;
  const want = args.filter(a => !a.startsWith('--'));
  const dir = path.join(__dirname, 'html'), out = path.join(__dirname, 'pages');
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: scale });
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.html')).sort()) {
    if (want.length && !want.some(w => f.startsWith(w))) continue;
    const page = await ctx.newPage();
    page.on('pageerror', e => console.log(f, 'pageerror', e.message));
    await page.goto('file://' + path.join(dir, f));
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(250);
    const warn = await page.evaluate(() => {
      const w = [];
      for (const el of document.querySelectorAll('.card, .cb, .content, .phone, .screen, .slide')) {
        if (el.scrollHeight > el.clientHeight + 2) w.push(`${el.className.split(' ')[0]} "${(el.querySelector('h3')?.textContent || el.textContent).trim().slice(0, 40)}" +${el.scrollHeight - el.clientHeight}px`);
      }
      for (const el of document.querySelectorAll('.i')) {
        const r = el.getBoundingClientRect();
        if (r.width > 40) w.push(`icon? "${el.textContent}" ${Math.round(r.width)}px`);
      }
      return w;
    });
    warn.forEach(x => console.log('  !', f, x));
    await page.screenshot({ path: path.join(out, f.replace('.html', '.png')) });
    console.log(f);
    await page.close();
  }
  await browser.close();
})();
