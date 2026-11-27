import json, re, os, collections, unicodedata
# Run from the working folder that holds site/ (this repository), text/ and audit/.
S = json.load(open('site/standards.json')); L = json.load(open('site/library.json'))
T = [t['n'] for t in L['types']]
def nz(s): return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', (s or '').lower()).encode('ascii', 'ignore').decode())
cache = {}
def ft(k):
    if k not in cache: cache[k] = nz(open(f'text/ft/{k}.txt').read()) if os.path.exists(f'text/ft/{k}.txt') else ''
    return cache[k]
rep = collections.OrderedDict()
# A verbatim
bad = []
for i, r in enumerate(S['recs']):
    txt = ft(r[0]); parts = [p for p in r[1].split(' … ') if p.strip()]
    ok = True
    for p in parts:
        q = nz(p)
        if len(q) < 20: continue
        # allow our trimming: check first 60 and last 60 chars exist
        if q[:60] not in txt or q[-60:] not in txt: ok = False
    if not ok: bad.append(i)
rep['A verbatim: recommendations not found in their source text'] = (len(bad), len(S['recs']), [S['recs'][i][1][:140] + ' || ' + L['docs'][S['recs'][i][0]]['t'][:60] for i in bad[:12]])
json.dump(bad, open('audit/bad_verbatim.json', 'w'))
# B anachronism
YR = {"African Charter on Human and Peoples' Rights":1981,'Maputo Protocol (rights of women)':2003,"African Children's Charter":1990,'Kampala Convention (IDPs)':2009,'OAU Refugee Convention 1969':1969,'African Charter on Democracy, Elections and Governance':2007,'AU Convention on Corruption':2003,'Protocol on the Rights of Older Persons':2016,'Protocol on the Rights of Persons with Disabilities':2018,'Protocol establishing the African Court':1998,'AU Convention on Ending Violence against Women and Girls':2025,'Malabo Convention (cyber security)':2014,'Robben Island Guidelines (torture)':2002,'Luanda Guidelines (arrest and detention)':2014,'Declaration of Principles on Freedom of Expression and Access to Information':2002,'Model Law on Access to Information':2013,'Guidelines on Freedom of Association and Assembly':2017,'Guidelines for the Policing of Assemblies':2017,'Principles on the Decriminalisation of Petty Offences':2017,'Principles and Guidelines on a Fair Trial and Legal Assistance':2003,'Principles and Guidelines on ESC Rights (Nairobi)':2010,'Pretoria Declaration on ESC Rights':2004,'Principles and Guidelines on Human Rights while Countering Terrorism':2015,'Abidjan Principles (right to education)':2019,'Guidelines on Combating Sexual Violence':2017,'Guidelines on the Right to Water':2019,'Guidelines on Access to Information and Elections':2017,'Guiding Principles on the Right to Life (General Comment 3)':2015,'General Comment 4 (redress for torture)':2017,'General Comment 5 (freedom of movement)':2019,'General Comment 1 and 2 (Maputo Protocol, HIV and reproductive health)':2012,'General Comment 6 and 7 (Maputo Protocol property rights, state obligations on private provision)':2020,'Kigali Declaration on human rights defenders':2003,'Grand Bay (Mauritius) Declaration':1999,'Ouagadougou Declaration (prisons)':2002,'Kampala Declaration on Prison Conditions':1996,'Universal Declaration of Human Rights':1948,'ICCPR':1966,'ICESCR':1966,'UN Convention against Torture / OPCAT':1984,'CEDAW':1979,'Convention on the Rights of the Child':1989,'Convention on the Rights of Persons with Disabilities':2006,'1951 Refugee Convention':1951,'Convention on Enforced Disappearance':2006,'UN Declaration on the Rights of Indigenous Peoples':2007,'UN Declaration on Human Rights Defenders':1998,'Nelson Mandela Rules / Bangkok Rules':1955,'UN Basic Principles on the Use of Force and Firearms':1990,'UN Guiding Principles on Business and Human Rights':2011,'Rome Statute (ICC)':1998,'Second Optional Protocol to the ICCPR (death penalty)':1989,'ILO Convention 169':1989,'Sustainable Development Goals / Agenda 2063':2013}
missing = [n for n in S['std'] if n not in YR]
ana = []
for r in S['recs']:
    for s in r[6]:
        y = YR.get(S['std'][s])
        if y and r[10] and r[10] < y: ana.append((r[10], S['std'][s], r[1][:120], L['docs'][r[0]]['t'][:60]))
rep['B anachronism: text cited before it existed'] = (len(ana), missing, ana[:20])
# C years
yrs = collections.Counter(r[10] for r in S['recs'])
rep['C years outside 1987-2026 / missing'] = ({y: n for y, n in yrs.items() if not y or y < 1987 or y > 2026},)
fut = [(d.get('d'), d['t'][:70]) for d in L['docs'] if (d.get('d') or '') > '2026-11-27']
rep['C2 documents dated after today'] = (len(fut), fut[:10])
# D states
names = {a: c['n'] for a, c in L['countries'].items()}
alias = {'CI': ["cote d'ivoire", 'ivory coast'], 'CD': ['congo', 'drc'], 'CG': ['congo'], 'GM': ['gambia'], 'TZ': ['tanzania'], 'EH': ['sahrawi', 'western sahara'], 'SZ': ['eswatini', 'swaziland'], 'CV': ['cabo verde', 'cape verde'], 'ST': ['sao tome'], 'GQ': ['equatorial guinea'], 'CF': ['central african'], 'SS': ['south sudan'], 'LY': ['libya'], 'EG': ['egypt']}
sd = []
for r in S['recs']:
    d = L['docs'][r[0]]; low = nz(r[1] + ' ' + (r[2] or ''))
    for c in r[5]:
        keys = [nz(names.get(c, c))] + [nz(x) for x in alias.get(c, [])]
        if not any(k and k in low for k in keys) and c not in (d.get('c') or []):
            sd.append((c, r[1][:100], d['t'][:60]))
rep['D states tagged but not named in the text or document'] = (len(sd), sd[:15])
# E respondent state outside decisions
rs = S['addr'].index('Respondent State')
e = [(S['types'][r[3]], r[1][:90]) for r in S['recs'] if rs in r[4] and S['types'][r[3]] != 'Decisions on Communications' and 'respondent' not in r[1].lower()]
rep['E "Respondent State" outside decisions without the word'] = (len(e), e[:8])
# F milestones
ms = []
for m in S['ms']:
    k = m[2]; d = L['docs'][k]; raw = open(f'text/ft/{k}.txt').read() if os.path.exists(f'text/ft/{k}.txt') else ''
    ev = [mm.group(0)[:160] for mm in re.finditer(r'(?:adopt\w*)[^.]{0,200}?\b' + str(m[0]) + r'\b', raw, re.I)][:1]
    if not ev: ev = [mm.group(0)[:160] for mm in re.finditer(r'\b' + str(m[0]) + r'\b[^.]{0,120}?adopt\w*', raw, re.I)][:1]
    ms.append((m[0], m[1][:60], (d.get('d') or '')[:10], 'EVIDENCE: ' + ev[0].replace('\n', ' ') if ev else 'NO TEXT EVIDENCE', 'title' if str(m[0]) in d['t'] else ''))
rep['F milestone years and evidence'] = ms
# G themes
g = sum(1 for r in S['recs'] if r[8] and not set(r[8]) & set(L['docs'][r[0]].get('th') or []))
rep['G rec themes not among the document themes'] = (g, len(S['recs']))
# H dup recs
c = collections.Counter(nz(r[1])[:150] for r in S['recs'])
rep['H duplicate recommendation texts'] = (sum(v - 1 for v in c.values() if v > 1),)
for k, v in rep.items():
    print('\n###', k)
    if isinstance(v, list):
        for x in v: print('  ', x)
    else:
        for x in v:
            if isinstance(x, list):
                for y in x: print('    -', y)
            else: print('  ', x)
