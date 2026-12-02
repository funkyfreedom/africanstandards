"""Grade the text quality of every document read from a PDF, to decide which get a 'View online' page.
Writes pipeline/docs_quality.json: one entry per record with the metrics and a pass/fail verdict."""
import csv, re, json, os, collections, unicodedata
SRC = os.environ.get('ACHPR_SOURCES', '/home/claude/achpr-sources')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = list(csv.DictReader(open(f'{SRC}/index.csv')))
def body(path):
    t = open(f'{SRC}/{path}', errors='ignore').read()
    return t.split('-' * 72 + '\n', 1)[1] if '-' * 72 + '\n' in t else t
WORD = re.compile(r"[A-Za-zÀ-ÿ]{2,}")
texts = {r['record']: body(r['file']) for r in R if r['text_status'] in ('full', 'partial')}
df = collections.Counter()
for t in texts.values(): df.update(set(w.lower() for w in WORD.findall(t)))
VOC = {w for w, n in df.items() if n >= 3}
out = {}
for r in R:
    t = texts.get(r['record'])
    if t is None: continue
    toks = re.findall(r'\S+', t)
    words = [w.lower() for w in WORD.findall(t)]
    real = sum(1 for w in words if w in VOC) / max(1, len(words))
    lines = [l for l in t.split('\n') if l.strip()]
    NUMLINE = re.compile(r'^\s*(\(?[0-9ivxlcIVXLC]{1,6}[.)]?|[a-zA-Z][.)]|Article\s+\d+|ARTICLE\s+\d+|Page\s+\d+|\d+\s*/\s*\d+)\s*$')
    long_lines = [l for l in lines if len(l.strip()) >= 8 and not NUMLINE.match(l)]
    junk = sum(1 for l in long_lines if sum(c.isalpha() for c in l) / max(1, len(l.strip())) < 0.4) / max(1, len(long_lines))
    pages = int(r['pdf_pages'] or 0)
    cpp = len(t) / pages if pages else len(t)
    odd = sum(1 for c in t if c == '\ufffd' or unicodedata.category(c) in ('Co', 'Cn', 'Cs', 'So') and c not in '©®™°•') / max(1, len(t))
    garb = sum(1 for w in toks if len(w) >= 3 and re.search(r'[A-Za-z]', w) and re.search(r'[~|{}\\^]|[a-z][0-9][a-z]|[a-z][;:,][a-z]{2}', w)) / max(1, len(toks))
    ok = len(words) >= 150 and real >= 0.92 and junk <= 0.20 and cpp >= 400 and odd <= 0.005 and garb <= 0.006
    out[r['record']] = dict(words=len(words), real=round(real, 3), junk=round(junk, 3), cpp=int(cpp), odd=round(odd, 4), garb=round(garb, 4), pages=pages,
                            ocr=r['ocr'] == 'yes', status=r['text_status'], type=r['type'], ok=ok)
json.dump(out, open(os.path.join(ROOT, 'pipeline', 'docs_quality.json'), 'w'), indent=0)
c = collections.Counter((v['status'], v['ok']) for v in out.values()); print(c)
print('by type (pass/total):')
bt = collections.defaultdict(lambda: [0, 0])
for v in out.values(): bt[v['type']][1] += 1; bt[v['type']][0] += v['ok']
for k, (a, b) in sorted(bt.items(), key=lambda x: -x[1][1]): print(f'  {k:32s} {a}/{b}')
fails = [(k, v) for k, v in out.items() if not v['ok']]
reasons = collections.Counter()
for k, v in fails:
    if v['words'] < 150: reasons['short'] += 1
    if v['real'] < .9: reasons['unreal words'] += 1
    if v['junk'] > .2: reasons['junk lines'] += 1
    if v['cpp'] < 400: reasons['little text per page'] += 1
    if v['odd'] > .005: reasons['odd chars'] += 1
    if v['garb'] > .006: reasons['garbled words'] += 1
    if v['real'] < .92: reasons['unreal words'] += 1
print(reasons)
