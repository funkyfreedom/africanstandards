import json, re, collections, difflib
from tagger import norm
L = json.load(open('site/library.json')); T = [t['n'] for t in L['types']]
F = json.load(open('text/full.json'))
U = json.load(open('uwazi/all.json'))
TPL={'696774e562858f6e9401ee47':'Decisions on Communications','6aa82981353597197afa53c2':'State Reports','6a7350f07e9d923464669df7':'Final Communiqués','6982d2467b1fa8766605bb62':'Sessions','5bfbb1a0471dd0fc16ada146':'Adopted Resolutions','69677578c5dbaee9e8786f81':'Mission Reports','69675238e621bb9ee7b487b8':'Country','696773bb9c06191a17aade14':'Activity Reports','696772cdeb580502aec097b0':'Special Mechanisms','6a2010f86d591bee3b5079fa':'Soft Law','696774605d4964d521b63155':'Intersession Activity Reports','6a2023ad90b223a5f389ad88':'Studies'}
NUM = re.compile(r'(?<![\d/])(\d{1,3})\s*[/_-]\s*((?:19|20)?\d{2})(?![\d/])')
ck = lambda a, b: f'{int(a)}/{b[-2:]}'
lib_comm = collections.defaultdict(set)
for k, d in enumerate(L['docs']):
    if T[d['ty']] != 'Decisions on Communications': continue
    for a, b in NUM.findall(d['t']) or NUM.findall(F[str(k)]['b'][:1200] + ' ' + F[str(k)]['p'][:2000])[:4]: lib_comm[ck(a, b)].add(k)
lib_res = collections.defaultdict(set)
for k, d in enumerate(L['docs']):
    for m in re.finditer(r'Res\.?\s*(\d{1,3})', d['t']): lib_res[int(m.group(1))].add(k)
ntitles = {k: norm(d['t']) for k, d in enumerate(L['docs'])}
bytype = collections.defaultdict(list)
for k, d in enumerate(L['docs']): bytype[T[d['ty']]].append(k)
def best_title(t, pool):
    nt = norm(t); best = (0, None)
    for k in pool:
        r = difflib.SequenceMatcher(None, nt, ntitles[k]).quick_ratio()
        if r > best[0] - 0.0 and r > 0.6:
            r = difflib.SequenceMatcher(None, nt, ntitles[k]).ratio()
            if r > best[0]: best = (r, k)
    return best
res = []
for r in U:
    ty = TPL.get(r['template']); 
    if ty in ('Country', 'Sessions'): continue
    t = r['title']; hit = None; how = ''
    if ty == 'Decisions on Communications':
        ks = [ck(a, b) for a, b in NUM.findall(t)]
        for kk in ks:
            if kk in lib_comm: hit = min(lib_comm[kk]); how = 'number ' + kk; break
        if not hit and not ks: how = 'no number'
    elif ty == 'Adopted Resolutions':
        m = re.search(r'Res\.?\s*(\d{1,3})', t + ' ' + json.dumps(r['metadata'].get('resolution_code', '')))
        if m and int(m.group(1)) in lib_res: hit = min(lib_res[int(m.group(1))]); how = 'res ' + m.group(1)
    if hit is None:
        pool = bytype.get({'Final Communiqués': 'Final Communiqués', 'Soft Law': 'Soft Law', 'Studies': 'Special Mechanisms Reports'}.get(ty, ty), []) or range(len(L['docs']))
        sc, k = best_title(t, pool)
        if sc < 0.8 and pool is not range(len(L['docs'])): sc2, k2 = best_title(t, range(len(L['docs'])));
        else: sc2, k2 = 0, None
        if sc2 > sc: sc, k = sc2, k2
        if sc >= 0.8: hit = k; how = f'title {sc:.2f}'
    res.append({'sid': r['sharedId'], 'ty': ty, 't': t, 'hit': hit, 'how': how})
json.dump(res, open('uwazi/match.json', 'w'))
c = collections.Counter((x['ty'], x['hit'] is not None) for x in res)
for ty in sorted({x['ty'] for x in res}): print(f"{ty:32} in library {c[(ty, True)]:4}  not {c[(ty, False)]:4}")
import random; random.seed(3)
for x in random.sample([x for x in res if x['hit'] is None], 25): print(' NEW', x['ty'][:14], '|', x['t'][:100], x['how'])
for x in random.sample([x for x in res if x['hit'] is not None and x['how'].startswith('title')], 8): print(' T', x['how'], '|', x['t'][:60], '||', L['docs'][x['hit']]['t'][:60])
