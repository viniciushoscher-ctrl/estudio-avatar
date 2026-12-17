// Alerta do iOS 26 por cima de uma tela nativa (1170x2532). Uso: node alerta.js tela.png saida.png '{"t":"..","m":"..","b":["A","B"],"azul":0}'
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const [tela, out, js] = process.argv.slice(2); const A = JSON.parse(js);
  const bts = A.b.map((x, i) => `<div style="height:132px;border-radius:66px;margin-top:22px;display:flex;align-items:center;justify-content:center;font:600 50px Inter;${i === (A.azul ?? -1) ? 'background:#0A84FF;color:#fff' : 'background:rgba(120,120,128,.32);color:' + (x.startsWith('!') ? '#FF453A' : '#fff')}">${x.replace('!', '')}</div>`).join('');
  const html = `<html><body style="margin:0;width:1170px;height:2532px;position:relative;background:url('file://${path.resolve(tela)}');background-size:cover">
  <div style="position:absolute;inset:0;background:rgba(0,0,0,.45)"></div>
  <div style="position:absolute;left:130px;right:130px;top:${A.top || 1050}px;background:rgba(44,44,46,.97);border-radius:80px;padding:70px 60px 50px;color:#fff;text-align:center;box-shadow:0 30px 80px rgba(0,0,0,.6)">
   <div style="font:700 54px Inter;line-height:1.25">${A.t}</div><div style="font:400 46px Inter;line-height:1.35;margin:24px 0 30px;color:#ddd">${A.m || ''}</div>${bts}</div></body></html>`;
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1170, height: 2532 } });
  const f = out + '.html'; require('fs').writeFileSync(f, html); await pg.goto('file://' + path.resolve(f)); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(300);
  await pg.screenshot({ path: out }); await b.close(); require('fs').unlinkSync(f);
})();
