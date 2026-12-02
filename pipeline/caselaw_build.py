"""Write the /caselaw section of africanstandards.org from pipeline/out/caselaw_data.json.

Run after caselaw_extract.py, from the repository root:
    python3 pipeline/caselaw_build.py

Everything shown is either quoted word for word from a decision or an instrument,
or a count that can be checked from the links on the page.
"""
import collections, html, json, math, os, re, shutil, unicodedata
import networkx as nx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'pipeline', 'out', 'caselaw_data.json')))
LIB = json.load(open(os.path.join(ROOT, 'library.json')))
OUT = os.path.join(ROOT, 'caselaw')
SITE = 'https://africanstandards.org'
BUILT = '30 November 2026'
E = html.escape

D = DATA['decisions']
INS = {i['key']: i for i in DATA['instruments']}
NAME2ISO = {v['n']: k for k, v in LIB['countries'].items()}


def slugify(s, n=70):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s).strip('-').lower()
    return s[:n].rstrip('-')


# ---------------------------------------------------------------- decisions
def short_title(t):
    t = re.sub(r'^\s*(?:Communication|COMMUNICATION)s?\s+(?:No\.?\s*)?\d[\d/_\-–,\s&]*(?:and\s+\d[\d/_\-–,\s]*)*(?:_?\d{0,2}AR)?\s*[:\-–]?\s*', '', t)
    t = re.sub(r'\s*[-–]\s*\d[\d/_\-–,\s&]*(?:_?\d{0,2}AR)?\s*$', '', t)
    return t.strip(' -–:') or t


ISO_NAMES = sorted(NAME2ISO, key=len, reverse=True)
ALIASES = {'Zaire': 'Democratic Republic of the Congo', 'DRC': 'Democratic Republic of the Congo', 'Gambia': 'The Gambia',
           'Swaziland': 'Eswatini', 'Ivory Coast': "Côte d'Ivoire", "Cote d'Ivoire": "Côte d'Ivoire", 'Congo': 'Republic of the Congo',
           'Republic of Congo': 'Republic of the Congo', 'Tanzania': 'Tanzania', 'Cape Verde': 'Cabo Verde'}


def respondent(d):
    t = d['title']
    m = re.search(r'(?:\s/\s?|\sv\.?\s|\svs\.?\s|\sc\.\s|\sc/)(.+)$', t)
    part = m.group(1) if m else ''
    for nm in ISO_NAMES + list(ALIASES):
        if re.search(r'\b' + re.escape(nm) + r'\b', part):
            return ALIASES.get(nm, nm)
    return None


SESS = {r['session']: r['dates'] for r in __import__('csv').DictReader(open(os.path.join(os.environ.get('ACHPR_SOURCES', os.path.join(ROOT, '..', 'achpr-sources')), 'sessions.csv')))}
for d in D:
    if not d['year']:
        # no date on the source: take the year of the session that adopted it
        for s in d['sessions']:
            m = re.search(r'(19|20)\d\d', SESS.get(s, ''))
            if m:
                d['year'] = m.group(0)
                break

used = set()
for i, d in enumerate(D):
    d['i'] = i
    d['short'] = short_title(d['title'])
    d['resp'] = respondent(d)
    d['state'] = d['resp'] or (d['states'][0] if len(d['states']) == 1 else None)
    base = slugify((d['nums'][0].replace('/', '-') + '-' if d['nums'] else d['year'] + '-') + d['short'], 72)
    s, k = base, 2
    while s in used:
        s = f'{base}-{k}'; k += 1
    used.add(s)
    d['url'] = f'/caselaw/{s}/'
    d['slugp'] = s
    d['label'] = 'Communication ' + ', '.join(d['nums']) if d['nums'] else 'Decision ' + d['year']
    d['para_ids'] = {p['id'] for p in d['paras']}

# unique decision-level links
cites = collections.defaultdict(set)      # i -> set of j it cites
citedby = collections.defaultdict(set)    # j -> set of i citing it
for d in D:
    for c in d['cites']:
        if c['to'] != d['i']:
            cites[d['i']].add(c['to']); citedby[c['to']].add(d['i'])

# Charter references, one per decision/provision
def prov(r):
    return f"{r['art']}{r['sub']}" if r['art'] else ''


CH = INS['charter']['articles']
for d in D:
    d['arts'] = sorted({r['art'] for r in d['refs'] if r['ins'] == 'charter' and r['art']})
    d['found'] = sorted({v['art'] for v in d['violations']})

# ---------------------------------------------------------------- themes
def is_clean(q):
    """A quotation worth showing: mostly letters, English, no scanning debris."""
    if not (70 <= len(q) <= 600) or re.search(r'[~|�]|_{2,}', q):
        return False
    letters = sum(ch.isalpha() or ch.isspace() for ch in q) / len(q)
    return letters > .86 and len(re.findall(r'\b(?:the|of|and|that|to|in)\b', q)) >= 3


THEMES = [
    {'key': 'exhaustion-of-local-remedies', 'name': 'Exhaustion of local remedies',
     'rule': 'Decisions that cite Article 56(5) of the African Charter, or use the word "exhaust" at least three times.',
     'test': lambda d, t: any(r['ins'] == 'charter' and r['art'] == 56 and r['sub'].startswith('(5)') for r in d['refs']) or len(re.findall(r'exhaust|épuis', t, re.I)) >= 3,
     'arts': [56], 'std': None},
    {'key': 'fair-trial', 'name': 'Fair trial and the right to be heard',
     'rule': 'Decisions that cite Article 7 of the African Charter.',
     'test': lambda d, t: 7 in d['arts'], 'arts': [7, 26], 'std': '/standards/justice-fair-trial-and-accountability/'},
    {'key': 'torture-and-ill-treatment', 'name': 'Torture and ill-treatment',
     'rule': 'Decisions that cite Article 5 of the African Charter and mention torture or cruel, inhuman or degrading treatment.',
     'test': lambda d, t: 5 in d['arts'] and re.search(r'tortur|cruel|inhuman|degrading|ill-treatment', t, re.I),
     'arts': [5], 'std': '/standards/torture-and-ill-treatment/'},
    {'key': 'freedom-of-expression', 'name': 'Freedom of expression and the press',
     'rule': 'Decisions that cite Article 9 of the African Charter.',
     'test': lambda d, t: 9 in d['arts'], 'arts': [9], 'std': '/standards/freedom-of-expression-and-access-to-information/'},
    {'key': 'peoples-rights-land-and-resources', 'name': "Peoples' rights, land and natural resources",
     'rule': 'Decisions that cite any of Articles 19 to 24 of the African Charter (the rights of peoples), or mention indigenous peoples at least twice.',
     'test': lambda d, t: any(19 <= a <= 24 for a in d['arts']) or len(re.findall(r'indigenous|autochtone', t, re.I)) >= 2,
     'arts': [21, 22, 24, 19, 20], 'std': '/standards/land-environment-climate-and-extractives/'},
]
for d in D:
    full = d['pre'] + ' ' + ' '.join(p['t'] for p in d['paras'])
    d['themes'] = [th['key'] for th in THEMES if th['test'](d, full)]
TH = {t['key']: t for t in THEMES}

# ---------------------------------------------------------------- html shell
NAV = ('<a href="/standards/">Standards</a><a href="/caselaw/" class="on" aria-current="page">Caselaw</a><a href="/states/">States</a>'
       '<a href="/topics/">Topics</a><a href="/sessions/">Sessions</a><a href="/mechanisms/">Mechanisms</a><a href="/about/">About</a><a href="/explore/" class="ss">Super search</a>')


def page(path, title, desc, body, crumbs=None, extra_head='', scripts=('/caselaw/caselaw.js',)):
    url = SITE + path
    cr = ''
    if crumbs:
        items = ''.join(f'<li><a href="{h}">{E(n)}</a></li>' if h else f'<li aria-current="page">{E(n)}</li>' for n, h in crumbs)
        cr = f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{items}</ol></nav>'
    sc = ''.join(f'<script src="{s}" defer></script>' for s in scripts)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="theme-color" content="#08391c">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="African Standards">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/caselaw/og-caselaw.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="A network of African Commission decisions on communications, linked by their citations">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{SITE}/caselaw/og-caselaw.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700;800&amp;family=Inter:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="/app.css">
<link rel="stylesheet" href="/caselaw/caselaw.css">
{extra_head}</head>
<body class="cl">
<a class="skip" href="#main">Skip to content</a>
<header class="mast"><div class="wrap">
  <a class="brand" href="/" aria-label="African Standards, home"><img src="/favicon.svg" alt="" width="30" height="30">
    <span><b>African Standards</b><small>Human rights standards of the African Commission on Human and Peoples' Rights</small></span>
  </a>
  <a href="/explore/" class="ssm">Super search</a>
  <button class="menu" id="menu" aria-expanded="false" aria-controls="nav" aria-label="Menu"><span aria-hidden="true">☰</span><span class="mt">Menu</span></button>
  <nav class="top" id="nav" aria-label="Main">{NAV}</nav>
</div></header>
<nav class="clnav" aria-label="Caselaw"><div class="wrap"><a href="/caselaw/">Library</a><a href="/caselaw/themes/">Themes</a><a href="/caselaw/explorer/">Citation map</a><a href="/caselaw/provisions/">Most cited provisions</a><a href="/caselaw/charter/">African Charter</a><a href="/caselaw/instruments/">Other instruments</a><a href="/caselaw/about/">Method</a></div></nav>
<main id="main" tabindex="-1">{cr}{body}</main>
<footer class="band"><div class="wrap">
  <p><b>African Standards</b> is an independent documentary tribute, built from the public documentation of the African Commission on Human and Peoples' Rights at <a href="https://achpr.au.int/en">achpr.au.int</a>. It is not an official ACHPR or African Union site. Every entry links back to the Commission's own page or PDF, which remain the authoritative source. Some documents come from the Commission's <a href="https://achpr-library.uwazi.io/">ACHPR Digital Library</a>, built with HURIDOCS.</p>
  <p class="note">The caselaw texts are machine-read from the Commission's PDFs and may contain reading errors; links, citations and findings were detected automatically, as described on the <a href="/caselaw/about/">method page</a>. Always check the original decision before relying on it.</p>
  <p class="note">Built to work well on phones and to be accessible to everyone: it can be used with a keyboard alone and with screen readers, keeps text contrast readable in light and dark mode, respects reduced-motion settings, and aims to meet WCAG 2.2 AA. Charts come with their figures as lists or tables.</p>
  <p class="credit">Made by Daniel D'Esposito, November 2026, in support of the African Commission on Human and Peoples' Rights. I'm happy to hand the whole site over to the ACHPR at any time, with its data and source code. Until then it's in the public domain: the code is released under the Unlicense and the data under CC0, both on <a href="https://github.com/funkyfreedom/africanstandards">GitHub</a>. The Commission's own documents remain the Commission's. Corrections and questions: <a href="/contact/">contact page</a></p>
  <p class="pod">Part of <a href="https://thepowerofdocumentation.org"><strong>The Power of Documentation</strong></a>, an initiative by Daniel D'Esposito, former executive director of HURIDOCS. With AI tools like Claude, anyone can now turn open documents into libraries and charts like these in days. It takes imagination, and it takes the raw documents. Thank you to HURIDOCS for Uwazi, which keeps collections like these open and within reach.</p>
<p class="sister">Sister sites, by the same author and also public record: <a href="https://africamericas.org">Africamericas</a>, the African and Inter-American systems compared; <a href="https://securitycouncilrecord.org">Security Council Record</a>, every UN Security Council resolution, vote and veto.</p>
  <p class="note">Caselaw section built {BUILT}. <a href="/missing/">Documentation gaps</a> · <a href="/inventory/">Inventory</a></p>
</div></footer>
{sc}
</body>
</html>
'''


def write(path, content):
    fp = os.path.join(ROOT, path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(content)
    SITEMAP.append(path)


SITEMAP = []


def site_slug(x):
    """Same rule as slug() in /app.js, so links to /states/ and /sessions/ match the site."""
    x = unicodedata.normalize('NFD', str(x or ''))
    x = ''.join(c for c in x if not unicodedata.combining(c)).lower()
    x = re.sub(r"['’]", '', x)
    return re.sub(r'[^a-z0-9]+', '-', x).strip('-') or 'item'


def flag(state):
    iso = NAME2ISO.get(state)
    return f'<img class="fl" src="/flags/{iso}.svg" alt="" width="20" height="14" loading="lazy">' if iso and os.path.exists(os.path.join(ROOT, 'flags', iso + '.svg')) else ''


def state_link(state):
    if not state:
        return ''
    return f'<a class="chip" href="/states/{site_slug(state)}/">{flag(state)}{E(state)}</a>'


def outcome_txt(d):
    return ', '.join(d['outcome']) if d['outcome'] else 'Not recorded in the Digital Library'


def dec_card(d, extra=''):
    n = len(citedby[d['i']])
    meta = ' · '.join(x for x in [E(d['label']), E(d['state'] or ''), d['year'], E(outcome_txt(d))] if x)
    cb = f'<span class="cb" title="Cited by {n} decisions">Cited by {n}</span>' if n else ''
    return f'<li class="dc"><a href="{d["url"]}"><b>{E(d["short"])}</b></a><span class="m">{meta}</span>{cb}{extra}</li>'


# ---------------------------------------------------------------- charter provisions text
def split_provision(text):
    """'1. Every individual... (a) ... 2. ...' -> {'(1)': ..., '(1)(a)': ..., '(2)': ...}"""
    out = {}
    paras = list(re.finditer(r'(?:(?<=\s)|^)(\d)\.\s', text))
    seq = []
    want = 1
    for m in paras:
        if int(m.group(1)) == want:
            seq.append(m); want += 1
    for k, m in enumerate(seq):
        end = seq[k + 1].start() if k + 1 < len(seq) else len(text)
        body = text[m.end():end].strip()
        out[f'({m.group(1)})'] = body
        for lm in re.finditer(r'\(([a-h])\)\s*(.+?)(?=\s\([a-h]\)\s|$)', body):
            out[f'({m.group(1)})({lm.group(1)})'] = lm.group(2).strip(' ;')
    return out


CH_SUB = {int(a): split_provision(t) for a, t in CH.items()}


def provision_text(art, sub=''):
    t = CH.get(str(art))
    if t is None:
        return None
    if sub and sub in CH_SUB.get(art, {}):
        return CH_SUB[art][sub]
    return t


def prov_label(art, sub=''):
    return f'Article {art}{sub}'


def prov_url(art):
    return f'/caselaw/charter/article-{art}/'


# ---------------------------------------------------------------- spans in paragraph text
NUM = re.compile(r'(?<![\d/.])(\d{1,4})\s?/\s?(\d{2}|19\d\d|20\d\d)(?![\d/])')
ART_LIST = re.compile(r"\b(Articles?|Arts?\.)\s+((?:(?:Articles?\s+)?(?:\d{1,2}|\(\s?[a-z]\s?\))(?:\s?\(\s?\d{1,2}(?:\s?(?:&|and|et|,)\s?\d{1,2})*\s?\))?(?:\s?\(\s?[a-z]\s?\))*(?:\s*(?:,|and|et|&|-|–)\s*)*)+)", re.I)


def norm_num(a, b):
    a = str(int(a))
    if len(b) == 4:
        b = b[2:]
    return f'{a}/{b}'


def render_para(d, p, previews):
    """Return paragraph HTML with citation buttons. previews collects what the panel shows."""
    t = p['t']
    spans = []
    mycites = {}
    for c in d['cites']:
        if c['para'] == p['id']:
            mycites.setdefault(c['num'], c)
    for m in NUM.finditer(t):
        n = norm_num(*m.groups())
        if n in mycites:
            c = mycites[n]
            key = f"d{c['to']}" + (f"p{c['pin']}" if c['pin'] else '')
            spans.append((m.start(), m.end(), key))
            previews.setdefault(key, ('d', c['to'], c['pin']))
    myarts = {(r['art'], r['sub']) for r in d['refs'] if r['para'] == p['id'] and r['ins'] == 'charter'}
    if myarts:
        for m in ART_LIST.finditer(t):
            arts = sorted({a for a, s in myarts})
            # which articles of this list are recorded for this paragraph
            nums = [int(x) for x in re.findall(r'(?<![\d(])\d{1,2}(?![\d)])', m.group(2))]
            hit = [a for a in nums if a in arts and str(a) in CH]
            if hit:
                key = 'a' + '-'.join(str(a) for a in dict.fromkeys(hit))
                spans.append((m.start(), m.end(), key))
                previews.setdefault(key, ('a', list(dict.fromkeys(hit)), None))
    spans.sort()
    out, last = [], 0
    for s, e, key in spans:
        if s < last:
            continue
        out.append(E(t[last:s]))
        out.append(f'<button type="button" class="ct" data-k="{key}" aria-haspopup="dialog">{E(t[s:e])}</button>')
        last = e
    out.append(E(t[last:]))
    num = f'<a class="pn" href="#{p["id"]}" aria-label="Link to paragraph {p["n"]}">{p["n"]}</a>' if p['n'] else ''
    return f'<p id="{p["id"]}" class="para">{num}<span>{"".join(out)}</span></p>'


OPER = re.compile(r"for\s+(?:the\s+)?(?:above|these|those|foregoing)\s+reasons|pour\s+ces\s+motifs|\bholding\b|decision\s+of\s+the\s+(?:african\s+)?commission|the\s+(?:african\s+)?commission\s*,?\s*(?:hereby\s+)?(?:finds|holds|declares|decides)", re.I)


def holding_para(dec):
    """The paragraph that holds the operative part, used when a citation has no pinpoint."""
    if not dec['violations']:
        for p in reversed(dec['paras'][-6:]):
            if OPER.search(p['t']):
                return p, p['t']
        if dec['pre'] and OPER.search(dec['pre']):
            return None, dec['pre']
        return None, None
    if dec['violations']:
        pid = dec['violations'][-1]['para']
        if pid == 'pre':
            return None, dec['pre']
        p = next((x for x in dec['paras'] if x['id'] == pid), None)
        if p:
            return p, p['t']
    return None, None


def preview_payload(previews):
    out = {}
    for key, (kind, ref, pin) in previews.items():
        if kind == 'd':
            dec = D[ref]
            body, label, anchor = None, None, ''
            if pin:
                p = next((x for x in dec['paras'] if x['n'] == pin), None)
                if p:
                    body, label, anchor = p['t'], f'Paragraph {pin}', '#' + p['id']
                else:
                    label = f'Paragraph {pin} is cited, but it could not be found in the text as read'
            if body is None and not pin:
                hp, ht = holding_para(dec)
                if not ht:
                    label = 'The citation gives no paragraph number. Open the decision to read it in full.'
                if ht:
                    body, label = ht, 'The citation gives no paragraph number. Here is the operative part of the decision:'
                    anchor = '#' + hp['id'] if hp else ''
            out[key] = {'t': dec['short'], 'm': f"{dec['label']} · {dec['state'] or ''} · {dec['year']} · {outcome_txt(dec)}",
                        'l': label, 'b': (body or '')[:1600] + ('…' if body and len(body) > 1600 else ''), 'u': dec['url'] + anchor}
        else:
            items = []
            for a in ref:
                items.append({'h': f'Article {a} of the African Charter', 'b': CH[str(a)][:1400], 'u': prov_url(a)})
            out[key] = {'items': items}
    return json.dumps(out, ensure_ascii=False).replace('</', '<\\/')


# ---------------------------------------------------------------- decision pages
def build_decision(d):
    previews = {}
    paras_html = '\n'.join(render_para(d, p, previews) for p in d['paras'])
    pre = f'<section class="pre" aria-label="Text from the Commission\'s web page"><h2 class="h3">From the Commission\'s web page</h2><p>{E(d["pre"])}</p></section>' if d['pre'] and len(d['pre']) > 40 else ''
    links = []
    if d['page']:
        links.append(f'<a class="btn ghost" href="{E(d["page"])}" rel="noopener">Page on achpr.au.int</a>')
    if d['pdf']:
        links.append(f'<a class="btn ghost" href="{E(d["pdf"])}" rel="noopener">Original PDF</a>')
    if d['uwazi']:
        links.append(f'<a class="btn ghost" href="https://achpr-library.uwazi.io/entity/{E(d["uwazi"])}" rel="noopener">ACHPR Digital Library</a>')
    notes = []
    if d['ocr']:
        notes.append('This text was read from a scanned PDF by text recognition, so some words or figures may be misread.')
    if d['status'] in ('none', 'missing'):
        notes.append('No PDF of this decision could be read; the text below is only what the Commission\'s web page shows.')
    if not d['paras'] or not d['paras'][0]['n']:
        notes.append('This decision has no numbered paragraphs, so it is shown in blocks as printed.')
    note = ''.join(f'<p class="warn">{E(n)}</p>' for n in notes)

    # side: cites / cited by / provisions / findings
    def dl(ix):
        ix = sorted(ix, key=lambda j: (-len(citedby[j]), D[j]['year']))
        return '<ul class="lks">' + ''.join(f'<li><a href="{D[j]["url"]}">{E(D[j]["short"])}</a> <span>{E(D[j]["label"].replace("Communication ", ""))}, {D[j]["year"]}</span></li>' for j in ix) + '</ul>'
    side = []
    cb = citedby[d['i']]
    if cb:
        # where later decisions pinpoint this one
        pins = collections.Counter(c['pin'] for x in D for c in x['cites'] if c['to'] == d['i'] and c['pin'] and f"p{c['pin']}" in d['para_ids'])
        pin_html = ''
        if pins:
            pin_html = '<p class="small">Paragraphs of this decision cited by number: ' + ', '.join(f'<a href="#p{n}">{n}</a> ({k}×)' for n, k in pins.most_common(8)) + '</p>'
        side.append(f'<section><h2 class="h3">Cited by {len(cb)} decision{"s" if len(cb) != 1 else ""}</h2>{pin_html}{dl(cb)}</section>')
    if cites[d['i']]:
        side.append(f'<section><h2 class="h3">Cites {len(cites[d["i"]])} decision{"s" if len(cites[d["i"]]) != 1 else ""}</h2>{dl(cites[d["i"]])}</section>')
    if d['found']:
        side.append('<section><h2 class="h3">Violations found</h2><p class="small">Charter articles named as violated in the operative part, detected automatically:</p><div class="chips">'
                    + ''.join(f'<a class="chip" href="{prov_url(a)}">Article {a}</a>' for a in d['found']) + '</div></section>')
    if d['arts']:
        side.append('<section><h2 class="h3">Charter articles cited</h2><div class="chips">' + ''.join(f'<a class="chip" href="{prov_url(a)}">{a}</a>' for a in d['arts'] if str(a) in CH) + '</div></section>')
    other = sorted({r['ins'] for r in d['refs'] if r['ins'] != 'charter'})
    if other:
        side.append('<section><h2 class="h3">Other instruments cited</h2><ul class="lks">' + ''.join(f'<li><a href="/caselaw/instruments/{k}/">{E(INS[k]["short"])}</a></li>' for k in other) + '</ul></section>')
    if d['themes']:
        side.append('<section><h2 class="h3">Themes</h2><div class="chips">' + ''.join(f'<a class="chip" href="/caselaw/themes/{k}/">{E(TH[k]["name"])}</a>' for k in d['themes']) + '</div></section>')
    same = [x for x in D if x['i'] != d['i'] and set(x['nums']) & set(d['nums'])]
    if same:
        side.append('<section><h2 class="h3">Other decisions on this communication</h2><ul class="lks">' + ''.join(f'<li><a href="{x["url"]}">{E(x["short"])}</a> <span>{x["year"]}, {E(outcome_txt(x))}</span></li>' for x in same) + '</ul></section>')

    meta = '<div class="chips">' + f'<span class="chip">{E(d["label"])}</span>' + state_link(d['state']) + f'<span class="chip">{d["year"]}</span>' \
        + ''.join(f'<a class="chip" href="/sessions/{site_slug(s)}/">{E(s)}</a>' for s in d['sessions'][:2]) + f'<span class="chip">Outcome: {E(outcome_txt(d))}</span></div>'
    body = f'''<div class="band head"><div class="wrap">
<p class="eyebrow">Decision on a communication</p>
<h1>{E(d["short"])}</h1>
{f'<p class="lede">{E(d["title"])}</p>' if d["title"].strip() != d["short"].strip() else ''}
{meta}
<div class="links">{''.join(links)}</div>
</div></div>
<div class="band"><div class="wrap dgrid">
<article class="dtext" aria-label="Text of the decision">
<p class="how">Underlined references to other decisions and to articles of the African Charter can be opened: select one to read the paragraph it refers to, then open the full text in a new tab. Paragraph numbers are links you can share.</p>
{note}{pre}
{paras_html}
</article>
<aside class="dside" aria-label="Links of this decision">{''.join(side) or '<p class="small">No citations to or from other decisions were found.</p>'}</aside>
</div></div>
<dialog id="cpanel" aria-labelledby="cph"><div class="cp-in"><button type="button" class="cp-x" aria-label="Close">✕</button><div id="cpbody"></div></div></dialog>
<script type="application/json" id="cldata">{preview_payload(previews)}</script>'''
    desc = f"{d['label']}, {d['state'] or 'African Commission'}, {d['year']}: full text with links to the decisions and Charter articles it cites" + (f", cited by {len(cb)} later decisions." if cb else '.')
    write(d['url'], page(d['url'], f"{d['short']} ({d['label']}, {d['year']}) · African Standards", desc, body,
                         crumbs=[('Caselaw', '/caselaw/'), (d['label'], None)]))


# ---------------------------------------------------------------- library page
def build_library():
    rows = []
    for d in D:
        rows.append({'u': d['url'], 't': d['short'], 'n': d['nums'], 'y': d['year'], 's': d['state'] or '', 'o': d['outcome'] or ['Not recorded in the Digital Library'],
                     'th': d['themes'], 'a': [a for a in d['arts'] if str(a) in CH], 'c': len(citedby[d['i']]), 'f': d['found']})
    json.dump({'d': rows, 'themes': {t['key']: t['name'] for t in THEMES}}, open(os.path.join(OUT, 'library.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    total = len(D)
    citing = sum(1 for d in D if cites[d['i']])
    links = sum(len(v) for v in cites.values())
    top = sorted(D, key=lambda d: -len(citedby[d['i']]))[:8]
    yrs = sorted(int(d['year']) for d in D if d['year'])
    static_list = '<ol class="dlist" id="cl-list">' + ''.join(dec_card(d) for d in sorted(D, key=lambda d: (d['year'], d['label']), reverse=True)) + '</ol>'
    body = f'''<div class="band hero clhero"><div class="wrap">
<p class="eyebrow">Caselaw of the African Commission</p>
<h1>Decisions on communications</h1>
<p class="lede">All {total} decisions the Commission has published on individual and inter-state complaints from {yrs[0]} to {yrs[-1]}, each with its full text, the earlier decisions it relies on and the later ones that rely on it.</p>
<div class="stats"><div class="stat"><b>{total}</b><span>decisions</span></div><div class="stat"><b>{links:,}</b><span>links from one decision to another</span></div><div class="stat"><b>{citing}</b><span>decisions citing earlier ones</span></div><div class="stat"><b>{len(THEMES)}</b><span>themes to explore</span></div></div>
<div class="chips"><a class="chip" href="/caselaw/explorer/">Citation map</a><a class="chip" href="/caselaw/provisions/">Most cited provisions</a>{''.join(f'<a class="chip" href="/caselaw/themes/{t["key"]}/">{E(t["name"])}</a>' for t in THEMES)}</div>
</div></div>
<div class="band"><div class="wrap">
<h2>Most cited decisions</h2>
<p class="small">Counted as the number of later decisions whose text cites the communication number.</p>
<ol class="dlist top">{''.join(dec_card(d) for d in top)}</ol>
</div></div>
<div class="band paper"><div class="wrap" id="lib">
<h2 id="libh">Library</h2>
<form class="search" role="search" onsubmit="return false"><label class="sr" for="clq">Search decisions</label><input type="search" id="clq" placeholder="Search by party, state or number, e.g. 155/96" autocomplete="off"></form>
<div class="facets" id="clf" hidden></div>
<p class="small" id="clcount" aria-live="polite">{total} decisions</p>
{static_list}
</div></div>'''
    write('/caselaw/', page('/caselaw/', 'Caselaw: decisions of the African Commission on communications · African Standards',
                            f'Full text of the {total} decisions of the African Commission on Human and Peoples\' Rights on communications, with the citations between them, searchable by state, theme, outcome and Charter article.',
                            body, scripts=('/caselaw/caselaw.js', '/caselaw/library.js')))


# ---------------------------------------------------------------- charter pages
def refs_by_prov():
    """(art) -> list of (decision index, para id, sub, quote)"""
    r = collections.defaultdict(list)
    for d in D:
        for x in d['refs']:
            if x['ins'] == 'charter' and x['art']:
                r[x['art']].append((d['i'], x['para'], x['sub'], x['q']))
    return r


RP = refs_by_prov()


def cocited(art, sub=None, limit=6):
    """Decisions most often cited in the same paragraph as the provision."""
    cnt = collections.Counter()
    for d in D:
        seen = set()
        paras = {x['para'] for x in d['refs'] if x['ins'] == 'charter' and x['art'] == art and (sub is None or x['sub'].startswith(sub))}
        for c in d['cites']:
            if c['para'] in paras and c['to'] not in seen:
                seen.add(c['to']); cnt[c['to']] += 1
    return cnt.most_common(limit)


def findings(art):
    return [(d['i'], v) for d in D for v in d['violations'] if v['art'] == art]


def build_charter():
    rows = []
    for a in range(1, 69):
        a_s = str(a)
        if a_s not in CH:
            continue
        decs = {i for i, *_ in RP.get(a, [])}
        rows.append((a, len(decs), len({i for i, _ in findings(a)})))
    mx = max(r[1] for r in rows) or 1
    tbl = ''.join(f'<tr><th scope="row"><a href="{prov_url(a)}">Article {a}</a></th><td class="txt">{E(CH[str(a)][:110])}…</td><td class="num"><span class="bar" style="--w:{n / mx * 100:.1f}%"></span>{n}</td><td class="num">{f}</td></tr>' for a, n, f in rows)
    body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Instrument</p><h1>African Charter on Human and Peoples' Rights</h1>
<p class="lede">Each article with the decisions on communications that cite it and those whose operative part finds it violated. Article texts are as published by the Commission{f' (<a href="{E(INS["charter"]["source"])}">source</a>)' if INS["charter"]["source"] else ''}.</p></div></div>
<div class="band"><div class="wrap"><table class="ctab"><caption class="sr">Charter articles and the decisions citing them</caption><thead><tr><th scope="col">Article</th><th scope="col">Opening words</th><th scope="col">Decisions citing it</th><th scope="col">Violation found</th></tr></thead><tbody>{tbl}</tbody></table></div></div>'''
    write('/caselaw/charter/', page('/caselaw/charter/', "African Charter on Human and Peoples' Rights: articles in the caselaw · African Standards",
                                    'Every article of the African Charter with the African Commission decisions that cite it and find it violated.', body,
                                    crumbs=[('Caselaw', '/caselaw/'), ('African Charter', None)]))
    for a, n, f in rows:
        build_article(a)


def build_article(a):
    txt = CH[str(a)]
    refs = RP.get(a, [])
    decs = sorted({i for i, *_ in refs}, key=lambda i: (D[i]['year'], D[i]['label']), reverse=True)
    subs = collections.Counter()
    for i, pid, sub, q in refs:
        if sub:
            subs[(sub, i)] += 1
    sub_dec = collections.Counter(s for (s, i) in subs)
    fnd = findings(a)
    co = cocited(a)
    # one quoted sentence per citing decision (the first one)
    first_q = {}
    for i, pid, sub, q in refs:
        first_q.setdefault(i, (pid, q))
    sub_html = ''
    if sub_dec:
        sub_html = '<h2>Paragraphs of the article cited</h2><ul class="subs">' + ''.join(
            f'<li><b>Article {a}{E(s)}</b> <span>cited in {k} decision{"s" if k != 1 else ""}</span>' + (f'<blockquote>{E(provision_text(a, s))}</blockquote>' if provision_text(a, s) and provision_text(a, s) != txt else '') + '</li>'
            for s, k in sub_dec.most_common(12)) + '</ul>'
    fnd_html = ''
    if fnd:
        seen = set(); items = []
        for i, v in sorted(fnd, key=lambda x: D[x[0]]['year'], reverse=True):
            if i in seen:
                continue
            seen.add(i)
            anchor = '' if v['para'] == 'pre' else '#' + v['para']
            items.append(f'<li><a href="{D[i]["url"]}{anchor}">{E(D[i]["short"])}</a> <span>{E(D[i]["label"])}, {E(D[i]["state"] or "")}, {D[i]["year"]}</span><blockquote>{E(v["q"])}</blockquote></li>')
        fnd_html = f'<h2>Decisions finding a violation of Article {a} ({len(seen)})</h2><p class="small">Sentences from the operative part of each decision, detected automatically. A decision can be missing here if its operative part is worded unusually.</p><ul class="quotes">{"".join(items)}</ul>'
    co_html = ''
    if co:
        co_html = f'<h2>Decisions most often cited alongside Article {a}</h2><p class="small">How many decisions cite the communication in the same paragraph as Article {a}.</p><ol class="dlist">' + ''.join(dec_card(D[j], f'<span class="cb alt">{k} paragraph{"s" if k != 1 else ""}</span>') for j, k in co) + '</ol>'
    cit_html = ''.join(f'<li><a href="{D[i]["url"]}#{first_q[i][0] if first_q[i][0] != "pre" else ""}">{E(D[i]["short"])}</a> <span>{E(D[i]["label"])}, {D[i]["year"]}</span><blockquote>{E(first_q[i][1])}</blockquote></li>' for i in decs[:60])
    more = f'<p class="small">Showing 60 of {len(decs)}. All of them are in the <a href="/caselaw/?a={a}">library filtered on Article {a}</a>.</p>' if len(decs) > 60 else ''
    prev_n = a - 1 if str(a - 1) in CH else None
    next_n = a + 1 if str(a + 1) in CH else None
    pn = '<nav class="pnav" aria-label="Other articles">' + (f'<a href="{prov_url(prev_n)}">← Article {prev_n}</a>' if prev_n else '<span></span>') + (f'<a href="{prov_url(next_n)}">Article {next_n} →</a>' if next_n else '') + '</nav>'
    body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">African Charter on Human and Peoples' Rights</p><h1>Article {a}</h1>
<blockquote class="atext">{E(txt)}</blockquote>
<div class="stats dark"><div class="stat"><b>{len(decs)}</b><span>decisions citing it</span></div><div class="stat"><b>{len({i for i, _ in fnd})}</b><span>finding it violated</span></div><div class="stat"><b>{min((D[i]['year'] for i in decs), default='–')}</b><span>first cited</span></div><div class="stat"><b>{max((D[i]['year'] for i in decs), default='–')}</b><span>latest</span></div></div>
</div></div>
<div class="band"><div class="wrap narrow">{sub_html}{fnd_html}{co_html}
<h2>Every decision citing Article {a}</h2><p class="small">With the first sentence in each decision that cites it.</p><ul class="quotes">{cit_html}</ul>{more}{pn}</div></div>'''
    write(prov_url(a), page(prov_url(a), f"Article {a} of the African Charter in the caselaw · African Standards",
                            f"Text of Article {a} of the African Charter on Human and Peoples' Rights and the {len(decs)} African Commission decisions that cite it.", body,
                            crumbs=[('Caselaw', '/caselaw/'), ('African Charter', '/caselaw/charter/'), (f'Article {a}', None)]))


# ---------------------------------------------------------------- other instruments
def build_instruments():
    lis = []
    for k, ins in INS.items():
        if k == 'charter':
            continue
        refs = [(d['i'], r) for d in D for r in d['refs'] if r['ins'] == k]
        decs = sorted({i for i, _ in refs}, key=lambda i: D[i]['year'], reverse=True)
        lis.append(f'<li><a href="/caselaw/instruments/{k}/"><b>{E(ins["name"])}</b></a><span class="m">cited in {len(decs)} decision{"s" if len(decs) != 1 else ""}</span></li>')
        arts = collections.Counter()
        for i, r in refs:
            if r['art']:
                arts[r['art']] += 1
        art_dec = collections.defaultdict(set)
        for i, r in refs:
            if r['art']:
                art_dec[r['art']].add(i)
        word = 'Rule' if k == 'rules-of-procedure' else 'Article'
        art_html = ''
        if art_dec:
            art_html = f'<h2>{word}s cited</h2><ul class="subs">' + ''.join(
                f'<li><b>{word} {a}</b> <span>in {len(s)} decision{"s" if len(s) != 1 else ""}</span>' + (f'<blockquote>{E(ins["articles"][str(a)][:900])}</blockquote>' if ins['articles'].get(str(a)) else '') + '</li>'
                for a, s in sorted(art_dec.items(), key=lambda x: -len(x[1]))[:25]) + '</ul>'
        if k == 'rules-of-procedure':
            art_html += '<p class="small">The Commission has adopted several versions of its Rules of Procedure (1988, 1995, 2010, 2020), and rule numbers differ between them. The text of the Rules is not in this record, so only the citations are shown.</p>'
        first = {}
        for i, r in refs:
            first.setdefault(i, r)
        cit = ''.join(f'<li><a href="{D[i]["url"]}#{first[i]["para"]}">{E(D[i]["short"])}</a> <span>{E(D[i]["label"])}, {D[i]["year"]}</span><blockquote>{E(first[i]["q"])}</blockquote></li>' for i in decs)
        src = f' (<a href="{E(ins["source"])}">source</a>)' if ins.get('source') else ''
        body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Instrument</p><h1>{E(ins["name"])}</h1>
<p class="lede">Cited in {len(decs)} decision{"s" if len(decs) != 1 else ""} on communications{src}.</p></div></div>
<div class="band"><div class="wrap narrow">{art_html}<h2>Decisions citing it</h2><p class="small">With the first sentence in each decision that names it.</p><ul class="quotes">{cit}</ul></div></div>'''
        write(f'/caselaw/instruments/{k}/', page(f'/caselaw/instruments/{k}/', f'{ins["name"]} in the caselaw · African Standards',
                                                 f'The African Commission decisions on communications that cite the {ins["name"]}.', body,
                                                 crumbs=[('Caselaw', '/caselaw/'), ('Instruments', '/caselaw/instruments/'), (ins['short'], None)]))
    ch_n = len({d['i'] for d in D if d['arts']})
    body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Instruments</p><h1>African legal instruments in the caselaw</h1>
<p class="lede">The African treaties and the Commission's Rules of Procedure, as cited in decisions on communications.</p></div></div>
<div class="band"><div class="wrap narrow"><ul class="dlist"><li class="dc"><a href="/caselaw/charter/"><b>African Charter on Human and Peoples' Rights</b></a><span class="m">cited in {ch_n} decisions, article by article</span></li>{''.join(f'<li class="dc">{x[4:]}' for x in lis)}</ul>
<p class="small">Citations of non-African instruments (the UN covenants, other regional conventions) and of national laws are not tracked.</p></div></div>'''
    write('/caselaw/instruments/', page('/caselaw/instruments/', 'African legal instruments in the caselaw · African Standards',
                                        'The African Charter, its protocols, other African treaties and the Rules of Procedure, with the decisions on communications that cite them.', body,
                                        crumbs=[('Caselaw', '/caselaw/'), ('Instruments', None)]))


# ---------------------------------------------------------------- network layouts
def main_component(nodes, edges):
    G = nx.Graph(); G.add_nodes_from(nodes); G.add_edges_from((a, b) for a, b in edges if a in G and b in G)
    return max(nx.connected_components(G), key=len) if G.number_of_nodes() else set()


def layout(nodes, edges, seed=7, k=None, iters=300):
    G = nx.Graph()
    G.add_nodes_from(nodes)
    G.add_edges_from((a, b) for a, b in edges if a in G and b in G)
    init = nx.kamada_kawai_layout(G) if G.number_of_nodes() <= 600 else None
    pos = nx.spring_layout(G, seed=seed, k=k, iterations=60, pos=init) if init else nx.spring_layout(G, seed=seed, k=k, iterations=iters)
    xs = sorted(p[0] for p in pos.values()); ys = sorted(p[1] for p in pos.values())
    q = lambda v, f: v[min(len(v) - 1, int(f * len(v)))]
    mnx, mxx, mny, mxy = q(xs, .01), q(xs, .99), q(ys, .01), q(ys, .99)
    cl = lambda v: min(1, max(0, v))
    return {n: (cl((p[0] - mnx) / (mxx - mnx or 1)), cl((p[1] - mny) / (mxy - mny or 1))) for n, p in pos.items()}


THEME_COL = {'exhaustion-of-local-remedies': '#e0ae2a', 'fair-trial': '#36a05f', 'torture-and-ill-treatment': '#c2553a',
             'freedom-of-expression': '#3b7dd8', 'peoples-rights-land-and-resources': '#8a5cc7'}


def svg_network(nodes, edges, size_of, W=1000, H=700, label_top=12, theme=None, idp='net'):
    """Timeline bubble chart: x = year of the decision, size = how often it is cited.
    Circles are packed so they don't overlap; citation lines show for the decision in focus."""
    pad_l, pad_r, pad_t, pad_b = 30, 30, 30, 46
    yrs = [int(D[n]['year']) for n in nodes]
    y0, y1 = min(yrs), max(yrs)
    X = lambda y: pad_l + (y - y0 + .5) / (y1 - y0 + 1) * (W - pad_l - pad_r)
    mx = max(size_of(n) for n in nodes) or 1
    R = {n: 3.5 + 26 * math.sqrt(size_of(n) / mx) for n in nodes}
    mid = pad_t + (H - pad_t - pad_b) / 2
    placed, P = [], {}
    for n in sorted(nodes, key=lambda n: -R[n]):
        x = X(int(D[n]['year'])) + ((hash(D[n]['id']) % 100) / 100 - .5) * (W / (y1 - y0 + 1)) * .6
        best = None
        for k in range(0, 4000):
            dy = (k // 2 + 1) * 1.5 * (1 if k % 2 else -1) if k else 0
            y = mid + dy
            if y - R[n] < pad_t or y + R[n] > H - pad_b:
                if abs(dy) > H:
                    break
                continue
            if all((x - px) ** 2 + (y - py) ** 2 >= (R[n] + pr + 1.2) ** 2 for px, py, pr in placed):
                best = y; break
        if best is None:
            best = mid
        placed.append((x, best, R[n])); P[n] = (x, best)
    e_svg = ''.join(f'<line x1="{P[a][0]:.0f}" y1="{P[a][1]:.0f}" x2="{P[b][0]:.0f}" y2="{P[b][1]:.0f}" data-s="{a}" data-t="{b}"/>' for a, b in edges if a in P and b in P)
    n_svg = []
    for n in sorted(nodes, key=lambda n: -R[n]):
        d = D[n]
        th = theme or (d['themes'][0] if d['themes'] else '')
        col = THEME_COL.get(th, '#7c8a80')
        n_svg.append(f'<a href="{d["url"]}" data-n="{n}" data-th="{" ".join(d["themes"])}" aria-label="{E(d["short"])}, {E(d["label"])}, {d["year"]}, cited by {len(citedby[n])}"><circle cx="{P[n][0]:.1f}" cy="{P[n][1]:.1f}" r="{R[n]:.1f}" fill="{col}"/></a>')
    # labels for the largest bubbles, kept apart from each other
    lab, boxes = [], []
    for n in sorted(nodes, key=lambda n: -size_of(n))[:label_top]:
        t = short_label(D[n]); w = len(t) * 6.6
        x, y = P[n]
        for ly in (y - R[n] - 6, y + R[n] + 15):
            bx = (x - w / 2, ly - 12, x + w / 2, ly + 3)
            if pad_t - 10 < bx[1] and bx[3] < H - pad_b + 4 and not any(bx[0] < c[2] and c[0] < bx[2] and bx[1] < c[3] and c[1] < bx[3] for c in boxes):
                boxes.append(bx); lab.append(f'<text x="{x:.0f}" y="{ly:.0f}" text-anchor="middle">{E(t)}</text>'); break
    ticks = ''.join(f'<g class="tick"><line x1="{X(y):.0f}" x2="{X(y):.0f}" y1="{pad_t}" y2="{H - pad_b + 6}"/><text x="{X(y):.0f}" y="{H - pad_b + 22}" text-anchor="middle">{y}</text></g>'
                    for y in range(y0, y1 + 1) if y % 5 == 0)
    return (f'<svg id="{idp}" class="net" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{idp}-t"><title id="{idp}-t">Decisions by year, each circle sized by how often later decisions cite it. Lines to the decisions it cites and that cite it appear when a circle is in focus.</title>'
            f'<g class="ticks" aria-hidden="true">{ticks}</g><g class="edges">{e_svg}</g><g class="nodes">{"".join(n_svg)}</g><g class="labels" aria-hidden="true">{"".join(lab)}</g></svg>')


def short_label(d):
    """A label for a bubble: the complainant (or its acronym) and the respondent state."""
    s = d['short']
    head = re.split(r'\s+(?:/|v\.?|vs\.?|c\.)\s+|/', s)[0]
    acr = re.search(r'\(([A-Z][A-Z&\-]{2,9})\)', head)
    if acr:
        head = acr.group(1)
    else:
        head = re.sub(r'\s*\(.*?\)', '', head)
        head = re.split(r',|\s+and\s+|\s+&\s+|\s+et\s+', head)[0].strip()
        if len(head) > 24:
            head = head[:23].rsplit(' ', 1)[0] + '…'
    st = d['state'] or ''
    st = {'Democratic Republic of the Congo': 'DRC', 'Republic of the Congo': 'Congo', 'Central African Republic': 'CAR'}.get(st, st)
    return f'{head} v {st}' if st else head


def build_explorer():
    allnodes = [d['i'] for d in D if citedby[d['i']] or cites[d['i']]]
    alledges = [(a, b) for a in cites for b in cites[a]]
    comp = main_component(allnodes, alledges)
    nodes = [n for n in allnodes if n in comp]
    edges = [(a, b) for a, b in alledges if a in comp and b in comp]
    left = len(allnodes) - len(nodes)
    svg = svg_network(nodes, edges, lambda n: len(citedby[n]) + 0.5, W=1200, H=640, label_top=16)
    top = sorted(nodes, key=lambda n: -len(citedby[n]))[:30]
    rows = ''.join(f'<tr><td><a href="{D[n]["url"]}">{E(D[n]["short"])}</a></td><td>{E(D[n]["label"].replace("Communication ", ""))}</td><td>{D[n]["year"]}</td><td class="num">{len(citedby[n])}</td><td class="num">{len(cites[n])}</td></tr>' for n in top)
    filt = '<div class="chips" id="thf" role="group" aria-label="Highlight a theme"><button type="button" class="chip on" data-th="">All</button>' + ''.join(
        f'<button type="button" class="chip" data-th="{t["key"]}"><i class="dot" style="background:{THEME_COL[t["key"]]}"></i>{E(t["name"])}</button>' for t in THEMES) + '</div>'
    body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Citation map</p><h1>How the decisions cite each other</h1>
<p class="lede">{len(nodes)} decisions linked to each other by {len(edges):,} citations{f' ({left} more decisions cite each other only in small separate groups and are not drawn)' if left else ''}. Each decision sits at its year; the bigger the circle, the more later decisions cite it. Point at a circle, or move to it with the Tab key, to draw its citations. Colour shows the first theme of each decision; decisions in none of the five themes are grey.</p>
{filt}</div></div>
<div class="band tight"><div class="wrap"><div class="netbox" id="netbox">{svg}<div class="ntip" id="ntip" role="status" aria-live="polite"></div></div>
<p class="small">Hover or focus a circle to see the decision and its links; select it to open the decision. The same information is in the table below.</p></div></div>
<div class="band paper"><div class="wrap"><h2>The 30 most cited decisions</h2><div class="tscroll"><table class="ctab"><thead><tr><th scope="col">Decision</th><th scope="col">Communication</th><th scope="col">Year</th><th scope="col">Cited by</th><th scope="col">Cites</th></tr></thead><tbody>{rows}</tbody></table></div></div></div>
<script type="application/json" id="netdata">{json.dumps({str(n): {'t': D[n]['short'], 'l': D[n]['label'], 'y': D[n]['year'], 'cb': len(citedby[n]), 'c': len(cites[n])} for n in nodes}, ensure_ascii=False).replace('</', '<\\/')}</script>'''
    write('/caselaw/explorer/', page('/caselaw/explorer/', 'Citation map of the African Commission caselaw · African Standards',
                                     f'An interactive map of {len(edges):,} citations between {len(nodes)} decisions of the African Commission on Human and Peoples\' Rights.', body,
                                     crumbs=[('Caselaw', '/caselaw/'), ('Citation map', None)]))


# ---------------------------------------------------------------- themes
def build_themes():
    cards = []
    for th in THEMES:
        members = [d['i'] for d in D if th['key'] in d['themes']]
        ms = set(members)
        intheme = {j: len(citedby[j] & ms) for j in members}
        # citations made in a paragraph that also cites one of the theme's articles
        tarts = set(th['arts'])
        on_point = collections.defaultdict(list)   # cited j -> [(citing i, cite)]
        art_rx = re.compile(r'\bArt(?:icle)?s?\.?\s+(?:[\d\s(),a-z&]{0,30}?\b)?(?:' + '|'.join(str(a) for a in sorted(tarts)) + r')\b(?!\s*(?:/|v\.?\s|vs\.?\s|c\.\s|c/|Eritrea|Eastern|Global|and\s+Others))', re.I)
        adm_rx = re.compile(r'exhaust|local remed|admissib|Article\s+56|Rule\s+\d|épuis|recevab', re.I)
        for i in members:
            paras = {p['id']: p['t'] for p in D[i]['paras']}
            for c in D[i]['cites']:
                if c['to'] == i or c['para'] not in paras:
                    continue
                t = paras[c['para']]
                pos = [m.start() for m in NUM.finditer(t) if norm_num(*m.groups()) == c['num']]
                near = any(abs(a.start() - x) < 400 for x in pos for a in art_rx.finditer(t))
                if not near:
                    continue
                if th['key'] != 'exhaustion-of-local-remedies' and any(adm_rx.search(t[max(0, x - 300):x + 200]) for x in pos):
                    continue
                on_point[c['to']].append((i, c))
        op = {j: len({i for i, _ in v}) for j, v in on_point.items()}
        ranked = sorted(op, key=lambda j: (-op[j], -len(citedby[j])))
        keyc = [j for j in ranked if op[j] > 1][:12]
        yrs = sorted(int(D[j]['year']) for j in members if D[j]['year'])
        outc = collections.Counter(o for j in members for o in (D[j]['outcome'] or ['Not recorded in the Digital Library']))
        sts = collections.Counter(D[j]['state'] for j in members if D[j]['state'])
        cards.append((th, len(members), keyc[:3]))
        arts_txt = ' or '.join(f'Article {a}' for a in th['arts'][:1]) if len(th['arts']) == 1 or th['key'] != 'peoples-rights-land-and-resources' else 'Articles 19 to 24'
        if th['key'] == 'fair-trial':
            arts_txt = 'Article 7 or 26'
        kc_html = []
        for j in keyc:
            uses = on_point[j]
            pins = collections.Counter(c['pin'] for i, c in uses if c['pin'] and f"p{c['pin']}" in D[j]['para_ids'])
            clean = [(i, c) for i, c in uses if is_clean(c['q'])]
            ex = sorted(clean, key=lambda x: D[x[0]]['year'], reverse=True)[:1]
            pin_txt = ''
            if pins:
                (pn, pk), = pins.most_common(1)
                p = next(x for x in D[j]['paras'] if x['n'] == pn)
                pin_txt = f'<p class="small">The paragraph most often cited by number for this: <a href="{D[j]["url"]}#p{pn}">paragraph {pn}</a> ({pk} decision{"s" if pk != 1 else ""}):</p><blockquote>{E(p["t"][:700])}{"…" if len(p["t"]) > 700 else ""}</blockquote>'
            ex_txt = ''
            if ex:
                i, c = ex[0]
                ex_txt = f'<p class="small">For example, <a href="{D[i]["url"]}#{c["para"]}">{E(D[i]["short"])}</a> ({D[i]["year"]}):</p><blockquote>{E(c["q"])}</blockquote>'
            kc_html.append(f'<li class="kc"><h3><a href="{D[j]["url"]}">{E(D[j]["short"])}</a></h3><p class="m">{E(D[j]["label"])} · {E(D[j]["state"] or "")} · {D[j]["year"]} · {E(outcome_txt(D[j]))}</p>'
                           f'<p><b>Cited next to {arts_txt} by {op[j]} decision{"s" if op[j] != 1 else ""} in this theme.</b> Cited by {len(citedby[j])} decisions in all.</p>{pin_txt}{ex_txt}</li>')
        # provisions in theme
        pc = collections.Counter()
        for i in members:
            for a in D[i]['arts']:
                pc[a] += 1
        prov_html = ''.join(f'<li><a href="{prov_url(a)}">Article {a}</a> <span>{n} decision{"s" if n != 1 else ""}</span></li>' for a, n in pc.most_common(10) if str(a) in CH)
        # mini network: theme decisions linked inside the theme
        sub_nodes = [j for j in members if (citedby[j] & ms) or (cites[j] & ms)]
        sub_edges = [(a, b) for a in sub_nodes for b in cites[a] if b in ms]
        comp = main_component(sub_nodes, sub_edges)
        sub_nodes = [j for j in sub_nodes if j in comp]
        sub_edges = [(a, b) for a, b in sub_edges if a in comp and b in comp]
        svg = svg_network(sub_nodes, sub_edges, lambda n: intheme.get(n, 0) + 0.5, W=1000, H=620, label_top=10, idp='tnet') if sub_nodes else ''
        all_list = '<ol class="dlist">' + ''.join(dec_card(D[j]) for j in sorted(members, key=lambda j: D[j]['year'], reverse=True)) + '</ol>'
        std = f' The Commission\'s standards on this theme are on the <a href="{th["std"]}">standards page</a>.' if th['std'] else ''
        body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Theme</p><h1>{E(th["name"])}</h1>
<p class="lede">{len(members)} decisions, {yrs[0]} to {yrs[-1]}. Which decisions belong here: {E(th["rule"])}{std}</p>
<div class="stats dark"><div class="stat"><b>{len(members)}</b><span>decisions</span></div><div class="stat"><b>{outc.get("Decided on merits", 0)}</b><span>decided on the merits</span></div><div class="stat"><b>{outc.get("Ruled inadmissible", 0)}</b><span>ruled inadmissible</span></div><div class="stat"><b>{len(sts)}</b><span>states concerned</span></div></div>
</div></div>
<div class="band"><div class="wrap"><h2>The jurisprudence most relied on</h2>
<p class="small">Ranked by how many decisions in this theme cite them within a few lines of {arts_txt} of the African Charter, the provisions at the heart of the theme. For themes other than exhaustion of local remedies, citations made on admissibility are left out. Quotations are word for word from the decisions.</p>
<ol class="kcs">{"".join(kc_html)}</ol></div></div>
<div class="band paper"><div class="wrap"><h2>Citations inside the theme</h2><p class="small">Each circle is a decision in this theme, sized by how often other decisions in the theme cite it.</p><div class="netbox" id="netbox">{svg}<div class="ntip" id="ntip" role="status" aria-live="polite"></div></div></div></div>
<div class="band"><div class="wrap two"><section><h2>Charter articles cited most in this theme</h2><ul class="lks big">{prov_html}</ul></section>
<section><h2>States concerned most often</h2><ul class="lks big">{"".join(f'<li>{flag(s)} <a href="/caselaw/?s={E(s)}">{E(s)}</a> <span>{n}</span></li>' for s, n in sts.most_common(10))}</ul></section></div></div>
<div class="band paper"><div class="wrap"><details><summary><h2>All {len(members)} decisions in this theme</h2></summary>{all_list}</details></div></div>
<script type="application/json" id="netdata">{json.dumps({str(n): {'t': D[n]['short'], 'l': D[n]['label'], 'y': D[n]['year'], 'cb': intheme.get(n, 0), 'c': len(cites[n] & ms)} for n in sub_nodes}, ensure_ascii=False).replace('</', '<\\/')}</script>'''
        write(f'/caselaw/themes/{th["key"]}/', page(f'/caselaw/themes/{th["key"]}/', f'{th["name"]}: key decisions of the African Commission · African Standards',
                                                   f'The {len(members)} African Commission decisions on {th["name"].lower()}, and the jurisprudence they rely on most, with quotations.', body,
                                                   crumbs=[('Caselaw', '/caselaw/'), ('Themes', '/caselaw/themes/'), (th['name'], None)]))
    cs = ''.join(f'<li class="tc" style="--c:{THEME_COL[t["key"]]}"><a href="/caselaw/themes/{t["key"]}/"><h2 class="h3">{E(t["name"])}</h2></a><p>{n} decisions. Most relied on: ' + '; '.join(f'<a href="{D[j]["url"]}">{E(D[j]["short"])}</a>' for j in k) + f'</p><p class="small">{E(t["rule"])}</p></li>' for t, n, k in cards)
    body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Themes</p><h1>Five themes to explore</h1>
<p class="lede">Five areas where the Commission's decisions build most on each other. Each page shows the decisions most relied on, quoted, and how they link.</p></div></div>
<div class="band"><div class="wrap"><ul class="tcs">{cs}</ul></div></div>'''
    write('/caselaw/themes/', page('/caselaw/themes/', 'Themes in the caselaw of the African Commission · African Standards',
                                   'Exhaustion of local remedies, fair trial, torture, freedom of expression and peoples\' rights: the key decisions of the African Commission.', body,
                                   crumbs=[('Caselaw', '/caselaw/'), ('Themes', None)]))


# ---------------------------------------------------------------- most cited provisions
def build_provisions():
    # provision level: article + paragraph (e.g. 7(1)(c)), counted once per decision
    pdec = collections.defaultdict(set)
    adec = collections.defaultdict(set)
    for d in D:
        for r in d['refs']:
            if r['ins'] == 'charter' and r['art'] and str(r['art']) in CH:
                adec[r['art']].add(d['i'])
                if r['sub']:
                    pdec[(r['art'], r['sub'])].add(d['i'])
    top_a = sorted(adec, key=lambda a: -len(adec[a]))[:12]
    blocks = []
    for a in top_a:
        decs = adec[a]
        fnd = {i for i, _ in findings(a)}
        co = cocited(a, limit=4)
        subs = sorted([(s, len(v)) for (aa, s), v in pdec.items() if aa == a], key=lambda x: -x[1])[:4]
        yrs = sorted(int(D[i]['year']) for i in decs)
        by_decade = collections.Counter((y // 10) * 10 for y in yrs)
        spark = ''.join(f'<span title="{dc}s: {by_decade.get(dc, 0)}" style="--h:{by_decade.get(dc, 0) / max(by_decade.values()) * 100:.0f}%"><i></i><em>{str(dc)[2:]}s</em></span>' for dc in range(1980, 2030, 10))
        sub_txt = ''
        if subs:
            sub_txt = '<ul class="subs">' + ''.join(f'<li><b>Article {a}{E(s)}</b> <span>{k} decision{"s" if k != 1 else ""}</span>' + (f'<blockquote>{E(provision_text(a, s))}</blockquote>' if provision_text(a, s) and provision_text(a, s) != CH[str(a)] else '') + '</li>' for s, k in subs) + '</ul>'
        co_txt = ''
        if co:
            co_txt = f'<p><b>Decisions most often cited in the same paragraph as Article {a}:</b></p><ol class="lks">' + ''.join(f'<li><a href="{D[j]["url"]}">{E(D[j]["short"])}</a> <span>{E(D[j]["label"].replace("Communication ", ""))}, {D[j]["year"]}: {k} decision{"s" if k != 1 else ""}</span></li>' for j, k in co) + '</ol>'
        latest = sorted(fnd, key=lambda i: D[i]['year'], reverse=True)[:1]
        ex = ''
        if latest:
            i = latest[0]
            v = next(v for v in D[i]['violations'] if v['art'] == a)
            ex = f'<p><b>Most recent finding of a violation:</b> <a href="{D[i]["url"]}">{E(D[i]["short"])}</a> ({D[i]["year"]})</p><blockquote>{E(v["q"])}</blockquote>'
        blocks.append(f'''<li class="pv" id="article-{a}"><div class="pvh"><h2><a href="{prov_url(a)}">Article {a}</a></h2><p class="m">Cited in <b>{len(decs)}</b> decisions, {yrs[0]} to {yrs[-1]}. Violation found in <b>{len(fnd)}</b>.</p><div class="spark" aria-hidden="true">{spark}</div></div>
<blockquote class="atext">{E(CH[str(a)][:900])}{"…" if len(CH[str(a)]) > 900 else ""}</blockquote>{sub_txt}{co_txt}{ex}</li>''')
    # most cited paragraphs of decisions (pinpoint citations)
    pc = collections.Counter()
    for d in D:
        seen = set()
        for c in d['cites']:
            if c['pin'] and f"p{c['pin']}" in D[c['to']]['para_ids'] and (c['to'], c['pin']) not in seen:
                seen.add((c['to'], c['pin'])); pc[(c['to'], c['pin'])] += 1
    pp = []
    for (j, n), k in pc.most_common(15):
        p = next(x for x in D[j]['paras'] if x['n'] == n)
        arts = sorted({r['art'] for r in D[j]['refs'] if r['para'] == p['id'] and r['ins'] == 'charter' and str(r['art']) in CH})
        at = (' Charter articles named in it: ' + ', '.join(f'<a href="{prov_url(a)}">{a}</a>' for a in arts) + '.') if arts else ''
        pp.append(f'<li><h3><a href="{D[j]["url"]}#p{n}">{E(D[j]["short"])}, paragraph {n}</a></h3><p class="m">{E(D[j]["label"])}, {D[j]["year"]} · cited by paragraph number in <b>{k}</b> decisions.{at}</p><blockquote>{E(p["t"][:900])}{"…" if len(p["t"]) > 900 else ""}</blockquote></li>')
    body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Most cited provisions</p><h1>The provisions and paragraphs the caselaw turns on</h1>
<p class="lede">The articles of the African Charter cited in the most decisions, with their text, the decisions most often cited alongside them and the latest finding of a violation. Then the paragraphs of decisions that later decisions cite by number most often. Every figure counts decisions, and every quotation is word for word.</p></div></div>
<div class="band"><div class="wrap narrow"><ol class="pvs">{"".join(blocks)}</ol></div></div>
<div class="band paper"><div class="wrap narrow"><h2>The most cited paragraphs of decisions</h2><p class="small">Counted when a later decision cites the communication and gives the paragraph number, for example "para 31".</p><ol class="pps">{"".join(pp)}</ol></div></div>'''
    write('/caselaw/provisions/', page('/caselaw/provisions/', 'Most cited provisions of the African Charter in the caselaw · African Standards',
                                       'The articles of the African Charter and the paragraphs of African Commission decisions cited most often, with their text and the decisions they shaped.', body,
                                       crumbs=[('Caselaw', '/caselaw/'), ('Most cited provisions', None)]))


# ---------------------------------------------------------------- method page
def build_about():
    n = len(D)
    pins = sum(1 for d in D for c in d['cites'] if c['pin'])
    body = f'''<div class="band head"><div class="wrap"><p class="eyebrow">Method</p><h1>How this caselaw section was made</h1></div></div>
<div class="band"><div class="wrap narrow prose">
<h2>Sources</h2>
<p>The {n} decisions on communications published by the African Commission on achpr.au.int, read in full from their PDFs in November 2026 (English where available, otherwise the version published). Outcomes come from the Commission's <a href="https://achpr-library.uwazi.io/">ACHPR Digital Library</a> where it records one. The texts, with their sources and the corrections made, are kept in the <a href="https://github.com/funkyfreedom/achpr-sources">achpr-sources</a> repository.</p>
<h2>Paragraphs</h2>
<p>The Commission numbers the paragraphs of its decisions. Numbers are taken as paragraphs only when they run in order (1, 2, 3…), allowing for a number the PDF conversion lost. Footnotes are printed inside the text in most of these PDFs, so a footnote appears in the paragraph next to which it was printed. Decisions without numbered paragraphs are shown in blocks.</p>
<h2>Citations of other decisions</h2>
<p>A citation is counted when a paragraph contains the number of another communication in the record (for example 155/96 or 155/1996) next to words such as "Communication", "case", "v." or a party name. Joined communications (for example 25/89, 47/90, 56/91 and 100/93) count as one decision. When several decisions concern one communication, the citation goes to the longest text, usually the decision on the merits. When the citation gives a paragraph ("para 31"), that paragraph is opened; {pins:,} citations do.</p>
<h2>Citations of African instruments</h2>
<p>An article is counted for an instrument when the text says so ("Article 7(1)(c) of the African Charter"). An article with no instrument named is counted for the African Charter only if the paragraph names the Charter and no other treaty. Articles followed by the name of another text ("of the Constitution", "of the Penal Code", the UN covenants) are not counted. The texts of the African instruments are those the Commission publishes.</p>
<h2>Violations found</h2>
<p>Taken only from the operative part at the end of a decision ("For these reasons, the Commission finds…"), only from sentences that say an article was violated and not from those that say it was not, and never for decisions recorded as inadmissible, struck out or withdrawn. The sentence itself is shown each time, so it can be checked. Some decisions word their operative part in ways this reading misses, so these lists can be incomplete.</p>
<h2>Themes</h2>
<ul>{"".join(f'<li><b>{E(t["name"])}</b>: {E(t["rule"])}</li>' for t in THEMES)}</ul>
<p>A decision can be in several themes. The themes are a way into the caselaw, not a classification by the Commission.</p>
<h2>What to keep in mind</h2>
<p>These are machine readings of PDFs, some of them scanned. Every page links to the Commission's original, which is the authoritative text. Corrections are welcome through the <a href="/contact/">contact page</a>, and the scripts are in the <a href="https://github.com/funkyfreedom/africanstandards/tree/main/pipeline">pipeline folder</a> (caselaw_extract.py and caselaw_build.py).</p>
</div></div>'''
    write('/caselaw/about/', page('/caselaw/about/', 'How the caselaw section was made · African Standards',
                                  'Sources and method of the African Standards caselaw section: paragraphs, citations, instruments, findings and themes.', body,
                                  crumbs=[('Caselaw', '/caselaw/'), ('Method', None)]))


# ---------------------------------------------------------------- run
if __name__ == '__main__':
    keep = {'caselaw.css', 'caselaw.js', 'library.js', 'og-caselaw.png'}
    if os.path.isdir(OUT):
        for f in os.listdir(OUT):
            p = os.path.join(OUT, f)
            if f in keep:
                continue
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(OUT, exist_ok=True)
    build_library()
    for d in D:
        build_decision(d)
    build_charter()
    build_instruments()
    build_themes()
    build_explorer()
    build_provisions()
    build_about()
    open(os.path.join(OUT, 'sitemap.txt'), 'w').write('\n'.join(SITE + p for p in SITEMAP) + '\n')
    print('pages', len(SITEMAP))
    for t in THEMES:
        print(t['name'], sum(1 for d in D if t['key'] in d['themes']))
