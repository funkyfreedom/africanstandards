"""Extract the caselaw data behind /caselaw from the decision texts in achpr-sources.

Reads:  ../achpr-sources/index.csv, texts/decisions-on-communications/*.txt,
        texts/charter, texts/protocol, texts/convention (instrument texts),
        digital_library_records.json (outcome as recorded in the ACHPR Digital Library)
Writes: pipeline/out/caselaw_data.json

Every citation keeps the paragraph it was found in, so each one can be checked
against the source text. Nothing is inferred beyond what the patterns below match.
"""
import csv, json, os, re, sys, collections, unicodedata

SRC = os.environ.get('ACHPR_SOURCES', os.path.join(os.path.dirname(__file__), '..', '..', 'achpr-sources'))
OUT = os.path.join(os.path.dirname(__file__), 'out')
os.makedirs(OUT, exist_ok=True)


def slugify(s, n=80):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s).strip('-').lower()
    return s[:n].rstrip('-')


def norm_num(a, b):
    """'260', '2002' -> '260/02'."""
    a = str(int(a))
    if len(b) == 4 and b[:2] in ('19', '20'):
        b = b[2:]
    elif len(b) != 2:
        return None
    return f'{a}/{b}'


NUM = re.compile(r'(?<![\d/.])(\d{1,4})\s?/\s?(\d{2}|19\d\d|20\d\d)(?![\d/])')


def title_numbers(title):
    out = []
    for a, b in NUM.findall(title):
        n = norm_num(a, b)
        if n and n not in out:
            out.append(n)
    return out


# ---------- load decisions ----------
rows = [r for r in csv.DictReader(open(os.path.join(SRC, 'index.csv'))) if r['file'].startswith('texts/decisions-on')]
uw = {d['sharedId']: d for d in json.load(open(os.path.join(SRC, 'digital_library_records.json')))}


def read_body(path):
    t = open(os.path.join(SRC, path), encoding='utf-8').read()
    head, _, body = t.partition('-' * 72)
    return head, body.strip()


# Paragraph splitting: the Commission numbers paragraphs "38. Another rationale...".
# Candidate markers are kept only when they form a run 1, 2, 3... ; the longest run wins.
MARK = re.compile(r'(?:(?<=\s)|^)(\d{1,3})\s?\.\s+(?=[\[\(“"‘\'A-ZÀ-Ýa-z•])')


def split_paragraphs(body):
    cands = [(int(m.group(1)), m.start(), m.end()) for m in MARK.finditer(body)]
    best = []
    starts = [i for i, c in enumerate(cands) if c[0] <= 5]  # OCR can lose the first paragraphs
    for s in starts:
        run = [cands[s]]
        want = cands[s][0] + 1
        rest = cands[s + 1:]
        for k, c in enumerate(rest):
            nxt = [x[0] for x in rest[k + 1:k + 3]]
            # allow a number the PDF conversion lost (want+1, want+2), or a longer gap
            # when the numbering clearly carries on afterwards (n, n+1, n+2)
            if want <= c[0] <= want + 2 or (want < c[0] <= want + 40 and nxt == [c[0] + 1, c[0] + 2]):
                run.append(c); want = c[0] + 1
        if len(run) > len(best):
            best = run
    if len(best) < 3:
        # unnumbered decision: one block per blank-line chunk
        chunks = [c.strip() for c in re.split(r'\n\s*\n', body) if c.strip()]
        return [{'n': None, 'id': f's{i+1}', 't': c} for i, c in enumerate(chunks)], ''
    pre = body[:best[0][1]].strip()
    paras = []
    for i, (n, s, e) in enumerate(best):
        end = best[i + 1][1] if i + 1 < len(best) else len(body)
        txt = re.sub(r'\s+', ' ', body[e:end]).strip()
        paras.append({'n': n, 'id': f'p{n}', 't': txt})
    return paras, re.sub(r'\s+', ' ', pre)


decisions = []
for r in rows:
    head, body = read_body(r['file'])
    nums = title_numbers(r['title'])
    if not nums:  # recover from the start of the body, e.g. "Communication 780/22"
        m = re.search(r'[Cc]ommunications?\s+(?:No\.?\s*)?(\d{1,4})\s?/\s?(\d{2}|\d{4})', body[:3000])
        if m:
            nums = [norm_num(*m.groups())]
    nums = [n for n in nums if n]
    paras, pre = split_paragraphs(body)
    d = uw.get(r['digital_library_id']) or {}
    md = d.get('metadata') or {}
    outcome = [o['label'] for o in md.get('outcome') or [] if o.get('label')]
    base = os.path.basename(r['file'])[:-4]
    decisions.append({
        'id': base, 'slug': slugify(base, 90), 'title': r['title'], 'nums': nums,
        'year': r['year'], 'date': r['source_date'], 'states': [s.strip() for s in r['states'].split(';') if s.strip()],
        'sessions': [s.strip() for s in r['sessions'].split(';') if s.strip()],
        'page': r['page_url'], 'pdf': r['pdf_read'], 'uwazi': r['digital_library_id'],
        'status': r['text_status'], 'ocr': r['ocr'] == 'yes', 'outcome': outcome,
        'pre': pre, 'paras': paras, 'chars': len(body),
    })

# Several decisions can concern one communication (admissibility, merits, review).
# A citation of the number points to all of them; the main target is the longest text.
by_num = collections.defaultdict(list)
for i, d in enumerate(decisions):
    for n in d['nums']:
        by_num[n].append(i)
main_of = {n: max(ix, key=lambda i: decisions[i]['chars']) for n, ix in by_num.items()}

# ---------- citations of other communications ----------
CTX = re.compile(r'ommunication|\bComm\b|\bcase\b|decision|\bv\b\.?|\bvs\b\.?|/\s?[A-Z][a-z]|\bSee\b', re.I)
PIN = re.compile(r'^(?P<gap>[^;]{0,110}?)\bpara(?:graph)?s?\.?\s*(?P<n>\d{1,3})', re.I)
# the gap between the communication number and "para N" must not hold another reference
PIN_BREAK = re.compile(r'(?<![\d/.])\d{1,4}\s?/\s?\d{2,4}(?![\d/])|ommunication|Observations|Submissions|\bsupra\b|\bibid\b|\s\d{1,3}\s+[A-Z][a-z]+\s', re.I)


def sentence_at(text, pos):
    s = max(text.rfind('. ', 0, pos), text.rfind('; ', 0, pos), -1)
    e = text.find('. ', pos)
    e = len(text) if e < 0 else e + 1
    return text[s + 1:e].strip()[:600]


for i, d in enumerate(decisions):
    own = set(d['nums'])
    cites = []
    for p in d['paras']:
        seen = set()
        for m in NUM.finditer(p['t']):
            n = norm_num(*m.groups())
            if not n or n in own or n not in main_of:
                continue
            win = p['t'][max(0, m.start() - 200): m.end() + 200]
            if not CTX.search(win):
                continue
            tgt = main_of[n]
            pin = PIN.match(p['t'][m.end():])
            if pin and PIN_BREAK.search(pin.group('gap')):
                pin = None
            key = (tgt, pin.group('n') if pin else None)
            if key in seen:
                continue
            seen.add(key)
            cites.append({'to': tgt, 'num': n, 'para': p['id'], 'pin': int(pin.group('n')) if pin else None,
                          'q': sentence_at(p['t'], m.start())})
    d['cites'] = cites

# ---------- instruments ----------
INSTR = [
    # key, name, short, regex for "of the <instrument>", source text file
    ('charter', "African Charter on Human and Peoples' Rights", 'African Charter',
     r"(?:African\s+)?Charter(?!\s+on\s+(?:the\s+Rights\s+and\s+Welfare|Democracy))|\bACHPR\b", 'charter/1981-african-charter-on-human-and-peoples-rights.txt'),
    ('maputo-protocol', "Protocol to the African Charter on the Rights of Women in Africa (Maputo Protocol)", 'Maputo Protocol',
     r"Maputo\s+Protocol|Protocol\s+to\s+the\s+African\s+Charter\s+on\s+Human\s+and\s+Peoples.?\s+Rights\s+on\s+the\s+Rights\s+of\s+Women|Women.?s\s+Protocol", 'protocol/2003-protocol-to-the-african-charter-on-human-and-peoples-rights-on-the-rig.txt'),
    ('childrens-charter', "African Charter on the Rights and Welfare of the Child", "Children's Charter",
     r"African\s+Charter\s+on\s+the\s+Rights\s+and\s+Welfare\s+of\s+the\s+Child|\bACRWC\b|Children.?s\s+Charter", 'charter/1990-african-charter-on-the-rights-and-welfare-of-the-child.txt'),
    ('democracy-charter', "African Charter on Democracy, Elections and Governance", 'Democracy Charter',
     r"African\s+Charter\s+on\s+Democracy,?\s+Elections\s+and\s+Governance|\bACDEG\b", 'charter/2011-african-charter-on-democracy-elections-and-governance.txt'),
    ('court-protocol', "Protocol on the Establishment of an African Court on Human and Peoples' Rights", 'Court Protocol',
     r"Protocol\s+(?:to\s+the\s+African\s+Charter\s+on\s+Human\s+and\s+Peoples.?\s+Rights\s+)?on\s+the\s+Establishment\s+of\s+(?:an|the)\s+African\s+Court|Court\s+Protocol|African\s+Court\s+Protocol", 'protocol/1998-protocol-to-the-african-charter-on-human-and-peoples-rights-on-the-est.txt'),
    ('refugee-convention', "OAU Convention Governing the Specific Aspects of Refugee Problems in Africa", 'Refugee Convention',
     r"(?:OAU|AU)\s+(?:Refugee\s+)?Convention(?:\s+Governing\s+the\s+Specific\s+Aspects\s+of\s+Refugee\s+Problems)?|Convention\s+Governing\s+the\s+Specific\s+Aspects\s+of\s+Refugee", 'convention/1969-au-convention-governing-specific-aspects-of-refugee-problems-in-africa.txt'),
    ('rules-of-procedure', "Rules of Procedure of the African Commission", 'Rules of Procedure',
     r"Rules\s+of\s+Procedure", None),
]
INSTR_RX = {k: re.compile(rx, re.I) for k, _, _, rx, _ in INSTR}
OTHER_TREATY = re.compile(r"International\s+Covenant|ICCPR|ICESCR|European\s+Convention|American\s+Convention|Universal\s+Declaration|Convention\s+against\s+Torture|CEDAW|Convention\s+on\s+the\s+Rights\s+of\s+the\s+Child|Vienna\s+Convention|UN\s+Charter|Charter\s+of\s+the\s+United\s+Nations|OAU\s+Charter|Charter\s+of\s+the\s+OAU|Constitutive\s+Act|Constitution", re.I)

# "Article 7(1)(c)", "Articles 2, 4, 14, 16, 18(1), 21 and 24", "Art. 56(5)"
ART_LIST = re.compile(r"\b(Articles?|Arts?\.)\s+((?:(?:Articles?\s+)?(?:\d{1,2}|\(\s?[a-z]\s?\))(?:\s?\(\s?\d{1,2}(?:\s?(?:&|and|et|,)\s?\d{1,2})*\s?\))?(?:\s?\(\s?[a-z]\s?\))*(?:\s*(?:,|and|et|&|-|–)\s*)*)+)", re.I)
ONE_ART = re.compile(r"(\d{1,2})((?:\s?\(\s?\d{1,2}\s?\))?)((?:\s?\(\s?[a-z]\s?\))?)")
RULE_LIST = re.compile(r"\bRules?\s+((?:\d{1,3}(?:\s?\(\s?\d{1,2}\s?\))?(?:\s?\(\s?[a-z]\s?\))?(?:\s*(?:,|and|&)\s*)?)+)", re.I)


def parse_articles(s):
    """'2, 4, 7(1)(b), (c), (d) and 26' -> [(2,'',''),(4,'',''),(7,'(1)','(b)'),(7,'(1)','(c)'),(7,'(1)','(d)'),(26,'','')]"""
    out, last = [], None
    s = re.sub(r'\s+', '', re.sub(r'Articles?', ',', s, flags=re.I))
    for tok in re.findall(r'\d{1,2}(?:\(\d{1,2}(?:(?:&|and|et|,)\d{1,2})*\))?(?:\([a-z]\))*|\([a-z]\)', s):
        m = re.match(r'(\d{1,2})?(\((?:\d|&|,|and|et)*\))?((?:\([a-z]\))*)$', tok)
        if not m:
            continue
        a, p, l = m.groups()
        if a:
            subs = ['(%s)' % x for x in re.findall(r'\d{1,2}', p)] if p else ['']
            letters = re.findall(r'\([a-z]\)', l) or ['']
            for sp in subs:
                last = (int(a), sp)
                for x in letters:
                    out.append((last[0], last[1], x))
        elif last and l:  # bare "(c)" continues the previous article
            out.append((last[0], last[1], l))
    return out


def is_org_article19(text, m):
    """'Article 19' the organisation (Article 19 v Eritrea, ARTICLE 19 Eastern Africa), not the Charter article."""
    if not re.match(r'(?i)articles?\s+19\s*$', m.group(0).strip()) and not re.match(r'(?i)article\s+19\b(?!\s*\()', m.group(0)):
        return False
    tail = text[m.end():m.end() + 60]
    head = text[max(0, m.start() - 40):m.start()]
    if re.match(r'\s*(?:case|decision|communication|to\s+(?!be\b)[a-z]+|v\.?,?\s|vs\.?\s|/|c\.\s|c/|\(|,\s*(?:the\s+)?(?:Global|International|Eastern|Kenya)|Eastern|Global|and\s+(?:Others|the|Interights|Media|Open)|\s*-?\s*Eritrea|\s+(?:had|has|was|is|argued|submitted|filed|states|alleges))', tail):
        return True
    if m.group(0).isupper() or re.search(r'(?i)(?:by|from|advise|inform|NGO|organisation|organization|[0-9]{3}/[0-9]{2,4}\s*[-–:]?)\s*$', head):
        return True
    return False


def instrument_after(text, end):
    """The instrument named in 'of the ...' right after an article list, if any."""
    tail = text[end:end + 140]
    m = re.match(r"\s*(?:of|under|in|de\s+la|de\s+l.|du)\s+(?:the\s+)?(.{0,130})", tail, re.I | re.S)
    if not m:
        return 'none'
    t = m.group(1)
    # the earliest instrument named wins
    best = None
    for k, rx in INSTR_RX.items():
        mm = rx.match(t) or (rx.search(t[:70]) if k != 'charter' else None)
        if mm and (best is None or mm.start() < best[1]):
            best = (k, mm.start())
    mo = OTHER_TREATY.match(t)
    if mo and (best is None or mo.start() <= best[1]):
        return 'other'
    if best:
        return best[0]
    if re.match(r"(?:said|same|present|this)\s+(?:Charter)", t, re.I):
        return 'charter'
    # "of the Penal Code", "of the Constitution of Kenya": a text we don't track
    return 'other'


for d in decisions:
    refs = []
    org19 = 'article 19' in d['title'].lower()
    for p in d['paras']:
        t = p['t']
        mentions_charter = bool(re.search(r"African\s+Charter|the\s+Charter\b|la\s+Charte\b", t))
        mentions_other = bool(OTHER_TREATY.search(t)) or any(INSTR_RX[k].search(t) for k in INSTR_RX if k not in ('charter', 'rules-of-procedure'))
        seen = set()
        for m in ART_LIST.finditer(t):
            if is_org_article19(t, m):
                continue
            ins = instrument_after(t, m.end())
            if ins == 'none' and org19 and re.match(r'(?i)article\s+19\b', m.group(0)):
                continue  # the organisation ARTICLE 19 is a party here: only count Article 19 when the Charter is named
            if ins == 'none':
                # bare "Article 56": Charter only if the paragraph names the Charter and no other treaty
                ins = 'charter' if (mentions_charter and not mentions_other) else None
            if ins in (None, 'other', 'rules-of-procedure'):
                continue
            for a, sp, sl in parse_articles(m.group(2)):
                key = (ins, a, sp, sl)
                if key in seen:
                    continue
                seen.add(key)
                refs.append({'ins': ins, 'art': a, 'sub': sp + sl, 'para': p['id'], 'q': sentence_at(t, m.start())})
        for m in RULE_LIST.finditer(t):
            tail = t[m.end():m.end() + 120]
            if not re.match(r"\s*(?:of|under)\s+(?:the\s+|its\s+)?(?:\w+\s+){0,3}Rules\s+of\s+Procedure", tail, re.I) and not re.search(r"Rules\s+of\s+Procedure", t[max(0, m.start() - 80):m.start()], re.I):
                continue
            for a, sp, sl in parse_articles(m.group(1)):
                key = ('rules-of-procedure', a, sp, sl)
                if key in seen:
                    continue
                seen.add(key)
                refs.append({'ins': 'rules-of-procedure', 'art': a, 'sub': re.sub(r'\s', '', sp + sl), 'para': p['id'], 'q': sentence_at(t, m.start())})
        # instruments named without an article
        for k, _, _, _, _ in INSTR:
            if k in ('charter',):
                continue
            if INSTR_RX[k].search(t) and not any(x['ins'] == k and x['para'] == p['id'] for x in refs):
                mm = INSTR_RX[k].search(t)
                refs.append({'ins': k, 'art': None, 'sub': '', 'para': p['id'], 'q': sentence_at(t, mm.start())})
    d['refs'] = refs

# ---------- findings of violation (operative part) ----------
# Taken only from the last paragraphs, after "For these reasons" / "Holding" / "Decision",
# and only from sentences that say violation / violated. The sentence is kept as evidence.
OPER = re.compile(r"pour\s+ces\s+motifs|d[ée]cision\s+de\s+la\s+commission|for\s+(?:the\s+)?(?:above|these|those|foregoing)\s+reasons|holding|decision\s+of\s+the\s+(?:african\s+)?commission|decision\s+on\s+the\s+merits|the\s+(?:african\s+)?commission\s*,?\s*(?:hereby\s+)?(?:finds|holds|declares|decides)", re.I)
VIOL = re.compile(r"violat|viol[ée]|breach|contraven", re.I)
FINDS = re.compile(r"(?:finds?|found|holds?|declares?|concludes?|decides?|rules?|dit|constate|d[ée]clare|conclut|d[ée]cide)\b[^.;]{0,260}?(?:viol|breach|contraven)|Holds?\s+(?:a|that)\b", re.I)
SKIP_OUTCOME = {'Ruled inadmissible', 'Strike out', 'Withdrawn', 'Lack of diligent prosecution'}
NOVIOL = re.compile(r"\bpas\s+viol|\baucune\s+violation|\bno\s+violations?|not\s+(?:been\s+|in\s+)?violat|did\s+not\s+violate|has\s+not\s+violated|have\s+not\s+been\s+violated|not\s+in\s+violation|without\s+merit", re.I)
for d in decisions:
    ps = d['paras']
    start = None
    if SKIP_OUTCOME & set(d['outcome']):
        d['violations'] = []
        continue
    for j in range(len(ps) - 1, max(-1, len(ps) - 6), -1):
        if OPER.search(ps[j]['t']):
            start = j
            break
    found = []
    scope = ps[start:] if start is not None else []
    # the web page body often puts the holding before paragraph 1
    blocks = [('pre', d['pre'])] if d['pre'] and OPER.search(d['pre']) else []
    blocks += [(p['id'], p['t']) for p in scope]
    for pid, t in blocks:
        for sent in re.split(r'(?<=[.;])\s+', t):
            if VIOL.search(sent) and not NOVIOL.search(sent) and re.search(r"Charter|Charte", sent) and FINDS.search(sent) and not OTHER_TREATY.search(sent):
                for m in ART_LIST.finditer(sent):
                    if is_org_article19(sent, m):
                        continue
                    if instrument_after(sent, m.end()) in ('charter', 'none'):
                        for a, sp, sl in parse_articles(m.group(2)):
                            if not 1 <= a <= 26:  # only the rights and obligations of Part I, Chapters I-II
                                continue
                            found.append({'art': a, 'sub': sp + sl, 'para': pid, 'q': sent.strip()[:600]})
    uniq = {}
    for f in found:
        uniq.setdefault((f['art'], f['sub']), f)
    d['violations'] = list(uniq.values())

# ---------- instrument texts ----------
def parse_instrument(path):
    _, body = read_body(path)
    marks = [(int(m.group(1)), m.start(), m.end()) for m in re.finditer(r'\bArticle\s+(\d{1,2})\b\s*', body)]
    # keep the run 1..N in order (skip cross-references inside articles)
    run, want = [], 1
    for n, s, e in marks:
        if n == want:
            run.append((n, s, e)); want += 1
    arts = {}
    for i, (n, s, e) in enumerate(run):
        end = run[i + 1][1] if i + 1 < len(run) else len(body)
        t = re.sub(r"\s*AFRICAN \(BANJUL\) CHARTER ON HUMAN AND PEOPLES.? RIGHTS ACHPR\s*\S?\s*\d{1,2}\s*", ' ', body[e:end])  # running page header
        arts[n] = re.sub(r'\s+', ' ', t).strip()
    return arts


instruments = []
for k, name, short, rx, path in INSTR:
    arts = parse_instrument('texts/' + path) if path else {}
    src = None
    if path:
        r = next((x for x in csv.DictReader(open(os.path.join(SRC, 'index.csv'))) if x['file'] == 'texts/' + path), None)
        src = r and (r['page_url'] or r['pdf_read'])
    instruments.append({'key': k, 'name': name, 'short': short, 'articles': {str(a): t for a, t in arts.items()}, 'source': src})

json.dump({'decisions': decisions, 'instruments': instruments}, open(os.path.join(OUT, 'caselaw_data.json'), 'w'), ensure_ascii=False)

# ---------- report ----------
nc = sum(len(d['cites']) for d in decisions)
citing = sum(1 for d in decisions if d['cites'])
print('decisions', len(decisions), 'with numbers', sum(1 for d in decisions if d['nums']))
print('numbered paragraphs', sum(1 for d in decisions if d['paras'] and d['paras'][0]['n']), 'unnumbered', sum(1 for d in decisions if d['paras'] and not d['paras'][0]['n']))
print('communication citations', nc, 'in', citing, 'decisions; with pinpoint', sum(1 for d in decisions for c in d['cites'] if c['pin']))
cb = collections.Counter(c['to'] for d in decisions for c in {(c['to']): c for c in d['cites']}.values())
for i, n in cb.most_common(12):
    print(f'  {n:4} {decisions[i]["title"][:80]}')
ic = collections.Counter(r['ins'] for d in decisions for r in d['refs'])
print('instrument refs', ic)
ac = collections.Counter(r['art'] for d in decisions for r in {(r['art']): r for r in d['refs'] if r['ins'] == 'charter'}.values())
print('charter articles by decisions', ac.most_common(15))
print('decisions with violations found', sum(1 for d in decisions if d['violations']))
print('charter articles parsed', len(instruments[0]['articles']))
