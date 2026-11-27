import json, re, collections
from tagger import norm as _n, countries_for
norm = lambda s: _n(s or '').lower()
L = json.load(open('site/library.json')); T = [t['n'] for t in L['types']]; TI = {n: i for i, n in enumerate(T)}
F = json.load(open('text/full.json'))
M = json.load(open('uwazi/match.json')); PT = json.load(open('uwazi/pdftext.json'))
DUP = {'Communication 276-06 Endorois v Kenya', 'Communication 377/10: Mendukazi Patricia Monakali v. Republic of South Africa', 'Communication 301-O5 Haregewoin Gabre-Selassie and IHRDA v Ethiopia'}
LANG = {'eng': 'en', 'fra': 'fr', 'por': 'pt', 'ara': 'ar', 'en': 'en', 'fr': 'fr', 'pt': 'pt', 'ar': 'ar', 'spa': 'es', 'swa': 'sw'}
LAB = {'en': 'English', 'fr': 'French', 'pt': 'Portuguese', 'ar': 'Arabic', 'es': 'Spanish', 'sw': 'Swahili'}
def mval(x, *keys):
    for k in keys:
        for v in x['meta'].get(k) or []:
            if v.get('label'): return v['label']
    return None
def year(x):
    y = mval(x, 'year_of_decision', 'year', 'year_of_the_report')
    if y: return y
    ys = re.findall(r'(?<!\d)((?:19|20)\d\d)(?!\d)', x['t'])
    return ys[-1] if ys else None
sess_by = {}
for i, s in enumerate(L['sessions']):
    if s.get('num'): sess_by[(s['num'], s['kind'])] = i
def sess(x):
    out = []
    for k in ('session', 'related_session', 'relevant_session', 'adapoted_at_session', 'related_session__if_applicable_'):
        for v in x['meta'].get(k) or []:
            lab = v.get('label', ''); m = re.search(r'(\d+)', lab)
            if m: 
                kind = 'Extraordinary' if 'extra' in lab.lower() else 'Ordinary'
                if (int(m.group(1)), kind) in sess_by: out.append(sess_by[(int(m.group(1)), kind)])
    return sorted(set(out))
mech_by = {norm(m['n']): i for i, m in enumerate(L['mechs'])}
def mechs(x):
    out = set()
    for k in ('special_mechanisms', 'special_mechanism', 'select'):
        for v in x['meta'].get(k) or []:
            i = mech_by.get(norm(v.get('label')))
            if i is not None: out.add(i)
    return sorted(out)
def typ(x):
    t = x['ty']
    if t == 'State Reports' and 'concluding' in norm(x['t']): return 'Concluding Observations'
    if t == 'Adopted Resolutions': return 'Publications'
    if t == 'Special Mechanisms Reports': return 'Special Mechanisms Reports'
    return t
groups = collections.OrderedDict()
for x in M:
    if x['hit'] is not None or x['t'] in DUP: continue
    if x['ty'] == 'Mission Reports':
        kind = 'fact' if 'fact' in norm(x['t']) else 'promo'
        key = ('M', tuple(x['c']), year(x), kind)
    else: key = ('X', norm(x['t'])[:70])
    groups.setdefault(key, []).append(x)
added = []
for key, xs in groups.items():
    xs.sort(key=lambda x: -len(x['files'])); x = xs[0]
    files = []; seen = set()
    for y in xs:
        for f in y['files']:
            if f[0] not in seen: seen.add(f[0]); files.append(f)
    title = re.sub(r'\s+', ' ', x['t']).strip()
    if title.lower().endswith('.pdf'): title = 'Concluding Observations: Egypt, 7th and 8th Periodic Reports (2005)' if 'egypt' in title else title
    t = typ(x); yr = year(x)
    langs = sorted({LANG.get(f[1], '') for f in files} - {''})
    eng = [f for f in files if LANG.get(f[1]) == 'en'] or files
    text = ' '.join((PT.get(f[0]) or {}).get('text', '') or '' for f in eng[:1])
    doc = {'t': title, 'd': yr or '', 'ty': TI[t], 'u': 'https://achpr-library.uwazi.io/en/entity/' + x['sid'], 'c': list(x['c']), 'tp': [],
           'p': [[f[0], LAB.get(LANG.get(f[1], ''), '')] for f in files], 'l': [l for l in langs if l != 'en'], 'src': 'dl'}
    o = mval(x, 'outcome')
    if o: doc['o'] = o
    s = sess(x); m = mechs(x)
    if s: doc['s'] = s
    if m: doc['m'] = m
    if not doc['c'] and t not in ('Soft Law', 'Publications', 'Study', 'Final Communiqués', 'Special Mechanisms Reports'):
        doc['c'] = countries_for(doc, t, text)['subject']
    if not doc['c'] and t in ('Study', 'Special Mechanisms Reports', 'Soft Law'):
        cs = countries_for(doc, t, text)['subject']
        if len(cs) == 1 and t == 'Study': doc['c'] = cs
    k = len(L['docs']); L['docs'].append(doc); F[str(k)] = {'b': '', 'p': text[:40000]}
    added.append((T[doc['ty']], doc['t'][:80], doc['c'], doc['d'], len(files), len(xs)))
for d in L['docs']:
    pass
L['types'] = [{**t, 'cnt': sum(1 for d in L['docs'] if d['ty'] == i)} for i, t in enumerate(L['types'])]
json.dump(L, open('site/library.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(F, open('text/full.json', 'w'))
print('added', len(added)); print(collections.Counter(a[0] for a in added))
for a in added: print(' ', a)
