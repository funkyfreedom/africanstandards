const {JSDOM}=require('jsdom');
JSDOM.fromFile('../site/index.html',{runScripts:'dangerously',resources:'usable',beforeParse(w){w.scrollTo=()=>{};w.fetch=()=>Promise.reject('no fetch on file')}}).then(d=>{
 setTimeout(()=>{const t=d.window.document.querySelector('#app').textContent;console.log(t.length,t.slice(0,80))},1500)});
