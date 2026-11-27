"""Assemble the complete text of every document: page body + full PDF text (English version first)."""
import json, glob, os
L = json.load(open('site/library.json'))
B = json.load(open('text/bodies.json'))
S = json.load(open('text/fullpdf/store.json'))
SITE = 'https://achpr.au.int'
for f in ['text/ar0.json', 'text/ar1.json', 'text/pa0.json', 'text/pa1.json', 'text/pb0.json', 'text/pb1.json']:
    for x in json.load(open(f)):
        u = x['url']; t = x.get('text') or ''
        full = f.startswith('text/ar') or (x.get('pageCount') or 99) <= 6
        if u not in S or (full and len(t) > len(S[u]['text'])):
            S[u] = {'text': t, 'pc': x.get('pageCount'), 'ep': x.get('pageCount') if full else 6, 'ocr': x.get('ocr.pagesOcred')}
for f in ['uwazi/pdftext.json']:
    for u, x in json.load(open(f)).items():
        if u not in S: S[u] = {'text': x.get('text') or '', 'pc': x.get('pageCount'), 'ep': 6, 'ocr': None}
os.makedirs('text/ft', exist_ok=True)
stat = {'docs': 0, 'with_pdf': 0, 'pdf_full': 0, 'pdf_partial': 0, 'pdf_missing': 0, 'chars': 0}
meta = {}
for k, d in enumerate(L['docs']):
    body = (B.get(str(d.get('n'))) or {}).get('b', '') if d.get('n') else ''
    pdfs = d.get('p') or []
    eng = [p for p in pdfs if 'english' in (p[1] or '').lower() or 'eng' in p[0].lower()] or pdfs
    text = ''; status = 'none'
    if eng:
        stat['with_pdf'] += 1
        u = eng[0][0] if eng[0][0].startswith('http') else SITE + eng[0][0]
        x = S.get(u)
        if x:
            text = x['text']; full = (x['ep'] or 0) >= (x['pc'] or 1)
            status = 'full' if full else 'partial'; stat['pdf_full' if full else 'pdf_partial'] += 1
        else: stat['pdf_missing'] += 1; status = 'missing'
    ft = (body + '\n\n' + text).strip()
    open(f'text/ft/{k}.txt', 'w').write(ft)
    meta[k] = status; stat['docs'] += 1; stat['chars'] += len(ft)
json.dump(meta, open('text/ft/_status.json', 'w'))
print(stat)
