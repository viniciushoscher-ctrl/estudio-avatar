// Thumbs 1280x720 do método parasita. Uso: node thumbs.js pasta_recortes pasta_telas saida [só_esta]
const { chromium } = require('playwright'); const path = require('path');
const [C, T, OUT, SO] = process.argv.slice(2);
const im = (f, st) => `<img src="file://${path.resolve(C, f)}" style="position:absolute;${st}">`;
const tl = (f, st) => `<img src="file://${path.resolve(T, f)}" style="position:absolute;${st}">`;
const seta = (st, cor = '#E8212B', rot = 0, w = 260) => `<svg viewBox="0 0 200 120" style="position:absolute;width:${w}px;${st};transform:rotate(${rot}deg);filter:drop-shadow(0 6px 10px rgba(0,0,0,.35))"><path d="M10 60 Q80 10 150 55" stroke="${cor}" stroke-width="16" fill="none" stroke-linecap="round"/><path d="M128 25 L180 66 L118 86 Z" fill="${cor}"/></svg>`;
const setaReta = (st, cor, rot, w) => `<svg viewBox="0 0 200 80" style="position:absolute;width:${w}px;${st};transform:rotate(${rot}deg);filter:drop-shadow(0 8px 12px rgba(0,0,0,.45))"><path d="M0 28 H130 V0 L200 40 L130 80 V52 H0 Z" fill="${cor}" stroke="#fff" stroke-width="5"/></svg>`;
const S = {
 // 1. Payette "7 iPhone Settings" — fundo escuro, texto verde grosso, celular com alerta, seta verde
 'p01-7-settings': `<div style="position:absolute;inset:0;background:radial-gradient(#2a2a2a 1px,transparent 1.5px) 0 0/9px 9px,#151515"></div>
   ${im('w14-analytics.png', 'height:922px;left:88px;top:-38px')}
   <div style="position:absolute;left:26px;top:8px;width:640px;font:900 128px/0.98 Montserrat;color:#3BF13B;text-shadow:3.0px 0.0px 0 #0b5d0b,2.6px 1.5px 0 #0b5d0b,1.5px 2.6px 0 #0b5d0b,0.0px 3.0px 0 #0b5d0b,-1.5px 2.6px 0 #0b5d0b,-2.6px 1.5px 0 #0b5d0b,-3.0px 0.0px 0 #0b5d0b,-2.6px -1.5px 0 #0b5d0b,-1.5px -2.6px 0 #0b5d0b,-0.0px -3.0px 0 #0b5d0b,1.5px -2.6px 0 #0b5d0b,2.6px -1.5px 0 #0b5d0b,0 7px 0 #063806,0 12px 24px rgba(0,0,0,.6);letter-spacing:-3px">Turn Off<br>These 7<br>iPhone<br>Settings</div>
   ${setaReta('left:520px;top:130px', '#3BF13B', 35, 190)}`,
 // 2. ThioJoe "13 Settings" — chave OFF vermelha gigante, Walt apontando, fundo ciano
 'p02-13-settings': `<div style="position:absolute;inset:0;background:linear-gradient(120deg,#7ff3f6,#c9e9ff 55%,#7fd7ff);border:14px solid #11c4e6;box-sizing:border-box"></div>
   ${im('w16-home.png', 'height:1152px;left:-262px;top:-288px')}
   <div style="position:absolute;left:20px;top:150px;width:590px;height:250px;border-radius:125px;background:#E5161F;border:12px solid #fff;box-shadow:0 14px 30px rgba(0,0,0,.35)"><div style="position:absolute;left:36px;top:6px;font:400 214px/1 Anton;color:#fff;letter-spacing:4px">OFF</div><div style="position:absolute;right:16px;top:16px;width:194px;height:194px;border-radius:97px;background:#fff;box-shadow:0 4px 12px rgba(0,0,0,.3)"></div></div>
   `,
 // 3. Spencer "TURN OFF!" — fundo claro, texto vermelho, topo do celular com ponto laranja circulado, Walt espantado
 'p03-listening': `<div style="position:absolute;inset:0;background:linear-gradient(180deg,#f4ede6,#e8ddd2)"></div>
   ${im('w13.png', 'height:922px;left:-150px;top:-32px')}
   <div style="position:absolute;left:60px;top:470px;width:1000px;height:420px;border-radius:120px;background:#1d1d1f;padding:22px;box-sizing:border-box;box-shadow:0 -10px 40px rgba(0,0,0,.35)"><div style="width:100%;height:100%;border-radius:100px;overflow:hidden;position:relative">${tl('home-dot.png', 'width:956px;left:0;top:0')}</div></div>
   <div style="position:absolute;left:655px;top:491px;width:120px;height:120px;border-radius:60px;border:9px solid #E8212B;box-sizing:border-box"></div>
   <div style="position:absolute;left:40px;top:40px;font:900 150px/0.92 Montserrat;color:#D81F26;letter-spacing:-4px">TURN<br>OFF!</div>
   ${seta('left:330px;top:300px', '#D81F26', 30, 330)}`,
 // 4. Payette "iOS 26 Settings" — texto verde-água/amarelo, celular com alerta de carregamento, seta vermelha
 'p04-ios27': `<div style="position:absolute;inset:0;background:linear-gradient(135deg,#0d3b33,#06201b)"></div>
   ${im('w15-charge.png', 'height:952px;left:127px;top:-96px')}
   <div style="position:absolute;left:18px;top:4px;width:720px;font:900 132px/0.97 Montserrat;color:#43F2B5;text-shadow:3.0px 0.0px 0 #06372a,2.6px 1.5px 0 #06372a,1.5px 2.6px 0 #06372a,0.0px 3.0px 0 #06372a,-1.5px 2.6px 0 #06372a,-2.6px 1.5px 0 #06372a,-3.0px 0.0px 0 #06372a,-2.6px -1.5px 0 #06372a,-1.5px -2.6px 0 #06372a,-0.0px -3.0px 0 #06372a,1.5px -2.6px 0 #06372a,2.6px -1.5px 0 #06372a,0 7px 0 #032018,0 14px 30px rgba(0,0,0,.6);letter-spacing:-4px">Turn <span style="color:#FFE135">Off</span><br>These<br>iOS <span style="color:#FFE135">27</span><br>Settings</div>
   ${setaReta('left:560px;top:330px', '#E8212B', 20, 260)}`,
 // 5. Brandon Butch "First 13 Things" — celular à esquerda, painel roxo inclinado à direita
 'p05-first-13': `<div style="position:absolute;inset:0;background:linear-gradient(180deg,#d8d2cc,#b9b1aa)"></div>
   ${im('w15-hello.png', 'height:998px;left:-512px;top:-109px')}
   <div style="position:absolute;left:780px;top:0;width:520px;height:720px;background:linear-gradient(160deg,#7d45c9,#5b2aa6);clip-path:polygon(18% 0,100% 0,100% 100%,0 100%)"></div>
   <div style="position:absolute;left:850px;top:70px;width:430px;text-align:center;font:600 90px/1 Inter;color:#fff;letter-spacing:-2px">iPhone 17</div>
   <div style="position:absolute;left:890px;top:190px;width:360px;height:3px;background:rgba(255,255,255,.5)"></div>
   <div style="position:absolute;left:850px;top:240px;width:430px;text-align:center;font:400 104px/1.06 Oswald;color:#fff">FIRST 13<br>THINGS<br>TO DO!</div>`,
 // 6. Payette "TRACKED" — tela dividida verde/vermelha, duas telas iniciais, ponto laranja no rastreado
 'p06-15-signs': `<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:#2BE52B"></div><div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:#F01414"></div>
   <div style="position:absolute;left:0;top:0;width:1280px;height:118px;background:#fff"></div><div style="position:absolute;left:632px;top:0;width:16px;height:720px;background:#111"></div>
   <div style="position:absolute;left:0;top:0;width:632px;text-align:center;font:400 112px/118px Anton;color:#111">NOT TRACKED</div>
   <div style="position:absolute;left:648px;top:0;width:632px;text-align:center;font:400 112px/118px Anton;color:#111">TRACKED</div>
   <div style="position:absolute;left:70px;top:150px;width:500px;height:640px;border-radius:70px;background:#1d1d1f;padding:14px;box-sizing:border-box;overflow:hidden"><div style="border-radius:58px;overflow:hidden;height:900px">${tl('home.png', 'position:relative;width:472px')}</div></div>
   <div style="position:absolute;left:710px;top:150px;width:500px;height:640px;border-radius:70px;background:#1d1d1f;padding:14px;box-sizing:border-box;overflow:hidden"><div style="border-radius:58px;overflow:hidden;height:900px">${tl('home-dot.png', 'position:relative;width:472px')}</div></div>
   <div style="position:absolute;left:1000px;top:155px;width:80px;height:80px;border-radius:40px;border:7px solid #fff"></div>
   ${setaReta('left:1090px;top:118px', '#E8212B', 120, 130)}
   ${im('w20.png', 'height:300px;left:-215px;top:430px')}`,
 // 7. Trevor "Tracking & Listening" — azul-claro, texto preto, celular com Locais Importantes, seta vermelha
 'p07-tracking-listening': `<div style="position:absolute;inset:0;background:#fff"></div><div style="position:absolute;left:14px;top:14px;right:14px;bottom:14px;border-radius:40px;background:#cfe2f7"></div>
   ${im('w17-sig.png', 'height:822px;left:527px;top:-27px')}
   <div style="position:absolute;left:40px;top:40px;width:150px;height:150px;border-radius:34px;background:#111;display:flex;align-items:center;justify-content:center"><svg viewBox="0 0 24 24" width="96" height="96"><path d="M21 3 3 10.5l7.5 2.4L13 21z" fill="#fff"/></svg></div>
   <div style="position:absolute;left:40px;top:230px;width:640px;font:800 104px/1.06 Montserrat;color:#111;letter-spacing:-3px">Your iPhone<br>is Tracking<br>&amp; Listening</div>
   ${seta('left:640px;top:40px', '#E8212B', 40, 230)}`,
 // 8. Howfinity "ERASE & RESET" — fundo verde-azulado, letras brancas itálicas, celular "hello"
 'p08-reset': `<div style="position:absolute;inset:0;background:linear-gradient(135deg,#1fb7b1,#0f8f93)"></div>
   ${im('w19-hello.png', 'height:1075px;left:-296px;top:-11px')}
   <div style="position:absolute;left:20px;top:40px;width:520px;text-align:center;font:italic 400 160px/1.0 Anton;color:#fff;text-shadow:0 8px 20px rgba(0,0,0,.35);transform:skewX(-8deg)">ERASE<br><span style="font-size:120px">&amp;</span><br>RESET</div>
   ${seta('left:400px;top:300px', '#fff', 10, 220)}
   <div style="position:absolute;right:0;top:0;background:#E8212B;color:#fff;font:800 40px Montserrat;padding:10px 22px">NEW</div>`,
 // 9. Payette "SYSTEM SERVICES" — fundo azul escuro, texto branco à esquerda, Walt desconfiado com o celular
 'p09-system-services': `<div style="position:absolute;inset:0;background:radial-gradient(circle at 70% 40%,#2c4f7a,#0b1626 70%)"></div>
   ${im('w18-sys.png', 'height:1075px;left:-186px;top:-30px')}
   <div style="position:absolute;left:24px;top:24px;width:520px;font:400 122px/1.0 Oswald;font-weight:700;color:#fff;text-shadow:0 6px 0 #000,0 10px 24px rgba(0,0,0,.7)">Turn Off<br>These<br>iPhone<br>System<br>Services</div>`,
 // 10. Payette "SCARY Privacy" — citação grande em serifa, Walt desconfiado, selo iOS 27
 'p10-scary-privacy': `<div style="position:absolute;inset:0;background:linear-gradient(90deg,#3a2a1e,#6b5440 60%,#8a7058)"></div>
   ${im('w20.png', 'height:1075px;left:-180px;top:-20px')}
   <div style="position:absolute;left:34px;top:30px;width:520px;font:400 88px/1.04 'Alfa Slab One';color:#fff;text-shadow:0 6px 16px rgba(0,0,0,.7)">“They see<br>everything<br>you do.”</div>
   <div style="position:absolute;left:24px;top:480px;width:610px;height:160px;border-radius:26px;background:rgba(0,0,0,.55);display:flex;align-items:center">
     <div style="width:140px;height:140px;margin:0 26px;border-radius:32px;background:linear-gradient(160deg,#9ad0ff,#2f6fd8);display:flex;align-items:center;justify-content:center;font:800 78px Inter;color:rgba(255,255,255,.9)">27</div>
     <div style="font:700 38px/1.15 'Roboto Slab';color:#fff">iPhone Privacy<br>Settings To Turn <span style="color:#FF6A1A">Off</span></div></div>`,
};
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1280, height: 720 } });
  for (const [k, h] of Object.entries(S)) {
    if (SO && k !== SO) continue;
    const f = path.join(OUT, '_' + k + '.html'); require('fs').writeFileSync(f, `<html><body style="margin:0;width:1280px;height:720px;overflow:hidden;position:relative">${h}</body></html>`);
    await pg.goto('file://' + path.resolve(f));
    await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(400);
    await pg.screenshot({ path: path.join(OUT, k + '.jpg'), type: 'jpeg', quality: 92 });
  }
  await b.close();
})();
