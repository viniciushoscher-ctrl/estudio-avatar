// Renderiza o palco do iPhone fiel em 3840x2160 quadro a quadro direto para o ffmpeg (motor do vídeo 9, quadro largo).
// Uso: node render-fiel.js eventos.json ini fim fps saida.mp4
const { chromium } = require('playwright'); const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');
(async () => {
  const [evA, iniA, fimA, fpsA, out] = process.argv.slice(2); const ini=+iniA, fim=+fimA, fps=+fpsA;
  const ev = JSON.parse(fs.readFileSync(evA, 'utf8'));
  const ff = spawn('ffmpeg', ['-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-',
    '-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-r',String(fps),out], {stdio:['pipe','inherit','inherit']});
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 3840, height: 2160 } });
  pg.on('console', m => { if (m.type() === 'error') console.log('CONSOLE', m.text()); }); pg.on('pageerror', e => console.log('PAGEERR', e.message));
  await pg.goto('file://' + path.resolve(__dirname, 'palco-fiel.html')); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(800);
  await pg.evaluate(e => window.iniciar(e.eventos, e.resumo, e.tema), ev);
  const N = Math.round((fim - ini) * fps); const t0 = Date.now();
  for (let i = 0; i < N; i++) {
    await pg.evaluate(t => window.render(t), ini + i / fps);
    const buf = await pg.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 600 === 0) console.log(`${out}: ${i}/${N} (${((Date.now()-t0)/1000/(i+1)).toFixed(2)} s/quadro)`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); console.log('pronto', out);
})();
