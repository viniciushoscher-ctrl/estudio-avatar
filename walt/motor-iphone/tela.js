const { chromium } = require('playwright'); const path=require('path'); const fs=require('fs');
(async()=>{ const ev=JSON.parse(fs.readFileSync('eventos9.json','utf8'));
 const b=await chromium.launch(); const pg=await b.newPage({viewport:{width:1920,height:2160}});
 await pg.goto('file://'+path.resolve(__dirname,'palco9.html')); await pg.evaluate(()=>document.fonts.ready); await pg.waitForTimeout(800);
 await pg.evaluate(e=>window.iniciar(e,[]), [{t:0,op:'show',s:'stolen',top:1},{t:0,op:'tog',k:'sdp',v:1,d:0.01},{t:0,op:'chk',k:'d2',off:['d1']}]);
 await pg.evaluate(()=>{window.render(5); const p=document.getElementById('phone'); p.style.transform='none'; p.style.left='0'; p.style.top='0'; p.style.margin='0'; document.getElementById('pill').style.display='none';});
 await pg.setViewportSize({width:1222,height:2584});
 await (await pg.$('#screen')).screenshot({path:process.argv[2]}); await b.close(); })();
