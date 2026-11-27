"""Inventory: what the activity reports say exists, compared with the library."""
import json, re, collections
from tagger import norm, count_countries, AF

AR = json.load(open('text/ar0.json')) + json.load(open('text/ar1.json'))
L = json.load(open('site/library.json')); T = [t['n'] for t in L['types']]
F = json.load(open('text/full.json'))

def ar_label(url):
    f = url.split('/')[-1]
    for d in L['docs']:
        for p in d.get('p', []):
            if p[0].endswith(f): return d['t'], d['u'], d['d']
    return f, '', ''

AR_META = {i['url']: ar_label(i['url']) for i in AR}
def ar_year(url):
    t, u, d = AR_META[url]
    ys = [int(y) for y in re.findall(r'(?:19|20)\d\d', url.split('/')[-1] + ' ' + t)]
    return max(ys) if ys else int(d[:4]) if d else 0

def ckey(a, b):
    b = b[-2:]; return f'{int(a)}/{b}'
NUM = re.compile(r'(?<![\d/])(\d{1,3})\s*/\s*((?:19|20)?\d{2})(?![\d/])')

# ---------- library holdings ----------
lib_comm = collections.defaultdict(list)
for k, d in enumerate(L['docs']):
    if T[d['ty']] != 'Decisions on Communications': continue
    s = d['t'] + ' ' + F[str(k)]['b'][:1200] + ' ' + F[str(k)]['p'][:2000]
    for a, b in NUM.findall(d['t']) or NUM.findall(s)[:4]:
        lib_comm[ckey(a, b)].append(k)
anywhere = collections.defaultdict(set)
for k, d in enumerate(L['docs']):
    if T[d['ty']] == 'Activity Reports': continue
    for a, b in NUM.findall(d['t'] + ' ' + F[str(k)]['b'] + ' ' + F[str(k)]['p']):
        anywhere[ckey(a, b)].add(k)

# ---------- communications reported with a final outcome ----------
OUT = [('Merits', r'(?:decisions? (?:adopted )?on (?:the )?merits|merits)'), ('Inadmissible', r'inadmissib|irrecevab'),
       ('Struck out', r'strike[- ]?outs?|struck out|radiation|rayee'), ('Withdrawn', r'withdraw|withdrawn|retrait|desist'),
       ('Referred to the African Court', r'referr?al|referred to the (?:african )?court|transfer'), ('Admissible', r'(?<!in)admissible\b|admissibility'),
       ('Amicable settlement', r'amicable settlement|reglement a l.amiable')]
ORX = [(n, re.compile(r, re.I)) for n, r in OUT]
FINAL = {'Merits', 'Inadmissible', 'Struck out', 'Withdrawn', 'Referred to the African Court', 'Amicable settlement'}
reported = {}
for i in AR:
    t = norm(i['text']); yr = ar_year(i['url'])
    for m in re.finditer(r'Communications?\s+(?:No\.?\s*)?(\d{1,3})\s*/\s*((?:19|20)?\d{2})', t):
        back = t[max(0, m.start() - 700):m.start()]
        # nearest outcome keyword before this mention, ignoring words inside the previous item titles
        best = None
        for n, rx in ORX:
            for mm in rx.finditer(back):
                if best is None or mm.start() > best[0]: best = (mm.start(), n)
        if not best or len(back) - best[0] > 650: continue
        # list items only: the mention should sit in an enumerated list ("1. Communication", "(ii) Communication", "- Communication")
        pre = t[max(0, m.start() - 12):m.start()]
        if not re.search(r'(?:\d+\.|\([ivx]+\)|[ivx]+\.|•|-|:)\s*$', pre): continue
        k = ckey(m.group(1), m.group(2))
        title = re.split(r'\s(?:\d+\.\s|\([ivx]+\)\s)Communication|\s(?:Decisions?|Inadmissible|Strike|Struck|Referral|Withdraw)', t[m.end():m.end() + 260])[0]
        title = re.sub(r'^[\s:–-]+', '', title).strip()[:150]
        r = reported.setdefault(k, {'outcomes': collections.Counter(), 'reports': set(), 'title': title, 'year': yr})
        r['outcomes'][best[1]] += 1; r['reports'].add(i['url']); r['year'] = max(r['year'], yr)
        if len(title) > len(r['title']): r['title'] = title
# older reports annex full decisions: "NNN/YY Complainant / State ... Summary of facts"
embedded = {}
for i in AR:
    t = norm(i['text'])
    for m in re.finditer(r'(?<![\d/])(\d{1,3})\s*/\s*((?:19|20)?\d{2})\s+([^\n.]{4,140}?)\s+(?:Summary of (?:the )?Facts|The Facts|Facts of the case)', t, re.I):
        embedded[ckey(m.group(1), m.group(2))] = (i['url'], m.group(3).strip()[:140])

comm_rows = []
for k, r in reported.items():
    finals = [o for o in r['outcomes'] if o in FINAL]
    if not finals: continue
    outcome = max(finals, key=lambda o: r['outcomes'][o])
    alt = [x for x in lib_comm if x.split('/')[0] == k.split('/')[0] and abs(int(x.split('/')[1]) - int(k.split('/')[1])) in (1, 99)]
    if k not in lib_comm and alt: lib_comm[k] = lib_comm[alt[0]]; r['title'] += f' (listed in the library as {alt[0]})'
    if k in lib_comm: status = 'In the library'
    elif k in embedded: status = 'Text only inside an activity report'
    elif outcome in ('Withdrawn', 'Referred to the African Court'): status = 'No decision text expected'
    else: status = 'Missing'
    d0 = L['docs'][lib_comm[k][0]] if k in lib_comm else None
    comm_rows.append({'kind': 'Communication', 'ref': k, 'title': r['title'], 'detail': outcome, 'year': r['year'], 'status': status,
                      'u': d0['u'] if d0 else '', 'src': sorted(AR_META[u][1] for u in r['reports'])[:3]})
for k, (u, title) in embedded.items():
    if k in reported: continue
    comm_rows.append({'kind': 'Communication', 'ref': k, 'title': title, 'detail': 'Decision annexed to the activity report', 'year': ar_year(u),
                      'status': 'In the library' if k in lib_comm else 'Text only inside an activity report', 'u': L['docs'][lib_comm[k][0]]['u'] if k in lib_comm else '', 'src': [AR_META[u][1]]})

# ---------- resolutions ----------
have = collections.defaultdict(list)
for k, d in enumerate(L['docs']):
    if T[d['ty']] == 'Adopted Resolutions':
        for n in re.findall(r'Res\.?\s*(\d{1,3})', d['t'], re.I): have[int(n)].append(k)
res_rows = [{'kind': 'Resolution', 'ref': f'ACHPR/Res.{n}', 'title': '', 'detail': 'Number missing from the sequence', 'year': '', 'status': 'Missing', 'u': '', 'src': []}
            for n in range(1, max(have) + 1) if n not in have]

# ---------- missions ----------
lib_mis = collections.defaultdict(list)
for k, d in enumerate(L['docs']):
    typ = T[d['ty']]
    tt = norm(d['t'])
    if typ == 'Mission Reports' or (re.search(r'mission', tt, re.I) and typ in ('Press Releases', 'Statements', 'Final Communiqués', 'Special Mechanisms Reports')):
        y = int(d['d'][:4]) if d['d'] else 0
        for c in (d.get('c') or list(count_countries(tt))): lib_mis[c].append((y, k, typ == 'Mission Reports'))
mis = {}
for i in AR:
    t = norm(i['text']); yr = ar_year(i['url'])
    for m in re.finditer(r'(?:undert(?:ook|aken)|carried out|conducted|led|undertaking)[^.]{0,80}?\b(promotion(?:al)?|fact[- ]finding|protection|investigative|joint|advocacy|research|country)?\s*(?:and \w+ )?missions?\s+to\s+(?:the\s+)?([^.;:()]{3,70})', t, re.I):
        cs = count_countries(m.group(2))
        if len(cs) != 1: continue
        c = next(iter(cs)); typ = (m.group(1) or 'mission').lower().replace('promotional', 'promotion')
        key = (c, yr)
        mis.setdefault(key, {'type': typ, 'ctx': re.sub(r'\s+', ' ', t[m.start():m.start() + 180]), 'src': i['url']})
mis_rows = []
for (c, yr), v in mis.items():
    hits = [x for x in lib_mis.get(c, []) if x[0] and abs(x[0] - yr) <= 2]
    reports = [x for x in hits if x[2]]
    status = 'In the library' if reports else 'Only a press release or statement' if hits else 'Missing'
    k = (reports or hits)[0][1] if hits else None
    mis_rows.append({'kind': 'Mission', 'ref': AF[c][0], 'title': v['ctx'][:150], 'detail': v['type'].capitalize() + ' mission', 'year': yr, 'status': status,
                     'u': L['docs'][k]['u'] if k is not None else '', 'src': [AR_META[v['src']][1]], 'c': c})

# ---------- state reports examined ----------
lib_sr = collections.defaultdict(list)
for k, d in enumerate(L['docs']):
    if T[d['ty']] in ('State Reports', 'Concluding Observations'):
        y = int(d['d'][:4]) if d['d'] else 0
        for c in d.get('c', []): lib_sr[c].append((y, k, T[d['ty']]))
sr = {}
for i in AR:
    t = norm(i['text']); yr = ar_year(i['url'])
    for m in re.finditer(r'(?:consider(?:ed|ation of)|examin(?:ed|ation of)|presented)\s+(?:the\s+)?((?:\w+\s+){0,6}?)(?:periodic|initial|combined)[^.]{0,60}?reports?\s+of\s+(?:the\s+)?([^.;:()]{3,60})', t, re.I):
        cs = count_countries(m.group(2))
        if len(cs) != 1: continue
        c = next(iter(cs)); sr.setdefault((c, yr), {'ctx': re.sub(r'\s+', ' ', t[m.start():m.start() + 170]), 'src': i['url']})
sr_rows = []
for (c, yr), v in sr.items():
    hits = [x for x in lib_sr.get(c, []) if x[0] and yr - 12 <= x[0] <= yr + 3]
    rep = [x for x in hits if x[2] == 'State Reports']; co = [x for x in hits if x[2] == 'Concluding Observations']
    status = 'In the library' if rep else 'Only concluding observations' if co else 'Missing'
    k = (rep or co)[0][1] if hits else None
    sr_rows.append({'kind': 'State report', 'ref': AF[c][0], 'title': v['ctx'][:150], 'detail': 'Examined by the Commission', 'year': yr, 'status': status,
                    'u': L['docs'][k]['u'] if k is not None else '', 'src': [AR_META[v['src']][1]], 'c': c})

rows = comm_rows + res_rows + mis_rows + sr_rows
json.dump(rows, open('inventory.json', 'w'), ensure_ascii=False)
C = collections.Counter((r['kind'], r['status']) for r in rows)
for k, v in sorted(C.items()): print(k, v)

# ---------- concluding observations without the state report they examine ----------
co_rows = []
for c, lst in lib_sr.items():
    for (y, k, typ) in lst:
        if typ != 'Concluding Observations': continue
        reps = [x for x in lst if x[2] == 'State Reports' and x[0] and y - 6 <= x[0] <= y + 1]
        d = L['docs'][k]
        co_rows.append({'kind': 'State report', 'ref': AF[c][0], 'title': 'Report examined in: ' + d['t'][:140], 'detail': 'Report behind published concluding observations',
                        'year': y, 'status': 'In the library' if reps else 'Missing', 'u': L['docs'][reps[0][1]]['u'] if reps else d['u'], 'src': [d['u']], 'c': c})
rows += co_rows
json.dump(rows, open('inventory.json', 'w'), ensure_ascii=False)
print('concluding observations checked', len(co_rows), collections.Counter(r['status'] for r in co_rows))
