const fs=require('fs');const {JSDOM}=require('jsdom');
const html=fs.readFileSync('../site/index.html','utf8').replace('<script src="library.js"></script>','').replace('<script src="africa.js"></script>','');
const dom=new JSDOM(html,{runScripts:'dangerously',url:'https://x.test/',beforeParse(w){w.fetch=(p)=>Promise.resolve({json:()=>Promise.resolve(JSON.parse(fs.readFileSync('../site/'+p,'utf8')))});w.scrollTo=()=>{};w.STD=JSON.parse(fs.readFileSync('../site/standards.json','utf8'));}});
const w=dom.window; w.addEventListener('error',e=>console.log('ERR',e.message));
const go=(h)=>new Promise(r=>{w.location.hash=h;setTimeout(r,80)}); const $=(s)=>w.document.querySelector(s);const $$=(s)=>[...w.document.querySelectorAll(s)];
setTimeout(async()=>{
 await go('standards'); console.log('landing', $('h1')?.textContent, $$('.tile').length,'tiles', $$('.msd').length,'markers');
 fs.writeFileSync(require('path').join(require('os').tmpdir(),'tl.svg'), $('.tl').outerHTML.replace('<svg','<svg xmlns="http://www.w3.org/2000/svg" style="background:#fff;font-family:sans-serif"').replace(/var\(--[a-z0-9]+\)/g,'#888'));
 const th=$('a.tile[href^="#sh-"]').getAttribute('href'); await go(th.slice(1));
 console.log(th, $('h1').textContent, $('#scnt').textContent, $$('.rec').length, 'recs', $$('.stdr').length,'std rows', $$('[data-sa]').length,'addr chips');
 $('[data-sa]').click(); console.log('addr filter', $('#scnt').textContent);
 $('.stdr[data-sstd]').click(); console.log('+std filter', $('#scnt').textContent);
 $('#sclr').click(); const y=$('.yhit:last-of-type'); y.dispatchEvent(new w.MouseEvent('click',{bubbles:true})); console.log('year', $('#scnt').textContent);
 await go('sp-'+$$('a.tile').length); 
 await go('standards'); const tp=$('a.tile[href^="#sp-"]').getAttribute('href'); await go(tp.slice(1)); console.log(tp,$('h1').textContent,$('#scnt').textContent);
 await go('h-0'); console.log('theme link', $('a[href="#sh-0"]')?.textContent);
 console.log($$('.rec')[0]?.textContent.replace(/\s+/g,' ').slice(0,300));
},500);
