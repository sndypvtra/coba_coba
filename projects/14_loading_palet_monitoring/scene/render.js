// Render the loading-dock camera pictures for the mockup: node scene/render.js [name ...]
// Serves scene/ on a local port, opens scene.html with each shot's parameters in headless Chromium, saves the picture
// (mockup/img/<name>.jpg) and the 2D boxes the overlays use (mockup/img/<name>.json).
const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');

const HERE = __dirname;
const OUT = path.join(HERE, '..', 'mockup', 'img');

// name -> query parameters (see scene.html)
const SHOTS = {
  // now: B 9418 UQT, P1-P8 on the bed, P9 (Merah Putih) on the forks
  dm1_cam1: { cam: 1, site: 'DM1', stamp: '2026-12-11 14:32:07' },
  dm1_cam2: { cam: 2, site: 'DM1', stamp: '2026-12-11 14:32:07' },
  dm1_cam3: { cam: 3, site: 'DM1', stamp: '2026-12-11 14:32:07' },
  // the exception: P3 (Minyakita) is 3 cartons short, 57/60
  ex_cam1: { cam: 1, site: 'DM1', loaded: 2, carry: 'MK', short: 1, stamp: '2026-12-11 13:58:41' },
  ex_cam2: { cam: 2, site: 'DM1', loaded: 2, carry: 'MK', short: 1, stamp: '2026-12-11 13:58:41' },
  ex_cam3: { cam: 3, site: 'DM1', loaded: 2, carry: 'MK', short: 1, stamp: '2026-12-11 13:58:41' },
  // the other two sites (camera layout assumed like Daan Mogot 1)
  dm2_cam1: { cam: 1, site: 'DM2', plate: 'B 9682 UEU', exp: '03.28', loaded: 6, carry: 'MP', mix: 'MP,MP,MP,MP,MP,MP,MK,MK,MK,MK', stamp: '2026-12-11 14:32:05' },
  dm2_cam3: { cam: 3, site: 'DM2', plate: 'B 9682 UEU', exp: '03.28', loaded: 6, carry: 'MK', mix: 'MP,MP,MP,MP,MP,MP,MK,MK,MK,MK', stamp: '2026-12-11 14:32:05' },
  smg_cam1: { cam: 1, site: 'SMG', plate: 'H 1834 OP', exp: '11.27', loaded: 3, carry: 'MK', stamp: '2026-12-11 14:32:06' },
  smg_cam3: { cam: 3, site: 'SMG', plate: 'H 1834 OP', exp: '11.27', loaded: 3, carry: 'MK', stamp: '2026-12-11 14:32:06' },
  // earlier trucks today at DM1, for the history and the ANPR crops
  dm1_cam1_b: { cam: 1, site: 'DM1', plate: 'B 9045 SYK', exp: '06.27', loaded: 0, carry: '', stamp: '2026-12-11 11:04:10' },
  dm1_cam1_c: { cam: 1, site: 'DM1', plate: 'B 9123 KX', exp: '01.28', loaded: 0, carry: '', stamp: '2026-12-11 09:41:22' },
  dm1_plan: { cam: 0, site: 'DM1', stamp: '2026-12-11 14:32:07' },
  dm1_cam2_b: { cam: 2, site: 'DM1', plate: 'B 9045 SYK', exp: '06.27', loaded: 12, carry: '', mix: 'MP,MP,MP,MP,MK,MK,MK,MK,MP,MP,MP,MP', stamp: '2026-12-11 11:52:30' },
};

const server = http.createServer((req, res) => {
  const p = path.join(HERE, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(HERE) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : 'text/html' });
  fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;
  const want = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  fs.mkdirSync(OUT, { recursive: true });
  for (const [name, params] of Object.entries(SHOTS)) {
    if (want.length && !want.includes(name)) continue;
    const w = params.w || 1280, h = params.h || 720;
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    page.on('pageerror', e => { if (e.message !== 'plan done') console.log(name, 'pageerror', e.message); });
    const qs = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)])).toString();
    await page.goto(`http://127.0.0.1:${port}/scene.html?${qs}`);
    await page.waitForFunction(() => window.__done === true, null, { timeout: 180000 });
    const meta = await page.evaluate(() => window.__meta);
    const data = await page.evaluate(() => document.getElementById('out').toDataURL('image/jpeg', 0.9));
    fs.writeFileSync(path.join(OUT, name + '.jpg'), Buffer.from(data.split(',')[1], 'base64'));
    fs.writeFileSync(path.join(OUT, name + '.json'), JSON.stringify(meta));
    console.log(name, JSON.stringify(meta.objects).slice(0, 160));
    await page.close();
  }
  await browser.close();
  server.close();
})();
