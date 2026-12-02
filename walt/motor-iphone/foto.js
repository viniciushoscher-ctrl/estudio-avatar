// Fotos do palco em resolução real para conferir. Uso: node foto.js eventos.json t1,t2,... saida_prefixo
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [evArq, tempos, pref] = process.argv.slice(2);
  const ev = JSON.parse(fs.readFileSync(evArq, 'utf8')); const novo = !!ev.telas;
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1920, height: 2160 } });
  pg.on('console', m => { if (m.type() === 'warning' || m.type() === 'error') console.log('[palco]', m.text()); });
  await pg.goto('file://' + path.resolve(__dirname, novo ? 'palco.html' : 'palco9.html'));
  await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(800);
  if (novo) { await pg.evaluate(e => window.iniciar(e), ev); await pg.evaluate(() => window.imagens()); } else await pg.evaluate(e => window.iniciar(e.eventos, e.resumo), ev);
  for (const t of tempos.split(',').map(Number)) {
    await pg.evaluate(t => window.render(t), t);
    await pg.screenshot({ path: `${pref}-${t}.jpg`, type: 'jpeg', quality: 88 });
  }
  await b.close();
})();
