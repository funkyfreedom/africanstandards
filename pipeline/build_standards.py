import json, re, collections, os
from doc_year import doc_year
from ligfix import fix as ligfix
from standards import extract_all, standards, STD, ADDR, clean
from tagger import THEMES, norm as _n
src = open('topics_v2.py').read()
NEW = eval(src[src.index('NEW = {') + 6: src.index('\n}\n', src.index('NEW = {')) + 2])
L = json.load(open('site/library.json')); T = [t['n'] for t in L['types']]
TN = [n for n, _ in THEMES]; THRX = [re.compile(p, re.I) for _, p in THEMES]
TOPN = [t['n'] for t in L['topics']]; TOPI = {n: i for i, n in enumerate(TOPN)}
TOPRX = [(TOPI[n], re.compile(p, re.I)) for n, p in NEW.items() if n in TOPI]
SN = [n for n, _ in STD]; SI = {n: i for i, n in enumerate(SN)}
AN = [n for n, _ in ADDR]; AI = {n: i for i, n in enumerate(AN)}
TYPES = ['Concluding Observations', 'Decisions on Communications', 'Adopted Resolutions', 'Mission Reports', 'Special Mechanisms Reports', 'Soft Law', 'Study', 'Reports', 'Publications', 'Working Documents', 'Intersession Activity Reports', 'Press Releases', 'Statements']
TYI = {n: i for i, n in enumerate(TYPES)}
recs = []; docstd = {}; per_type = collections.Counter(); docs_with = collections.Counter()
for k, d in enumerate(L['docs']):
    p = f'text/ft/{k}.txt'
    if not os.path.exists(p): continue
    text = open(p).read()
    if len(text) < 200: continue
    R, typ = extract_all(text, T[d['ty']], d['c'], d['t'])
    s_names, arts, res = standards(clean(text))
    if s_names or arts: docstd[k] = [[SI[n] for n in s_names], arts]
    if not R: continue
    docs_with[typ] += 1
    _y, _why = doc_year(k); yr = str(_y) if _y else ''
    for r in R:
        t = r['t']
        t = re.sub(r'([:;])(?=[A-Za-z0-9(])', r'\1 ', t)
        t = re.sub(r'\s\d{1,3}\s…', ' …', t)
        t = re.sub(r'(?<=[.;])\s+(?:[A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2})\s+\d{1,3}\s*$', '', t)
        m_ = re.search(r'\bRecommendations?\s*:\s*', t)
        if m_ and m_.start() > 40 and len(t) - m_.end() > 40: t = t[m_.end():]
        t = re.sub(r'\.?\s*(?:Done|Adopted|Taken|Fait)\s+(?:in|at|on|virtually|during|by)\b.*$', '.', t)
        t = re.sub(r'\s+Hon(?:ou)?rable Commissioner\b.*$', '', t)
        t = re.sub(r'\s{2,}', ' ', t).strip()
        _f = ligfix(t)
        if sum(1 for a_, b_ in zip(t.split(), _f.split()) if a_ != b_) >= 1 and len(_f.split()) <= len(t.split()) - 2: t = _f
        sn, ar, rs = standards(t + ' ' + (r.get('lead') or ''))
        th = sorted({i for i, rx in enumerate(THRX) if rx.search(t)})
        tp = sorted({i for i, rx in TOPRX if rx.search(t)})
        if not th and len(d.get('th', [])) <= 2: th = list(d.get('th', []))
        recs.append([k, t, r.get('h') or '', TYI.get(typ, TYI['Reports']), [AI[a] for a in r['a'] if a in AI], r['s'] or [], [SI[n] for n in sn], ar, th, tp, int(yr) if yr.isdigit() else None])
        per_type[typ] += 1
# drop exact duplicates across documents (same text in the same year)
PRI = {TYI.get(n, 99): i for i, n in enumerate(['Adopted Resolutions', 'Decisions on Communications', 'Concluding Observations', 'Soft Law', 'Mission Reports', 'Special Mechanisms Reports', 'Study', 'Intersession Activity Reports', 'Statements', 'Press Releases', 'Reports', 'Working Documents', 'Publications'])}
recs.sort(key=lambda r: (PRI.get(r[3], 99), r[10] or 9999))
seen = set(); out = []
for r in recs:
    key = re.sub(r'\W+', '', r[1].lower())[:160]
    if key in seen: continue
    seen.add(key); out.append(r)
MS = [(476,1989,'Guidelines for National Periodic Reports'),(2429,2002,'Declaration of Principles on Freedom of Expression in Africa'),(456,2002,'Robben Island Guidelines on torture'),(454,2003,'Principles and Guidelines on the Right to a Fair Trial and Legal Assistance'),(2436,2003,'Ouagadougou Declaration on prisons and penal reform'),(461,2004,'Pretoria Declaration on economic, social and cultural rights'),(2496,2006,'Lilongwe Declaration on legal aid'),(446,2010,'Principles and Guidelines on economic, social and cultural rights'),(448,2011,'Tunis Reporting Guidelines on economic, social and cultural rights'),(433,2012,'General Comment 1: HIV and women (Maputo Protocol)'),(462,2013,'Model Law on Access to Information for Africa'),(434,2014,'Luanda Guidelines on arrest, police custody and pre-trial detention'),(435,2014,'General Comment 2: sexual and reproductive health (Maputo Protocol)'),(431,2015,'Principles and Guidelines on human rights while countering terrorism'),(443,2015,'General Comment 3: the right to life'),(478,2017,'General Comment 4: redress for victims of torture'),(427,2017,'Niamey Guidelines on combating sexual violence'),(428,2017,'Principles on the Decriminalisation of Petty Offences'),(468,2017,'Guidelines on Access to Information and Elections'),(3137,2017,'Guidelines on Freedom of Association and Assembly'),(3141,2017,'Guidelines for the Policing of Assemblies'),(3163,2017,'Joint General Comment on ending child marriage (with the ACERWC)'),(424,2018,'State Reporting Guidelines on Articles 21 and 24 (extractive industries)'),(482,2019,'Declaration of Principles on Freedom of Expression and Access to Information'),(484,2019,'Guidelines on the Right to Water'),(485,2019,'General Comment 5: freedom of movement'),(493,2020,'General Comment 6: property on separation and divorce (Maputo Protocol)'),(2981,2022,'Principles on Effective Interviewing'),(2213,2022,'Guidelines on the Protection of All Persons from Enforced Disappearances'),(2218,2022,'General Comment 7: private actors and social services'),(3140,2023,'Guidance Note on State Reporting'),(3150,2023,'Guidelines on rights in states of emergency'),(3258,2023,'Guiding Principles on the rights of migrants, refugees and asylum seekers')]
ms = []
for k, y, n in MS:
    d = L['docs'][k]
    txt = d['t'] + ' ' + n
    th = sorted({i for i, rx in enumerate(THRX) if rx.search(txt)}) or list(d.get('th', []))[:2]
    TH_OVR = {476: ["The Commission's own work"], 3140: ["The Commission's own work"], 3141: ['Prisons, detention and policing', 'Human rights defenders and civic space'], 428: ['Prisons, detention and policing']}
    if k in TH_OVR: th = [TN.index(x) for x in TH_OVR[k]]
    sn = [x for x in standards(d['t'] + ' ' + n)[0] if not x.startswith("African Charter on Human") and not x.startswith('Maputo Protocol')]
    dy = (d.get('d') or '')[:4]
    ms.append([y, n, k, th, [SI[x] for x in sn], 1 if dy and int(dy) != y else 0, 0 if k in (448, 3150) else 1])
S = {'ms': ms, 'std': SN, 'addr': AN, 'types': TYPES, 'themes': TN, 'recs': out, 'docstd': docstd}
json.dump(S, open('site/standards.json', 'w'), ensure_ascii=False, separators=(',', ':'))
open('site/standards.js', 'w').write('window.STD=' + json.dumps(S, ensure_ascii=False, separators=(',', ':')) + ';')
print('recs', len(out), 'from', sum(docs_with.values()), 'docs', 'size', os.path.getsize('site/standards.js') // 1024, 'KB')
print(per_type.most_common())
print('with addressee', sum(1 for r in out if r[4] or r[5]), 'with standard', sum(1 for r in out if r[6] or r[7]), 'with theme', sum(1 for r in out if r[8]))
c = collections.Counter(i for r in out for i in r[6]); print([(SN[i], n) for i, n in c.most_common(15)])
c = collections.Counter(i for r in out for i in r[4]); print([(AN[i], n) for i, n in c.most_common()])
