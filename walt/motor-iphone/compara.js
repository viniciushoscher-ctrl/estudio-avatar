// Tela do iPhone em pixels nativos (1170x2532), sem moldura, para comparar lado a lado com a gravação real.
// Uso: node compara.js eventos.json tela saida.png [rolagem_px]
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const [evA, tela, out, rol] = process.argv.slice(2); const D = JSON.parse(fs.readFileSync(evA, 'utf8'));
  D.eventos = [{ t: 0, op: 'show', s: tela, top: 1 }].concat(rol ? [{ t: 0, op: 'scroll', y: +rol, d: 0.001 }] : []);
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1920, height: 2160 } });
  await pg.goto('file://' + path.resolve(__dirname, 'palco.html')); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(800);
  await pg.evaluate(e => window.iniciar(e), D); await pg.evaluate(() => window.imagens());
  await pg.evaluate(() => { window.render(5); const p = document.getElementById('phone'); p.style.transform = 'none'; p.style.left = '0'; p.style.top = '0'; p.style.margin = '0'; document.getElementById('pill').style.display = 'none'; });
  await pg.setViewportSize({ width: 1222, height: 2584 });
  await (await pg.$('#screen')).screenshot({ path: out }); await b.close();
})();
