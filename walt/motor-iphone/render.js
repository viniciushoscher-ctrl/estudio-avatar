// Renderiza o painel do iPhone (1920x2160) quadro a quadro e manda direto para o ffmpeg (sem gravar imagens no disco).
// Uso: node render.js eventos.json ini fim fps saida.mp4
// eventos com "telas" (vídeos 10+) usam palco.html; os do vídeo 9 (eventos9.json) usam palco9.html.
const { chromium } = require('playwright'); const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');
(async () => {
  const [evA, iniA, fimA, fpsA, out] = process.argv.slice(2); const ini=+iniA, fim=+fimA, fps=+fpsA;
  const ev = JSON.parse(fs.readFileSync(evA, 'utf8')); const novo = !!ev.telas;
  const ff = spawn('ffmpeg', ['-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-',
    '-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-r',String(fps),out], {stdio:['pipe','inherit','inherit']});
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1920, height: 2160 } });
  pg.on('console', m => { if (m.type() === 'warning' || m.type() === 'error') console.log('[palco]', m.text()); });
  await pg.goto('file://' + path.resolve(__dirname, novo ? 'palco.html' : 'palco9.html')); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(1000);
  if (novo) { await pg.evaluate(e => window.iniciar(e), ev); await pg.evaluate(() => window.imagens()); } else await pg.evaluate(e => window.iniciar(e.eventos, e.resumo), ev);
  const N = Math.round((fim - ini) * fps); const t0 = Date.now();
  for (let i = 0; i < N; i++) {
    await pg.evaluate(t => window.render(t), ini + i / fps);
    const buf = await pg.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 300 === 0) console.log(`${path.basename(out)}: ${i}/${N} (${((Date.now()-t0)/1000/(i+1)).toFixed(2)} s/quadro)`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); console.log('pronto', out);
})();
