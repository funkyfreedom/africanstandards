import json, collections, re
from tagger import *
L = json.load(open('site/library.json')); T = [t['n'] for t in L['types']]
F = json.load(open('text/full.json'))
stats = collections.Counter(); res = {}
for k, d in enumerate(L['docs']):
    typ = T[d['ty']]
    tx = F[str(k)]['b'] + ' \n ' + F[str(k)]['p']
    c = countries_for(d, typ, tx)
    off = set(d.get('c', []))
    if len(tx) >= 300:
        subj = set(c['subject'])
        stats['dropped official'] += len(off - subj - set(c['also'])); stats['moved to also'] += len(off & set(c['also']) - subj)
        stats['added'] += len(subj - off); stats['kept'] += len(off & subj)
    else:
        subj = set() if typ in INSTRUMENTS else off
        stats['no text, kept official'] += len(subj)
    d['c'] = sorted(subj)
    also = sorted(set(c['also']) - subj)
    if also: d['ca'] = also
    else: d.pop('ca', None)
    d['_len'] = len(tx)
    res[k] = c
json.dump(L, open('site/library.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(res, open('tag_all.json', 'w'))
print(stats, 'docs with a country', sum(1 for d in L['docs'] if d['c']), 'with also', sum(1 for d in L['docs'] if d.get('ca')))
