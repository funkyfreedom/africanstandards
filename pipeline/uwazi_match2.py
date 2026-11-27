import json, re, collections, difflib
from tagger import norm as _norm, count_countries
norm = lambda s: _norm(s or '').lower()
L = json.load(open('site/library.json')); T = [t['n'] for t in L['types']]
F = json.load(open('text/full.json'))
U = json.load(open('uwazi/all.json'))
TPL={'696774e562858f6e9401ee47':'Decisions on Communications','6aa82981353597197afa53c2':'State Reports','6a7350f07e9d923464669df7':'Final Communiqués','6982d2467b1fa8766605bb62':'Sessions','5bfbb1a0471dd0fc16ada146':'Adopted Resolutions','69677578c5dbaee9e8786f81':'Mission Reports','69675238e621bb9ee7b487b8':'Country','696773bb9c06191a17aade14':'Activity Reports','696772cdeb580502aec097b0':'Special Mechanisms Reports','6a2010f86d591bee3b5079fa':'Soft Law','696774605d4964d521b63155':'Intersession Activity Reports','6a2023ad90b223a5f389ad88':'Study'}
POOL = {'Decisions on Communications': ['Decisions on Communications'], 'State Reports': ['State Reports', 'Concluding Observations'], 'Final Communiqués': ['Final Communiqués', 'Communiqués', 'Press Releases'],
        'Adopted Resolutions': ['Adopted Resolutions'], 'Mission Reports': ['Mission Reports'], 'Activity Reports': ['Activity Reports'], 'Special Mechanisms Reports': ['Special Mechanisms Reports', 'Reports', 'Publications', 'Study', 'Working Documents', 'Soft Law'],
        'Soft Law': ['Soft Law', 'Protocol', 'Charter', 'Treaty', 'Convention', 'Policies', 'Special Mechanisms Reports'], 'Intersession Activity Reports': ['Intersession Activity Reports'], 'Study': ['Study', 'Publications', 'Special Mechanisms Reports', 'Reports', 'Working Documents']}
A3 = {}
import pycountry
for a2 in L['countries']:
    try: A3[pycountry.countries.get(alpha_2=a2).alpha_3] = a2
    except Exception: pass
A3['ESH'] = 'EH'; A3['SWZ'] = 'SZ'
NUM = re.compile(r'(?<![\d/])(\d{1,3})\s*[/_-]\s*((?:19|20)?\d{2})(?![\d/])')
ck = lambda a, b: f'{int(a)}/{b[-2:]}'
ORD = lambda s: set(int(x) for x in re.findall(r'\b(\d{1,3})\s*(?:st|nd|rd|th|er|e|ème|eme)\b', norm(s)))
ORD1 = lambda s: (re.findall(r'\b(\d{1,3})\s*(?:st|nd|rd|th|er|e|ème|eme)\b', norm(s)) or [None])[0]
YRS = lambda s: set(int(x) for x in re.findall(r'(?<!\d)((?:19|20)\d\d)(?!\d)', s))
lib_comm = collections.defaultdict(set)
for k, d in enumerate(L['docs']):
    if T[d['ty']] != 'Decisions on Communications': continue
    for a, b in NUM.findall(d['t']) or NUM.findall(F[str(k)]['b'][:1200] + ' ' + F[str(k)]['p'][:2000])[:4]: lib_comm[ck(a, b)].add(k)
lib_res = collections.defaultdict(set)
for k, d in enumerate(L['docs']):
    for m in re.finditer(r'Res\.?\s*(\d{1,3})', d['t']): lib_res[int(m.group(1))].add(k)
nt = {k: norm(d['t']) for k, d in enumerate(L['docs'])}
bytype = collections.defaultdict(list)
for k, d in enumerate(L['docs']): bytype[T[d['ty']]].append(k)
def countries(r):
    out = set()
    for key in ('related_country', 'hosting_country'):
        for v in r['metadata'].get(key, []) or []:
            a3 = (v.get('icon') or {}).get('_id'); 
            if a3 in A3: out.add(A3[a3])
    if not out:
        cc = count_countries(r['title'])
        if cc: out = {max(cc, key=cc.get)}
    return out
def sim(a, b): return difflib.SequenceMatcher(None, a, b).ratio()
def best(t, pool, need_ord=True):
    n = norm(t); o = ORD(t); b = (0, None)
    for k in pool:
        if need_ord and o and ORD(L['docs'][k]['t']) and ORD(L['docs'][k]['t']) != o: continue
        s = difflib.SequenceMatcher(None, n, nt[k]); 
        if s.quick_ratio() < b[0] or s.quick_ratio() < .6: continue
        r = s.ratio()
        if r > b[0]: b = (r, k)
    return b
out = []
for r in U:
    ty = TPL.get(r['template'])
    if ty in ('Country', 'Sessions'): continue
    t = re.sub(r'\s+', ' ', r['title']).strip(); cs = countries(r); hit = None; how = ''
    pool = [k for tt in POOL[ty] for k in bytype.get(tt, [])]
    if ty == 'Decisions on Communications':
        for a, b in NUM.findall(t):
            if ck(a, b) in lib_comm: hit = min(lib_comm[ck(a, b)]); how = 'number'; break
        if hit is None:
            sc, k = best(re.sub(r'^Communications?\s*[\d/ _-]+[:\-–]?\s*', '', t), pool, False)
            if sc >= .72 and (not cs or set(L['docs'][k]['c']) & cs): hit = k; how = f'names {sc:.2f}'
    elif ty == 'Adopted Resolutions':
        m = re.search(r'Res\.?\s*(\d{1,3})', t + ' ' + json.dumps(r['metadata'].get('resolution_code', '')))
        if m and int(m.group(1)) in lib_res: hit = min(lib_res[int(m.group(1))]); how = 'res number'
    elif ty == 'Activity Reports':
        o = ORD(t)
        for k in pool:
            if o and ORD(L['docs'][k]['t']) == o: hit = k; how = 'report number'; break
    elif ty == 'Final Communiqués':
        o = ORD1(t); ex = 'extra' in norm(t)
        for k in pool:
            if o and ORD1(L['docs'][k]['t']) == o and ('extra' in nt[k]) == ex and 'communiqu' in nt[k]: hit = k; how = 'session number'; break
    elif ty in ('Mission Reports', 'State Reports'):
        ys = YRS(t + ' ' + json.dumps(r['metadata'].get('year', '') or r['metadata'].get('year_of_the_report', '')))
        cand = [k for k in pool if cs & set(L['docs'][k]['c'] or count_countries(L['docs'][k]['t']).keys())]
        for k in sorted(cand, key=lambda k: -sim(norm(t), nt[k])):
            ly = YRS(L['docs'][k]['t'] + ' ' + (L['docs'][k]['d'] or '')[:4])
            if ty == 'Mission Reports' and ys and ly and not any(abs(a - b) <= 1 for a in ys for b in ly): continue
            if ty == 'State Reports':
                o1, o2 = ORD(t), ORD(L['docs'][k]['t'])
                co1, co2 = 'concluding' in norm(t), 'concluding' in nt[k]
                if co1 != co2: continue
                if o1 and o2 and not (o1 & o2): continue
                if not o1 and not o2 and ys and ly and not (ys & ly) and sim(norm(t), nt[k]) < .85: continue
                if (not o1 or not o2) and sim(norm(t), nt[k]) < .55: continue
            hit = k; how = 'country+year'; break
    if hit is None and ty not in ('Decisions on Communications', 'Activity Reports'):
        sc, k = best(t, pool)
        if sc >= .82: hit = k; how = f'title {sc:.2f}'
    files = [(f'https://achpr-library.uwazi.io/api/files/{x["filename"]}', x.get('language', ''), x.get('originalname', '')) for x in r.get('documents', []) + r.get('attachments', []) if x.get('filename')]
    link = [v.get('value', {}).get('url') for key in r['metadata'] if key.startswith('link') for v in (r['metadata'][key] or []) if isinstance(v.get('value'), dict)]
    out.append({'sid': r['sharedId'], 'ty': ty, 't': t, 'c': sorted(cs), 'hit': hit, 'how': how, 'files': files, 'link': [x for x in link if x], 'meta': r['metadata']})
json.dump(out, open('uwazi/match.json', 'w'))
c = collections.Counter((x['ty'], x['hit'] is not None) for x in out)
for ty in sorted({x['ty'] for x in out}): print(f"{ty:30} matched {c[(ty, True)]:4}  new {c[(ty, False)]:4}")
