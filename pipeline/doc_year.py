"""Best-evidence year for each document. The dates on achpr.au.int are sometimes upload
dates or plainly wrong (a 2018 concluding observation dated 1998). Rules, in order:
1. A resolution whose title carries its number, e.g. ACHPR/Res.433(LXV)2019, takes that year.
2. Mission reports take the year in their title (the year of the mission).
3. Otherwise the date on achpr.au.int, unless it is 3+ years after the linked session
   (an upload date), in which case the session year.
4. Whatever is chosen may not be earlier than the year the title implies: the last year of
   the reporting period for state reports and concluding observations, or the year in the
   communication number (e.g. 260/2002). If it is, the linked session or the session named
   in the text is used when it is late enough; if neither is, the year is left blank."""
import json, re, os
L = json.load(open(os.path.join(os.path.dirname(__file__) or '.', 'site/library.json')))
T = [t['n'] for t in L['types']]
def _sy(d): return sorted({int(x) for i in (d.get('s') or []) for x in re.findall(r'(?:19|20)\d\d', str(L['sessions'][i].get('date', '')))})
SESSY = {}
for s in L['sessions']:
    ys = re.findall(r'(?:19|20)\d\d', str(s.get('date', '')))
    if s.get('num') and ys and s.get('kind') in ('Ordinary', 'Extraordinary'): SESSY[(s['kind'], s['num'])] = int(ys[0])
SRX = re.compile(r'(\d{1,2})\s*(?:st|nd|rd|th)?\s+(ordinary|extra[\s-]?ordinary)\s+session', re.I)
def _text_sessions(k):
    p = f'text/ft/{k}.txt'
    if not os.path.exists(p): return []
    t = open(p).read(); seg = t[:4000] + t[-5000:]
    return sorted({SESSY[(('Extraordinary' if 'extra' in m.group(2).lower() else 'Ordinary'), int(m.group(1)))] for m in SRX.finditer(seg) if (('Extraordinary' if 'extra' in m.group(2).lower() else 'Ordinary'), int(m.group(1))) in SESSY})
def roman(r):
    v = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}; n = 0
    for a, b in zip(r, r[1:] + ' '): n += -v[a] if b != ' ' and v.get(b, 0) > v[a] else v[a]
    return n
def lower_bound(d):
    t = d['t']; ty = T[d['ty']]
    if re.search(r'concluding observ|periodic report|initial report|state report', t, re.I) or ty in ('Concluding Observations', 'State Reports'):
        ys = [int(y) for y in re.findall(r'\b((?:19|20)\d\d)\b', t)]
        return max(ys) if ys else None
    m = re.search(r'\b\d{1,3}\s*/\s*(\d{2,4})\b', t)
    if ty == 'Decisions on Communications' and m:
        y = int(m.group(1)); y = y if y > 1900 else (1900 + y if y >= 87 else 2000 + y)
        return y if 1987 <= y <= 2026 else None
    return None
def doc_year(k):
    d = L['docs'][k]; t = d['t']; ty = T[d['ty']]
    D = int(d['d'][:4]) if d.get('d') else None
    m = re.search(r'(?:ACHPR|CADHP)\s*/\s*Res\.?\s*\d+\s*\(([^)]*)\)\s*(\d{0,4})', t)
    if m:
        yr = m.group(2); ysuf = ynum = None
        if len(yr) == 4 and yr[:2] in ('19', '20'): ysuf = int(yr)
        elif len(yr) == 2 and not (yr in ('19', '20') and t.rstrip().endswith(yr)): yy = int(yr); ysuf = 1900 + yy if yy >= 87 else 2000 + yy
        rm = re.search(r'(EXT[\s.]*(?:OS)?\s*/?\s*)?([IVXLC]+)\s*\d?\s*$', m.group(1).strip(), re.I)
        if rm:
            key = ('Extraordinary' if rm.group(1) else 'Ordinary', roman(rm.group(2).upper()))
            ynum = SESSY.get(key)
        if ysuf and ynum and ysuf != ynum and D == ynum: return D, 'resolution session numeral (title year disagrees)'
        if ysuf: return ysuf, 'resolution number'
        if ynum: return ynum, 'resolution session numeral'
    if ty == 'Mission Reports':
        ys = re.findall(r'\b((?:19|20)\d\d)\b', t)
        if ys: return int(ys[-1]), 'mission year in title'
    S = _sy(d); y, why = D, 'achpr.au.int date'
    if S and D and D - S[0] >= 3 and ty not in ('Adopted Resolutions', 'Activity Reports'): y, why = S[0], 'session year (site date looks like an upload date)'
    lb = lower_bound(d)
    if lb and (y is None or y < lb):
        cands = [s for s in S if s >= lb] + [s for s in _text_sessions(k) if s >= lb]
        if D and D >= lb: cands.append(D)
        if cands: return min(cands), 'corrected: site date earlier than the report or communication'
        return None, 'unknown: site date earlier than the report or communication'
    return y, why
if __name__ == '__main__':
    import collections
    c = collections.Counter(); ch = []
    for k, d in enumerate(L['docs']):
        y, why = doc_year(k); c[why] += 1
        D = int(d['d'][:4]) if d.get('d') else None
        if y != D: ch.append((D, y, why[:40], T[d['ty']][:16], d['t'][:70]))
    print(c); print(len(ch), 'changed')
    for x in [x for x in ch if 'corrected' in x[2] or 'unknown' in x[2]][:30]: print(' ', x)
