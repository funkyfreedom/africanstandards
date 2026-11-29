"""Checks on the generated /caselaw pages: links resolve, quotations are word for word, citation buttons point at the right decision."""
import glob, html, json, os, re, random, collections, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'pipeline', 'out', 'caselaw_data.json')))
D = DATA['decisions']
fail = collections.Counter(); ex = collections.defaultdict(list)
def bad(k, x):
    fail[k] += 1
    if len(ex[k]) < 4: ex[k].append(x)
# texts of all decisions, whitespace-normalised, for quotation checks
ALL = {d['id']: re.sub(r'\s+', ' ', d['pre'] + ' ' + ' '.join(p['t'] for p in d['paras'])) for d in D}
CORPUS = ' '.join(ALL.values()) + ' '.join(' '.join(i['articles'].values()) for i in DATA['instruments'])
pages = glob.glob(os.path.join(ROOT, 'caselaw', '**', 'index.html'), recursive=True)
links = 0
for f in pages:
    h = open(f, encoding='utf-8').read()
    for u in re.findall(r'href="(/[^"#?]*)', h):
        links += 1
        p = os.path.join(ROOT, u.strip('/'), 'index.html') if u.endswith('/') else os.path.join(ROOT, u.lstrip('/'))
        if not os.path.exists(p) and u != '/':
            bad('broken internal link', (os.path.relpath(f, ROOT), u))
    for q in re.findall(r'<blockquote[^>]*>(.*?)</blockquote>', h, re.S):
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', q))).strip().rstrip('…')
        if t and t[:300] not in CORPUS:
            bad('quotation not found in sources', (os.path.relpath(f, ROOT), t[:120]))
    # every paragraph anchor linked from another page must exist
    for u, a in re.findall(r'href="(/caselaw/[^"#]+/)#(p\d+)"', h):
        tgt = os.path.join(ROOT, u.strip('/'), 'index.html')
        if os.path.exists(tgt) and f'id="{a}"' not in open(tgt, encoding='utf-8').read():
            bad('missing paragraph anchor', (u, a))
# citation buttons: the text must be the cited decision's number
url2nums = {}
for d in D:
    pass
n = 0
for f in random.Random(1).sample([p for p in pages if p.count('/caselaw/') and len(os.path.relpath(p, ROOT).split('/')) == 3], 150):
    h = open(f, encoding='utf-8').read()
    m = re.search(r'<script type="application/json" id="cldata">(.*?)</script>', h, re.S)
    if not m: continue
    P = json.loads(m.group(1).replace('<\\/', '</'))
    for k, txt in re.findall(r'<button type="button" class="ct" data-k="([^"]+)"[^>]*>(.*?)</button>', h):
        n += 1
        if k.startswith('d'):
            i = int(re.match(r'd(\d+)', k).group(1))
            num = re.sub(r'\s', '', html.unescape(txt))
            a, b = num.split('/'); b = b[2:] if len(b) == 4 else b
            if f'{int(a)}/{b}' not in D[i]['nums']:
                bad('citation button points at a decision without that number', (os.path.relpath(f, ROOT), txt, D[i]['nums']))
        else:
            arts = [int(x) for x in k[1:].split('-')]
            if not all(re.search(r'\b%d\b' % a, html.unescape(txt)) for a in arts):
                bad('article button text does not contain the article', (os.path.relpath(f, ROOT), txt, arts))
print(f'pages {len(pages)}, internal links {links}, citation buttons checked {n}')
for k, v in fail.items():
    print(f'FAIL {k}: {v}'); [print('   ', e) for e in ex[k]]
if not fail: print('all checks passed')
