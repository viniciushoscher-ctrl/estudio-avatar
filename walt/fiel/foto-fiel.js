// Fotos de conferência: node foto-fiel.js eventos.json pasta t1 t2 ...
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const [evA, dir, ...ts] = process.argv.slice(2); const ev = JSON.parse(fs.readFileSync(evA, 'utf8')); fs.mkdirSync(dir, {recursive:true});
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 3840, height: 2160 } });
  pg.on('pageerror', e => console.log('PAGEERR', e.message)); pg.on('console', m => { if (m.type() === 'error') console.log('CONSOLE', m.text()); });
  await pg.goto('file://' + path.resolve(__dirname, 'palco-fiel.html')); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(800);
  await pg.evaluate(e => window.iniciar(e.eventos, e.resumo, e.tema), ev);
  for (const t of ts) { await pg.evaluate(t => window.render(t), +t); await pg.screenshot({ path: `${dir}/t${(+t).toFixed(1).padStart(6,'0')}.jpg`, type:'jpeg', quality: 80 }); }
  await b.close(); })();
