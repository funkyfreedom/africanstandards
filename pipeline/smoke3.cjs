const fs=require('fs');const {JSDOM}=require('jsdom');
const html=fs.readFileSync('../site/index.html','utf8').replace('<script src="library.js"></script>','').replace('<script src="africa.js"></script>','');
const dom=new JSDOM(html,{runScripts:'dangerously',url:'https://x.test/',beforeParse(w){
 w.fetch=(p)=>Promise.resolve({json:()=>Promise.resolve(JSON.parse(fs.readFileSync('../site/'+p,'utf8')))});
 w.scrollTo=()=>{}; w.URL.createObjectURL=()=> 'blob:x';
}});
const w=dom.window; w.addEventListener('error',e=>console.log('ERR',e.message));
const go=(h)=>new Promise(r=>{w.location.hash=h;setTimeout(r,60)});
const $=(s)=>w.document.querySelector(s);
setTimeout(async()=>{
 for(const h of ['home','explore','countries','sessions','mechanisms','topics','about','c-KE','c-SN','c-GM','c-SZ','c-CG','s-0','m-0','t-0','t-30','y-0','gaps','h-0','inventory']){
   await go(h); const t=$('#app').textContent; console.log(h, t.length, t.slice(0,80).replace(/\s+/g,' '));
 }
 await go('c-SN'); const before=$('#app').querySelectorAll('.entry').length; $('[data-also]').click(); await new Promise(r=>setTimeout(r,30)); console.log('SN also toggle', before, '->', $('#app').querySelectorAll('.entry').length, $('.cty.also')?.textContent);
 await go('explore'); console.log('explore', $('#cnt').textContent); $('[data-tsrc="f"]').click(); console.log('tsrc f on', $('[data-tsrc="f"]').className, $('.tag.of')?'has official':'no official');
 const o=[...w.document.querySelectorAll('.opt[data-k="tp"]')][0]; o.click(); console.log('topic filter', $('#cnt').textContent, o.textContent);
 await go('topics'); console.log('topic tiles', w.document.querySelectorAll('.tile').length);
 await go('inventory'); console.log('inv', $('#icnt').textContent); $('[data-ist="Missing"]').click(); console.log('missing', $('#icnt').textContent); $('#iq').value='Egypt'; $('#iq').dispatchEvent(new w.Event('input')); console.log('egypt missing', $('#icnt').textContent); $('#icsv').click(); console.log('csv ok');
},400);
