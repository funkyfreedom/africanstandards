const fs=require('fs');const {JSDOM}=require('jsdom');
const html=fs.readFileSync('../site/index.html','utf8');
const dom=new JSDOM(html,{runScripts:'dangerously',url:'https://x.test/',beforeParse(w){
 w.fetch=(p)=>Promise.resolve({json:()=>Promise.resolve(JSON.parse(fs.readFileSync('../site/'+p,'utf8')))});
 w.scrollTo=()=>{}; w.onerror=(m)=>console.log('ERR',m);
}});
const w=dom.window; w.addEventListener('error',e=>console.log('ERR',e.message));
const go=(h)=>new Promise(r=>{w.location.hash=h;setTimeout(r,50)});
setTimeout(async()=>{
 const L=JSON.parse(fs.readFileSync('../site/library.json'));
 for(const h of ['home','explore','countries','sessions','mechanisms','topics','about','c-KE','c-EH','s-0','m-0','t-0','y-0','c-ZZ','gaps','h-0','h-20']){
   await go(h); const t=w.document.querySelector('#app').textContent; console.log(h, t.length, t.slice(0,90).replace(/\s+/g,' '));
 }
 await go('explore'); const b=w.document.querySelector('.opt[data-k="c"]'); b.click(); console.log('filter', w.document.querySelector('#cnt').textContent, b.textContent);
 w.document.querySelector('#eq').value='torture'; w.document.querySelector('#eq').dispatchEvent(new w.Event('input')); console.log('search', w.document.querySelector('#cnt').textContent);
},300);
