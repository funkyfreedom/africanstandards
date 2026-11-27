const fs=require('fs');const {JSDOM}=require('jsdom');
const html=fs.readFileSync('../site/index.html','utf8').replace('<script src="library.js"></script>','').replace('<script src="africa.js"></script>','');
const dom=new JSDOM(html,{runScripts:'dangerously',url:'https://x.test/',beforeParse(w){w.fetch=(p)=>Promise.resolve({json:()=>Promise.resolve(JSON.parse(fs.readFileSync('../site/'+p,'utf8')))});w.scrollTo=()=>{};}});
const w=dom.window; w.addEventListener('error',e=>console.log('ERR',e.message));
const go=(h)=>new Promise(r=>{w.location.hash=h;setTimeout(r,60)}); const $=(s)=>w.document.querySelector(s);
setTimeout(async()=>{
 for (const c of ['GM','SN','RW','SZ','MW']) { await go('c-'+c); const h=$('.host'); console.log(c, h? h.querySelector('.lede:last-of-type')?.textContent.slice(0,200).replace(/\s+/g,' ') : 'no host section', '| groups', h? h.querySelectorAll('details.grp').length:0); }
 await go('explore'); const v=[...w.document.querySelectorAll('.opt[data-k="v"]')].slice(0,3).map(b=>b.textContent); const s=[...w.document.querySelectorAll('.opt[data-k="src"]')].map(b=>b.textContent); console.log('venue facet',v,'source',s);
 w.document.querySelector('.opt[data-k="src"][data-v="dl"]').click(); console.log('dl filter', $('#cnt').textContent, $('.entry .tag.dl')?.textContent, $('.entry .links a:last-child')?.textContent);
},400);
