// Renderiza telas nativas do iPhone (1170x2532) do motor-iphone para as thumbs.
// Uso: node telas.js base-eventos.json extra-telas.json saida_dir id1[:rolagem] id2 ...
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const [baseA, extraA, out, ...ids] = process.argv.slice(2);
  const D = JSON.parse(fs.readFileSync(baseA, 'utf8'));
  const X = JSON.parse(fs.readFileSync(extraA, 'utf8'));
  Object.assign(D.telas, X.telas || {});
  const palco = path.resolve(__dirname, '../../motor-iphone/palco.html');
  const b = await chromium.launch();
  for (const spec of ids) {
    const [tela, rol] = spec.split(':');
    D.eventos = [{ t: 0, op: 'show', s: tela, top: 1 }].concat(rol ? [{ t: 0, op: 'scroll', y: +rol, d: 0.001 }] : []);
    const pg = await b.newPage({ viewport: { width: 1920, height: 2160 } });
    await pg.goto('file://' + palco); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(600);
    await pg.evaluate(e => window.iniciar(e), D); await pg.evaluate(() => window.imagens());
    await pg.evaluate(() => { window.render(5); const p = document.getElementById('phone'); p.style.transform = 'none'; p.style.left = '0'; p.style.top = '0'; p.style.margin = '0'; document.getElementById('pill').style.display = 'none'; });
    await pg.setViewportSize({ width: 1222, height: 2584 });
    await (await pg.$('#screen')).screenshot({ path: path.join(out, tela + '.png') });
    await pg.close();
  }
  await b.close();
})();
