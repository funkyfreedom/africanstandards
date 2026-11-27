"""Merge Apify PDF-text exports into text/fullpdf/store.json.
Usage: python3 pipeline/grab.py export1.json [export2.json ...]
"""
import json,glob,os,sys
store='text/fullpdf/store.json'
S=json.load(open(store)) if os.path.exists(store) else {}
n0=len(S)
for f in sys.argv[1:]:
    try: t=json.load(open(f))[0]['text']
    except Exception: continue
    try:
        d=json.loads(t); d=d['items'] if isinstance(d,dict) else d
    except Exception:
        i=t.find('[')
        try: d=json.loads(t[i:t.rfind(']')+1])
        except Exception: continue
    for x in d:
        if not isinstance(x,dict) or 'url' not in x or 'text' not in x: continue
        old=S.get(x['url'])
        if (x.get('extractedPageCount') or 0) >= (x.get('pageCount') or 1) or (old is None):
            if old is None or not old.get('pc') or len(x.get('text') or '')>len(old['text']):
                S[x['url']]={'text':x.get('text') or '','pc':x.get('pageCount'),'ep':x.get('extractedPageCount'),'ocr':x.get('ocr.pagesOcred')}
json.dump(S,open(store,'w'))
print('store',len(S),'(+%d)'%(len(S)-n0), 'full', sum(1 for v in S.values() if v['ep'] and v['pc'] and v['ep']>=v['pc']))
