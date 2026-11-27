const fs=require('fs');const {JSDOM}=require('jsdom');
const html=fs.readFileSync('../site/index.html','utf8').replace('<script src="library.js"></script>','').replace('<script src="africa.js"></script>','');
const dom=new JSDOM(html,{runScripts:'dangerously',url:'https://x.test/',beforeParse(w){w.fetch=(p)=>Promise.resolve({json:()=>Promise.resolve(JSON.parse(fs.readFileSync('../site/'+p,'utf8')))});w.scrollTo=()=>{};}});
const w=dom.window; w.addEventListener('error',e=>console.log('ERR',e.message));
setTimeout(()=>{ let svg=w.document.querySelector('#map svg').outerHTML;
 const css='<style>path{fill:#3a8f56;stroke:#08391c;stroke-width:.8}path[data-l="0"]{fill:#1d4a2e}path[data-l="4"]{fill:#9be0b0}path.isl{stroke:#e0ae2a;stroke-width:1.2}circle.hit{fill:none}text{font:600 13px sans-serif;fill:#c2d8c8}</style>';
 svg=svg.replace('<svg ','<svg xmlns="http://www.w3.org/2000/svg" style="background:#08391c" ').replace(/(<svg[^>]*>)/,'$1'+css);
 fs.writeFileSync(require('path').join(require('os').tmpdir(),'map.svg'),svg); console.log('ok', (svg.match(/class="isl/g)||[]).length, (svg.match(/<circle/g)||[]).length);
},400);
