import json, re, collections, datetime, unicodedata, glob

AF = {
 'DZ':'Algeria','AO':'Angola','BJ':'Benin','BW':'Botswana','BF':'Burkina Faso','BI':'Burundi','CV':'Cabo Verde','CM':'Cameroon',
 'CF':'Central African Republic','TD':'Chad','KM':'Comoros','CG':'Republic of the Congo','CD':'Democratic Republic of the Congo',
 'CI':"Côte d'Ivoire",'DJ':'Djibouti','EG':'Egypt','GQ':'Equatorial Guinea','ER':'Eritrea','SZ':'Eswatini','ET':'Ethiopia','GA':'Gabon',
 'GM':'The Gambia','GH':'Ghana','GN':'Guinea','GW':'Guinea-Bissau','KE':'Kenya','LS':'Lesotho','LR':'Liberia','LY':'Libya','MG':'Madagascar',
 'MW':'Malawi','ML':'Mali','MR':'Mauritania','MU':'Mauritius','MA':'Morocco','MZ':'Mozambique','NA':'Namibia','NE':'Niger','NG':'Nigeria',
 'RW':'Rwanda','EH':'Sahrawi Arab Democratic Republic','ST':'São Tomé and Príncipe','SN':'Senegal','SC':'Seychelles','SL':'Sierra Leone',
 'SO':'Somalia','ZA':'South Africa','SS':'South Sudan','SD':'Sudan','TZ':'Tanzania','TG':'Togo','TN':'Tunisia','UG':'Uganda','ZM':'Zambia','ZW':'Zimbabwe'}

def norm(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

ALIAS = {norm(v): k for k, v in AF.items()}
ALIAS.update({norm(k): v for k, v in {
 'Central Africa Republic':'CF','The Central-African Republic':'CF','Central African Republic':'CF','Congo':'CG','The Republic of the Congo':'CG',
 'DR Congo':'CD','The Democratic Republic of the Congo':'CD','Cote d Ivoire':'CI','Sahrawi':'EH','Western Sahara':'EH','Cabo verde':'CV',
 'Cape Verde':'CV','Swaziland':'SZ','Gambia':'GM','The Gambia':'GM','Sao Tome and Principe':'ST','United Republic of Tanzania':'TZ','Algérie':'DZ'}.items()})
def a2(name):
    return ALIAS.get(norm(name))

items = json.load(open('raw/all.json'))
items2 = []
for f in sorted(glob.glob('raw/relist*.json')):
    items2 += json.load(open(f))

# ---- term pages: country ids, sessions, mechanisms, topics
terms = {i['id']: i for i in items if i.get('k') == 't' and i.get('h1')}
country_term = {}
for i in items + items2:
    for r in i.get('rows') or []:
        ct = (r.get('field-country-tag') or r.get('country-tag'))
        if isinstance(ct, list):
            m = re.search(r'/taxonomy/term/(\d+)', ct[1]); code = a2(ct[0])
            if m and code: country_term[int(m.group(1))] = code
    for name, href in i.get('tx') or []:
        m = re.search(r'/taxonomy/term/(\d+)$', href); code = a2(name.replace(' Flag:', ''))
        if m and code: country_term.setdefault(int(m.group(1)), code)

MONTHS = {m: i for i, m in enumerate(['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'], 1)}
def parse_date(s):
    m = re.search(r'([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})', s or '')
    if m and m.group(1).lower() in MONTHS: return f"{m.group(3)}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    m = re.search(r'(\d{4})-(\d\d)-(\d\d)', s or '')
    return m.group(0) if m else ''

ORD = re.compile(r'(\d+)(?:st|nd|rd|th)')
sessions = []; sess_by_name = {}; sess_by_term = {}
for t in terms.values():
    h = t['h1']
    if not re.search(r'session', h, re.I) or not ORD.search(h): continue
    n = int(ORD.search(h).group(1)); kind = 'Extraordinary' if re.search(r'extra', h, re.I) else 'Ordinary'
    top = t.get('top', '')
    dm = re.search(r'Session[^0-9]*?\s((?:\d{1,2}(?:st|nd|rd|th)?\s*(?:[A-Z][a-z]+\s*)?(?:\d{4})?\s*[–-]\s*)?\d{1,2}(?:st|nd|rd|th)?\s+[A-Z][a-z]+\s+\d{4})', top)
    place = None
    for name, href in t.get('tx') or []:
        if 'Flag' in name:
            place = a2(name.replace(' Flag:', '')) or country_term.get(int(re.search(r'(\d+)$', href).group(1)) if re.search(r'(\d+)$', href) else 0)
    yr = re.search(r'(\d{4})\s*$', dm.group(1)).group(1) if dm else ''
    s = {'i': len(sessions), 'n': h, 'num': n, 'kind': kind, 'date': dm.group(1).strip() if dm else '', 'place': place,
         'u': t['u'], 'sort': (int(yr) if yr else 0) * 100 + (1 if kind == 'Extraordinary' else 0), 'tid': t['id']}
    sessions.append(s); sess_by_term[t['id']] = s['i']; sess_by_name[norm(h)] = s['i']
# fill sort for sessions without dates using ordinal ordering
def sess_key(name):
    m = ORD.search(name or ''); k = 'e' if re.search(r'extra', name or '', re.I) else 'o'
    return (k, int(m.group(1))) if m else None
sess_by_key = {sess_key(s['n']): s['i'] for s in sessions}
def sess_lookup(name, href=''):
    k = sess_key(name)
    return sess_by_key.get(k)

MECH_IDS = [525, 526, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 539, 541, 542, 543]
mechs = []; mech_idx = {}
for mid in MECH_IDS:
    t = terms.get(mid)
    if not t: continue
    about = t.get('ex') or t.get('top') or ''
    about = re.sub(r'^' + re.escape(t['h1']) + r'\s*', '', about).strip()
    est = re.search(r'Year of Establishment:\s*(\d{4})', about); typ = re.search(r'Type:\s*(\w+)', about)
    about = re.sub(r'Year of Establishment:\s*\d{4}\s*\|?\s*Type:\s*\w+\s*', '', about).strip()
    short = t['h1'].replace(' in Africa', '')
    mech_idx[mid] = len(mechs)
    mechs.append({'n': t['h1'], 'short': short, 'about': about, 'est': est.group(1) if est else '', 'kind': typ.group(1) if typ else '', 'u': t['u'], 'cnt': 0})

# ---- documents from node pages
KEEP = {'page-node-type-news', 'page-node-type-special-report', 'page-node-type-document', 'page-node-type-instrument', 'page-node-type-event', 'page-node-type-book'}
TYPE_FIX = {'Communiqué de presse': 'Press Releases', 'Déclaration': 'Statements', 'Concluding Observation': 'Concluding Observations',
            'Communiques': 'Communiqués', 'communiqué': 'Communiqués', 'Final Communiqués': 'Final Communiqués'}
LANGS = {'en': 'English', 'fr': 'French', 'pt': 'Portuguese', 'ar': 'Arabic', 'sw': 'Swahili', 'es': 'Spanish'}
LNAME = {v.lower(): k for k, v in LANGS.items()}
docs = []; by_title = collections.defaultdict(list); by_node = {}
for i in items:
    if i.get('k') != 'n' or not i.get('h1') or i.get('bc') not in KEEP: continue
    cat = (i.get('cat') or [[None]])[0][0]
    if not cat: cat = {'page-node-type-book': 'Legal Instruments', 'page-node-type-event': 'Meetings'}.get(i['bc'], 'Other Documents')
    cat = TYPE_FIX.get(cat, cat)
    files = []; langs = set()
    for p, lab in i.get('f') or []:
        if not re.search(r'\.(pdf|docx?|xlsx?|pptx?|zip|rtf|odt)$', p, re.I): continue
        m = re.match(r'(\w+)\s+(PDF|DOC|DOCX|XLS|XLSX|PPT|PPTX|ZIP|RTF)\s+([\d.,]+\s*[KMG]?B)', lab or '')
        lang = m.group(1) if m and m.group(1).lower() in LNAME else ''
        if lang: langs.add(LNAME[lang.lower()])
        files.append([p, (lang + (' · ' + m.group(3) if m else '')).strip(' ·')])
    for c in i.get('tr') or []:
        if c in LANGS: langs.add(c)
    topics = sorted({(n, h.rstrip('/')) for n, h in i.get('tags') or [] if '/topics/' in h})
    d = {'t': re.sub(r'\s+', ' ', i['h1']).strip(), 'd': parse_date(i.get('date')), 'cat': cat, 'node': i['id'], 'u': i['u'],
         'p': files[:6], 'l': sorted(langs), 'tp': topics, 'ex': (i.get('ex') or '')[:220], 'c': set(), 's': set(), 'm': set(), 'o': ''}
    # country / session links on the page itself
    for n, h in (i.get('tags') or []) + (i.get('tx') or []):
        mm = re.search(r'/taxonomy/term/(\d+)$', h)
        if mm and int(mm.group(1)) in country_term: d['c'].add(country_term[int(mm.group(1))])
        elif '/states/' in h and a2(n): d['c'].add(a2(n))
        if '/sessions/' in h:
            si = sess_lookup(n)
            if si is not None: d['s'].add(si)
    by_node[i['id']] = d
    by_title[norm(d['t'])].append(d)
    docs.append(d)

# ---- attach listing rows
alias_of = {}
unmatched = collections.Counter()
def find(r):
    cands = by_title.get(norm(r.get('t')), [])
    if len(cands) == 1: return cands[0]
    if cands and r.get('d'):
        for c in cands:
            if c['d'] == r['d']: return c
    return cands[0] if cands else None

# listings whose mechanism filter has no effect
first = collections.defaultdict(dict)
for i in items + items2:
    u = i.get('u', '')
    if 'page=' in u or not i.get('rows'): continue
    base = u.split('?')[0]; mm = re.search(r'field_special_mechanisms_target_id=(\d+)', u)
    first[base][mm.group(1) if mm else 'all'] = tuple(r['h'] for r in i['rows'][:15])
ignore_mech = set()
for base, v in first.items():
    allr = v.get('all')
    variants = [x for k, x in v.items() if k != 'all']
    if variants and (any(x == allr for x in variants) or len(set(variants)) == 1 and len(variants) > 2):
        ignore_mech.add(base)
print('mech filter ignored on', len(ignore_mech), 'listings')
for i in items + items2:
    rows = i.get('rows') or []
    if not rows or i.get('k') == 'n' and i.get('bc') in KEEP: continue
    mech = int(i['mech']) if i.get('mech') else None
    if mech is None:
        mm = re.search(r'field_special_mechanisms_target_id=(\d+)', i.get('u', ''))
        if mm: mech = int(mm.group(1))
    tid = i.get('id') if i.get('k') == 't' else None
    sess_page = sess_by_term.get(tid)
    if sess_page is None and '/sessions/' in i.get('u', ''):
        sess_page = sess_lookup(i.get('h1'))
    for r in rows:
        d = find(r)
        if not d:
            unmatched[i.get('h1')] += 1; continue
        h = r.get('h', '')
        if h.startswith('/en/') and not alias_of.get(d['node']): alias_of[d['node']] = h
        elif not alias_of.get(d['node']) and h.startswith('/'): alias_of.setdefault(d['node'] , None)
        if mech in mech_idx and i.get('u', '').split('?')[0] not in ignore_mech: d['m'].add(mech_idx[mech])
        if sess_page is not None: d['s'].add(sess_page)
        ct = (r.get('field-country-tag') or r.get('country-tag'))
        if isinstance(ct, list) and a2(ct[0]): d['c'].add(a2(ct[0]))
        elif isinstance(ct, str):
            for part in re.split(r',\s*', ct):
                if a2(part): d['c'].add(a2(part))
        ss = r.get('field-sessions')
        if isinstance(ss, list):
            si = sess_lookup(ss[0])
            if si is not None: d['s'].add(si)
        oc = r.get('field-decision-outcomes')
        if isinstance(oc, str) and oc.strip(): d['o'] = oc.strip()
        if not d['d'] and r.get('d'): d['d'] = r['d']

sessp = [x for x in json.load(open('raw/sessions.json')) if x.get('u')]
for x in sessp:
    si = sess_lookup(x.get('h1'))
    if si is None: continue
    for r in x.get('rows') or []:
        d = find(r)
        if not d: unmatched['session pages'] += 1; continue
        d['s'].add(si)
        if r['h'].startswith('/en/') and not alias_of.get(d['node']): alias_of[d['node']] = r['h']
        m = re.search(r'State : (.+?)\s*Flag:', r.get('x', ''))
        if m and a2(m.group(1)): d['c'].add(a2(m.group(1)))
for d in docs:
    if alias_of.get(d['node']): d['u'] = alias_of[d['node']]
    if not d['c'] and d['cat'] in ('State Reports', 'Concluding Observations', 'Mission Reports'):
        tn = norm(d['t']); hits = {k for k, v in AF.items() if re.search(r'\b' + norm(v) + r'\b', tn)}
        for al, k in ALIAS.items():
            if len(al) > 4 and re.search(r'\b' + al + r'\b', tn): hits.add(k)
        if len(hits) == 1: d['c'] |= hits

# ---- build compact library
types = collections.Counter(d['cat'] for d in docs)
type_list = [k for k, _ in types.most_common()]
tix = {k: n for n, k in enumerate(type_list)}
topic_map = {}
for d in docs:
    for n, h in d['tp']: topic_map.setdefault(h, n.strip('"“” '))
topic_list = sorted(topic_map, key=lambda h: topic_map[h].lower())
tpx = {h: n for n, h in enumerate(topic_list)}
out_docs = []
scount = collections.Counter(); mcount = collections.Counter(); tcount = collections.Counter(); ccount = collections.Counter()
for d in docs:
    o = {'t': d['t'], 'd': d['d'], 'ty': tix[d['cat']], 'u': d['u'], 'n': d['node']}
    if d['c']: o['c'] = sorted(d['c']); ccount.update(o['c'])
    if d['s']: o['s'] = sorted(d['s']); scount.update(o['s'])
    if d['m']: o['m'] = sorted(d['m']); mcount.update(o['m'])
    if d['tp']: o['tp'] = sorted({tpx[h] for _, h in d['tp']}); tcount.update(o['tp'])
    if d['l']: o['l'] = d['l']
    if d['p']: o['p'] = [[p, lab] for p, lab in d['p']]
    if d['o']: o['o'] = d['o']
    ex = d['ex']
    if ex and not norm(ex).startswith(norm(d['t'])[:40]): o['ex'] = ex
    out_docs.append(o)
for s in sessions: s['cnt'] = scount.get(s['i'], 0); s.pop('tid', None)
for n, m in enumerate(mechs): m['cnt'] = mcount.get(n, 0)
countries = {k: {'n': v, 'cnt': ccount.get(k, 0)} for k, v in AF.items()}
# ACHPR country page paths
for i in items:
    if i.get('bc') == 'page-node-type-member-state':
        k = a2(i['h1'])
        if k: countries[k]['u'] = alias_of.get(i['id']) or i['u']
lib = {'meta': {'built': datetime.date.today().strftime('%-d %B %Y'), 'source': 'https://achpr.au.int'},
       'types': [{'n': k, 'cnt': types[k]} for k in type_list], 'countries': countries, 'sessions': sessions, 'mechs': mechs,
       'topics': [{'n': topic_map[h], 'u': h, 'cnt': tcount.get(n, 0)} for n, h in enumerate(topic_list)], 'langs': LANGS, 'docs': out_docs}
json.dump(lib, open('site/library.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('docs', len(out_docs), 'types', len(type_list), 'sessions', len(sessions), 'mechs', len(mechs), 'topics', len(topic_list))
print('with country', sum(1 for d in out_docs if d.get('c')), 'with session', sum(1 for d in out_docs if d.get('s')),
      'with mech', sum(1 for d in out_docs if d.get('m')), 'with topic', sum(1 for d in out_docs if d.get('tp')), 'with pdf', sum(1 for d in out_docs if d.get('p')),
      'with outcome', sum(1 for d in out_docs if d.get('o')), 'alias', sum(1 for d in out_docs if not d['u'].startswith('/en/node/')))
print('unmatched rows by listing', unmatched.most_common(12))
print(types.most_common())
import os; print(os.path.getsize('site/library.json'))
