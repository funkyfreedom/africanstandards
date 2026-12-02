"""Build 'View online' pages: one readable HTML page per document whose PDF text reads cleanly.

Inputs:  achpr-sources/index.csv and texts/ (ACHPR_SOURCES), pipeline/docs_quality.json (run docs_quality.py first),
         library.json (document order matches index.csv record numbers), caselaw/*/index.html (decision pages).
Outputs: docs/<slug>/index.html for each passing document, docs/docs.css, docs/docs.js,
         an 'h' field (the page to view online) added to each document in library.json and library.js,
         docs/sitemap.txt. Decisions on communications point to their existing /caselaw/ page instead.
"""
import csv, json, os, re, html, glob, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get('ACHPR_SOURCES', os.path.join(ROOT, '..', 'achpr-sources'))
SITE = 'https://africanstandards.org'
e = html.escape
R = list(csv.DictReader(open(os.path.join(SRC, 'index.csv'))))
Q = json.load(open(os.path.join(ROOT, 'pipeline', 'docs_quality.json')))
LIB = json.load(open(os.path.join(ROOT, 'library.json')))
assert len(LIB['docs']) == len(R), 'library.json and index.csv must list the same documents in the same order'

def slugify(s, n=70):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s[:n].rstrip('-') or 'document'

# decisions: page_url -> existing caselaw page
CASE = {}
for p in glob.glob(os.path.join(ROOT, 'caselaw', '*', 'index.html')):
    t = open(p, encoding='utf-8').read()
    for u in re.findall(r'href="(https://achpr\.au\.int/en/decisions-communications/[^"]+)"', t)[:1]:
        CASE[u] = '/caselaw/' + os.path.basename(os.path.dirname(p)) + '/'

# ------------------------------------------------------------------ text to blocks
# The stored texts hold one PDF page per line, with blank lines between pages: the original line breaks are gone.
# We rebuild paragraphs and headings from the wording: running headers/footers, numbered paragraphs, ALL-CAPS headings.
SEP = '-' * 72 + '\n'
CAPRUN = re.compile(r"((?:[A-ZÀ-Ý][A-ZÀ-Ý’'&/,()-]+\s+){1,14}[A-ZÀ-Ý][A-ZÀ-Ý’'&/,()-]+)")
def _strip_repeats(pages):
    def ngram(ws, k): return ' '.join(ws[:k]).lower()
    heads, tails = {}, {}
    for k in (12, 10, 8, 6, 5, 4):
        c = {}
        for p in pages:
            ws = p.split()
            if len(ws) > k: c[ngram(ws, k)] = c.get(ngram(ws, k), 0) + 1; c['$' + ' '.join(ws[-k:]).lower()] = c.get('$' + ' '.join(ws[-k:]).lower(), 0) + 1
        for g, n in c.items():
            if n >= 3 and n >= 0.25 * len(pages):
                (tails if g.startswith('$') else heads).setdefault(len(g.split()), set()).add(g.lstrip('$'))
    out = []
    for p in pages:
        ws = p.split()
        for k in sorted(heads, reverse=True):
            if ngram(ws, k) in heads[k]: ws = ws[k:]; break
        for k in sorted(tails, reverse=True):
            if ' '.join(ws[-k:]).lower() in tails[k]: ws = ws[:-k]; break
        while ws and re.fullmatch(r'\(?[0-9ivxlc]{1,5}\)?|page|-|–', ws[-1], re.I): ws = ws[:-1]
        while ws and re.fullmatch(r'\(?[0-9ivxlc]{1,5}\)?|-|–', ws[0], re.I): ws = ws[1:]
        out.append(' '.join(ws))
    return out

def blocks(path):
    t = open(os.path.join(SRC, path), encoding='utf-8', errors='ignore').read()
    t = t.split(SEP, 1)[1] if SEP in t else t
    pages = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n', t) if p.strip()]
    pages = [p for p in pages if len(re.findall(r'\.{5,}|…{2,}', p)) < 3]      # tables of contents
    pages = _strip_repeats(pages) if len(pages) >= 4 else pages
    stream = ''
    for p in pages:
        if not p: continue
        stream += (' ' if stream and not re.search(r'[.:;!?"”)]$', stream) else '\n\n') + p
    s = stream
    s = re.sub(r'\b([A-ZÀ-Ý]{4,})(?=[A-Z][a-z])', r'\1\n\n', s)                        # PREFACEThe
    s = re.sub(r'(?<=[a-z)\]”"][.!?])(?=[A-Z“"][a-z])', '\n\n', s)                    # enjoyed.As
    s = re.sub(r'(?<=[.;:!?"”)])\s*(?=\d{1,3}\.\s?[A-Z“"(])', '\n\n', s)                # numbered paragraphs
    s = re.sub(r'(?<=[.;:])\s+(?=\(?(?:[ivx]{1,4}|[a-h])\)\s|(?:[ivx]{1,4})\.\s+[A-Z])', '\n\n', s)  # (a) i) ii.
    s = re.sub(r"(?<=[.;:!?\"”)])\s+(?=(?:[A-ZÀ-Ý][A-ZÀ-Ý’'&/,()-]+\s+){1,14}[A-ZÀ-Ý][A-ZÀ-Ý’'&/,()-]{2,}\s+(?:\d{1,3}\.\s|[A-Z][a-z]))", '\n\n', s)  # ALL-CAPS heading after a sentence
    out = []
    for para in re.split(r'\n\s*\n', s):
        para = para.strip()
        if not para: continue
        # pull ALL-CAPS headings out of the start of a paragraph
        m = CAPRUN.match(para)
        if m and sum(c.isalpha() for c in m.group(1)) >= 8 and len(m.group(1).split()) <= 15:
            h = m.group(1).strip(' ,')
            rest = para[m.end():].strip()
            if rest and not re.match(r'^[a-z]', rest):
                out.append(('h', h)); para = rest
        # keep very long paragraphs readable: cut at sentence ends every ~180 words
        ws = para.split()
        if len(ws) > 350:
            sents = re.split(r'(?<=[.!?])\s+(?=[A-Z“"])', para); buf = ''
            for x in sents:
                buf = (buf + ' ' + x).strip()
                if len(buf.split()) > 180: out.append(('p', buf)); buf = ''
            if buf: out.append(('p', buf))
        else:
            out.append(('p', para))
    return out

HEAD = re.compile(r'^(PART|CHAPTER|SECTION|ANNEX(URE)?|APPENDIX|Part|Chapter|Section|Annex|Appendix)\b'
                  r'|^([IVXL]{1,6}|[A-H])[.)]\s+\S'
                  r'|^(Article|ARTICLE)\s+\d+')
def is_heading(s):
    if len(s) > 110 or len(s) < 3 or re.search(r'[.,;:]$', s): return False
    letters = [c for c in s if c.isalpha()]
    if len(letters) < 4: return False
    caps = sum(c.isupper() for c in letters) / len(letters)
    return bool(HEAD.match(s)) or (caps > 0.85 and 2 <= len(s.split()) <= 14)

# ------------------------------------------------------------------ page shell from the contact page
shell = open(os.path.join(ROOT, 'contact', 'index.html'), encoding='utf-8').read()
HEAD_END = shell.index('</head>')
pre_main = shell[:shell.index('<main')]
post_main = shell[shell.index('</main>') + 7:]
post_main = re.sub(r'<script>\s*document\.getElementById\(\'menu\'\)[\s\S]*?</script>\s*', '', post_main)
MENU_JS = "<script>document.getElementById('menu').addEventListener('click',function(){var n=document.getElementById('nav'),o=this.getAttribute('aria-expanded')==='true';this.setAttribute('aria-expanded',!o);n.classList.toggle('open',!o)});</script>\n"

def head_for(path, title, desc):
    h = pre_main
    h = re.sub(r'<title>.*?</title>', f'<title>{e(title)} · African Standards</title>', h, flags=re.S)
    h = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + e(desc), h)
    h = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + SITE + path, h)
    h = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + SITE + path, h)
    h = re.sub(r'(<meta (property|name)="(og|twitter):title" content=")[^"]*', lambda m: m.group(1) + e(title), h)
    h = re.sub(r'(<meta (property|name)="(og|twitter):description" content=")[^"]*', lambda m: m.group(1) + e(desc), h)
    h = h.replace('<meta property="og:type" content="website">', '<meta property="og:type" content="article">')
    return h.replace('</head>', '<link rel="stylesheet" href="/docs/docs.css">\n</head>')

TYPES = LIB['types']
pages, made = [], 0
used = set()
for i, (r, d) in enumerate(zip(R, LIB['docs'])):
    d.pop('h', None)
    if r['type'] == 'Decisions on Communications':
        if r['page_url'] in CASE: d['h'] = CASE[r['page_url']]
        continue
    q = Q.get(r['record'])
    if not q or not q['ok'] or r['text_status'] != 'full': continue
    bl = blocks(r['file'])
    if sum(len(b.split()) for _, b in bl) < 150: continue
    slug = f"{r['record']}-{slugify(r['title'], 60)}"
    path = f'/docs/{slug}/'
    used_ids, nav, body = set(), [], []
    pn = 0
    for kind, b in bl:
        if kind == 'h' or (len(b) < 110 and is_heading(b)):
            hid = slugify(b, 50)
            k = 2
            while hid in used_ids: hid = f'{slugify(b, 50)}-{k}'; k += 1
            used_ids.add(hid); nav.append((hid, b))
            body.append(f'<h2 id="{hid}">{e(b)}</h2>')
        else:
            pn += 1
            body.append(f'<p id="p{pn}">{e(b)}</p>')
    pages_n = int(r['pdf_pages'] or 0)
    long = pages_n > 3 or sum(len(b.split()) for _, b in bl) > 1500
    shownav = long and len(nav) >= 3
    pdf = r['pdf_read']
    ty = r['type']
    date = r['source_date'] or r['year']
    title = r['title']
    desc = f"Read online: {title} ({ty}, {r['year']}), from the African Commission on Human and Peoples' Rights. Text read from the Commission's PDF."[:300]
    side = ''
    if shownav:
        side = '<nav class="doc-nav" aria-label="Contents"><p class="doc-nav-h">Contents</p><ol>' + ''.join(f'<li><a href="#{h}">{e(t[:90])}</a></li>' for h, t in nav) + '</ol></nav>'
    search = ''
    if long:
        search = '<form class="doc-search" role="search" onsubmit="return false"><label for="dq">Find in this document</label><div><input id="dq" type="search" autocomplete="off"><button type="button" id="dprev" aria-label="Previous match">↑</button><button type="button" id="dnext" aria-label="Next match">↓</button><span id="dcount" aria-live="polite"></span></div></form>'
    main = f'''<main id="app" tabindex="-1"><section class="band pagehead"><div class="wrap"><div style="flex:1 1 420px">
<p class="crumbs"><a href="/">African Standards</a> › <a href="/types/{slugify(ty)}/">{e(ty)}</a></p>
<h1 tabindex="-1">{e(title)}</h1>
<p>{e(ty)}{', ' + e(date) if date else ''}{'. States: ' + e(r['states']) if r['states'] else ''}.</p>
<p class="doc-actions"><a class="btn" href="{e(pdf)}" target="_blank" rel="noopener">Download PDF</a> <a class="btn ghost" href="{e(r['page_url'])}" target="_blank" rel="noopener">Page on achpr.au.int</a></p>
</div></div></section>
<section class="band"><div class="wrap doc-wrap{' has-nav' if shownav else ''}">{side}<article class="doc-text" lang="{'fr' if re.search(r'[éèàù]', ' '.join(b for _, b in bl[:5])) and not re.search(r'\bthe\b', ' '.join(b for _, b in bl[:5])) else 'en'}">
<p class="doc-note">This text was read by software from the Commission’s PDF{' with text recognition' if r['ocr'] == 'yes' else ''}. Layout, tables and footnotes may be lost. The <a href="{e(pdf)}" target="_blank" rel="noopener">PDF</a> is the authoritative version.</p>
{search}
{''.join(body)}
</article></div></section></main>'''
    html_out = head_for(path, title, desc) + main + post_main.replace('</body>', (MENU_JS + ('<script src="/docs/docs.js" defer></script>\n' if long else '')) + '</body>')
    os.makedirs(os.path.join(ROOT, 'docs', slug), exist_ok=True)
    open(os.path.join(ROOT, 'docs', slug, 'index.html'), 'w', encoding='utf-8').write(html_out)
    d['h'] = path; pages.append(path); made += 1

json.dump(LIB, open(os.path.join(ROOT, 'library.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
open(os.path.join(ROOT, 'library.js'), 'w', encoding='utf-8').write('window.LIB=' + json.dumps(LIB, ensure_ascii=False, separators=(',', ':')) + ';')
open(os.path.join(ROOT, 'docs', 'sitemap.txt'), 'w').write('\n'.join(SITE + p for p in pages) + '\n')
print('pages built', made, '| decisions linked to caselaw', sum(1 for d in LIB['docs'] if d.get('h', '').startswith('/caselaw/')))
