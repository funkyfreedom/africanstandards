import json, re, glob, collections
L = json.load(open('site/library.json'))
txt = ' '.join(open(f).read() for f in glob.glob('text/ft/*.txt'))
def suff(n): return {1:'st',2:'nd',3:'rd'}.get(n % 10 if n % 100 not in (11,12,13) else 0, 'th')
out = []
for s in L['sessions']:
    if not s.get('num') or s.get('kind') not in ('Ordinary', 'Extraordinary'): continue
    n = s['num']; kw = 'Ordinary' if s['kind'] == 'Ordinary' else r'Extra[\s-]?[Oo]rdinary'
    rx = re.compile(rf'\b{n}\s*{suff(n)}\s+{kw}\s+Session[^.;]{{0,110}}?\b((?:19|20)\d\d)\b')
    ys = collections.Counter(int(m.group(1)) for m in rx.finditer(txt))
    ty = int(re.findall(r'(?:19|20)\d\d', s.get('date', '0000'))[0]) if re.findall(r'(?:19|20)\d\d', s.get('date', '')) else None
    if ys:
        top, cnt = ys.most_common(1)[0]; tot = sum(ys.values())
        if top != ty and cnt >= 3 and cnt / tot >= 0.5: out.append((s['n'], s.get('date'), 'texts say', top, f'{cnt}/{tot}', ys.most_common(3)))
for o in out: print(o)
print(len(out), 'sessions where the texts disagree with the session date')
