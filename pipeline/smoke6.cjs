const fs=require('fs');const {JSDOM}=require('jsdom');
const html=fs.readFileSync('../site/index.html','utf8').replace('<script src="library.js"></script>','').replace('<script src="africa.js"></script>','').replace('<script src="standards.js"></script>','');
const dom=new JSDOM(html,{runScripts:'dangerously',url:'https://x.test/',beforeParse(w){w.fetch=(p)=>Promise.resolve({json:()=>Promise.resolve(JSON.parse(fs.readFileSync('../site/'+p,'utf8')))});w.scrollTo=()=>{};w.STD=JSON.parse(fs.readFileSync('../site/standards.json','utf8'));}});
const w=dom.window; w.addEventListener('error',e=>console.log('ERR',e.message));
const go=(h)=>new Promise(r=>{w.location.hash=h;setTimeout(r,80)}); const $=(s)=>w.document.querySelector(s);const $$=(s)=>[...w.document.querySelectorAll(s)];
setTimeout(async()=>{
 console.log('home', $('h1')?.textContent, $$('.domt').length,'domains', $$('.msd').length,'markers', !!$('.cum'), $$('.hb>div').length,'addr rows', $$('.mapbox svg').length,'map');
 console.log('nav', $$('#nav a').map(a=>a.textContent).join(' | '));
 w.document.querySelector('#hq').value='death penalty'; w.document.querySelector('#hs').dispatchEvent(new w.Event('submit',{cancelable:true}));
 await new Promise(r=>setTimeout(r,100)); console.log(w.location.hash, $('.sshead h1')?.textContent, $('#cnt')?.textContent);
 for (const h of ['standards','sh-0','c-GM','about','inventory','topics']) { await go(h); console.log(h, $('h1')?.textContent); }
 fs.writeFileSync(require('path').join(require('os').tmpdir(),'home.html'), w.document.documentElement.outerHTML);
},500);
