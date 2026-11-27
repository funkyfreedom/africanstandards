import json, re, collections
from tagger import norm, count_countries, INSTRUMENTS
L = json.load(open('site/library.json')); F = json.load(open('text/full.json')); T = [t['n'] for t in L['types']]
CITY = {'dakar': 'SN', 'saly': 'SN', 'banjul': 'GM', 'addis ababa': 'ET', 'niamey': 'NE', 'nairobi': 'KE', 'mombasa': 'KE', 'arusha': 'TZ', 'dar es salaam': 'TZ', 'zanzibar': 'TZ',
 'kigali': 'RW', 'tunis': 'TN', 'cairo': 'EG', 'sharm el sheikh': 'EG', 'yamoussoukro': 'CI', 'abidjan': 'CI', 'lusaka': 'ZM', 'livingstone': 'ZM', 'accra': 'GH', 'ouagadougou': 'BF',
 'kampala': 'UG', 'entebbe': 'UG', 'maseru': 'LS', 'algiers': 'DZ', 'alger': 'DZ', 'luanda': 'AO', 'tripoli': 'LY', 'sirte': 'LY', 'ezulwini': 'SZ', 'mbabane': 'SZ', 'pretoria': 'ZA', 'johannesburg': 'ZA',
 'cape town': 'ZA', 'durban': 'ZA', 'abuja': 'NG', 'lagos': 'NG', 'kinshasa': 'CD', 'brazzaville': 'CG', 'bujumbura': 'BI', 'yaounde': 'CM', 'douala': 'CM', 'libreville': 'GA', 'cotonou': 'BJ',
 'lome': 'TG', 'bamako': 'ML', 'nouakchott': 'MR', 'praia': 'CV', 'windhoek': 'NA', 'swakopmund': 'NA', 'gaborone': 'BW', 'harare': 'ZW', 'victoria falls': 'ZW', 'lilongwe': 'MW', 'maputo': 'MZ',
 'antananarivo': 'MG', 'port louis': 'MU', 'grand baie': 'MU', 'moroni': 'KM', 'asmara': 'ER', 'khartoum': 'SD', 'juba': 'SS', 'mogadishu': 'SO', 'freetown': 'SL', 'monrovia': 'LR', 'conakry': 'GN',
 'bissau': 'GW', 'malabo': 'GQ', "n'djamena": 'TD', 'ndjamena': 'TD', 'bangui': 'CF', 'sao tome': 'ST', 'rabat': 'MA', 'djibouti city': 'DJ', 'mahe': 'SC'}
CRX = re.compile(r'\b(' + '|'.join(re.escape(c) for c in sorted(CITY, key=len, reverse=True)) + r')\b', re.I)
HELD = re.compile(r"\b(?:held|hold|holding|convened|organi[sz]ed|took place|taking place|will take place|to take place|hosted|tenue?s?|organisee?s?|se tiendra|meeting|met|session|workshop|seminar|forum|conference|consultation|launch(?:ed)?|validation)\b[^.;\n]{0,90}?\b(?:in|at|a|à|en)\s+([^.;\n()]{2,70})", re.I)
DATELINE = re.compile(r'^\W*(?:\d{1,2}(?:st|nd|rd|th)?\s+\w+\s*,?\s*\d{4}|\w+\s+\d{1,2},?\s+\d{4})\s*[,.-]?\s*(?:banjul|addis ababa|dakar)[^-–]{0,60}[-–]', re.I)
EVENT = re.compile(r'workshop|seminar|meeting|forum|consultation|validation|conference|training|launch|opening|closing|speech|ceremony|agenda|session|colloquium|retreat|panel|commemoration|celebration|dialogue|exchange|sensiti[sz]ation|inception|roundtable|summit|visit of|briefing', re.I)
ISSUE = re.compile(r'inquiry|visit|tigray|situation|arrest|detention|execution|death|killing|violence|attack|repeal|law\b|bill\b|migrants|refugees|protest|coup|election|crisis|conflict|abduct|disappear|torture|ban\b|shutdown|case\b|decision|judg|court|mission to|promotion mission|fact.finding|visit to|report of|periodic report|concluding', re.I)
def places(text, first=False):
    out = set()
    for m in HELD.finditer(text):
        if first and out: break
        seg = m.group(1)
        out |= set(count_countries(seg))
        out |= {CITY[c.lower()] for c in CRX.findall(seg)}
    return out
moved = []; vc = collections.Counter()
for k, d in enumerate(L['docs']):
    t = norm(d['t']); body = norm(F[str(k)]['b'] + ' ' + F[str(k)]['p'])[:2500]
    body = DATELINE.sub(' ', body)
    v = places(t) | places(body[:900], first=True)
    for m in re.finditer(r'[,–-]\s*([A-Z][\w\s\'’-]{2,40})(?:,\s*([A-Z][\w\s\'’-]{2,40}))?\s*$', t):
        seg = ' '.join(x for x in m.groups() if x); v |= set(count_countries(seg)) | {CITY[c.lower()] for c in CRX.findall(seg)}
    for i in d.get('s', []):
        p = L['sessions'][i].get('place')
        if p and T[d['ty']] in ('Speeches', 'Opening Ceremonies', 'Agenda', 'Final Communiqués', 'List of Participants', 'Information', 'Meetings'): v.add(p)
    if EVENT.search(t) and not ISSUE.search(t) and T[d['ty']] not in INSTRUMENTS and T[d['ty']] not in ('Decisions on Communications', 'Adopted Resolutions', 'Mission Reports', 'State Reports', 'Concluding Observations', 'Special Mechanisms Reports', 'Soft Law', 'Study', 'Publications'):
        for c in list(d['c']):
            if c in v:
                tn = count_countries(re.sub(HELD, ' ', t))
                name_left = c in tn and not re.search(r'(?:in|at|a|à)\s+[^.]{0,30}$', t)
                if not name_left:
                    d['c'].remove(c); moved.append((c, d['t'][:90]))
    v -= set(d['c']) | set(d.get('ca', []))
    if v: d['v'] = sorted(v); vc.update(v)
    else: d.pop('v', None)
print('moved to venue', len(moved))
for m in moved[:60]: print('  ', m)
print('docs with venue', sum(1 for d in L['docs'] if d.get('v'))); print(vc.most_common(20))
json.dump(L, open('site/library.json', 'w'), ensure_ascii=False, separators=(',', ':'))
