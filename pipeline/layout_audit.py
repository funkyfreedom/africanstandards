import json,sys,collections
from playwright.sync_api import sync_playwright
L=json.load(open('library.json')); S=json.load(open('standards.json'))
routes=['missing','home','standards','countries','sessions','mechanisms','topics','explore','inventory','about','gaps']
routes+=['sh-%d'%i for i in range(len(L['themes']))]+['h-%d'%i for i in range(len(L['themes']))]
tpc=collections.Counter(t for r in S['recs'] for t in r[9]); routes+=['sp-%d'%t for t in tpc]
routes+=['c-'+a for a in L['countries'] if a in json.load(open('africa.json'))]
routes+=['s-%d'%i for i in range(0,len(L['sessions']),7)]+['m-%d'%i for i in range(len(L['mechs']))]+['t-%d'%i for i in range(0,len(L['topics']),5)]+['y-%d'%i for i in range(len(L['types']))]
JS="""() => {
 const t=document.querySelector('#app').innerText; const out={};
 const bad=t.match(/\\b(undefined|NaN|null)\\b|\\[object/g); if(bad) out.bad=[...new Set(bad)];
 const hs=[...document.querySelectorAll('#app h1,#app h2,#app h3')].map(h=>h.textContent.trim()); const c={}; hs.forEach(h=>c[h]=(c[h]||0)+1); const d=Object.keys(c).filter(k=>c[k]>1); if(d.length) out.dupHead=d;
 if(!document.querySelector('#app h1')) out.noH1=1;
 const W=document.documentElement.clientWidth; const ov=[...document.querySelectorAll('#app *')].filter(e=>{const r=e.getBoundingClientRect(); return r.width>0 && r.right>W+1 && !e.closest('.tlwrap,.tblw,.inv,.timeline')}).slice(0,3).map(e=>e.tagName+'.'+e.className+':'+Math.round(e.getBoundingClientRect().right)); if(ov.length) out.overflow=ov;
 const empty=[...document.querySelectorAll('#app .grid,#app .chips,#app section .wrap')].filter(e=>!e.textContent.trim()).length; if(empty) out.emptyBlocks=empty;
 const dl=[...document.querySelectorAll('#app a[href^="#"]')].map(a=>a.getAttribute('href')).filter(h=>/#[a-z]+-$/.test(h)||h==='#'&&false); if(dl.length) out.badLinks=dl.slice(0,3);
 const imgs=[...document.querySelectorAll('#app img')].filter(i=>i.complete&&i.naturalWidth===0).map(i=>i.src); if(imgs.length) out.brokenImg=imgs.slice(0,3);
 const noalt=[...document.querySelectorAll('img:not([alt])')].length; if(noalt) out.noAlt=noalt;
 const btn=[...document.querySelectorAll('#app button')].filter(b=>!b.textContent.trim()&&!b.getAttribute('aria-label')).length; if(btn) out.unlabeledBtn=btn;
 return out;}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for vw in (1300,390):
        pg=b.new_page(viewport={'width':vw,'height':900}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(2500)
        agg=collections.defaultdict(list)
        for r in routes:
            pg.evaluate(f"location.hash='{r}'"); pg.wait_for_timeout(60)
            o=pg.evaluate(JS)
            for k,v in o.items(): agg[k].append((r,v))
        print('== width',vw,'routes',len(routes),'errors',errs[:3])
        for k,v in agg.items(): print(k,len(v),v[:6])
    b.close()
