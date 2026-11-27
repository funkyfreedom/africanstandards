"""Full-text tagger: countries by role (subject / also concerns / venue only) and themes, with evidence."""
import json, re, unicodedata, collections, glob, os

def norm(s):
    s = (s or '').replace('\u2019', "'").replace('\u2018', "'").replace('\u02bc', "'").replace('\u00b4', "'")
    return unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode()

AF = {
 'DZ': ('Algeria', ['Algeria', 'Algerian', 'Algerie']), 'AO': ('Angola', ['Angola', 'Angolan']), 'BJ': ('Benin', ['Benin', 'Beninese']),
 'BW': ('Botswana', ['Botswana', 'Batswana']), 'BF': ('Burkina Faso', ['Burkina Faso', 'Burkinabe']), 'BI': ('Burundi', ['Burundi', 'Burundian']),
 'CV': ('Cabo Verde', ['Cabo Verde', 'Cape Verde', 'Cap-Vert', 'Cape Verdean']), 'CM': ('Cameroon', ['Cameroon', 'Cameroun', 'Cameroonian']),
 'CF': ('Central African Republic', ['Central African Republic', 'Central Africa Republic', 'Republique centrafricaine', 'Centrafrique', 'CAR']),
 'TD': ('Chad', ['Chad', 'Tchad', 'Chadian']), 'KM': ('Comoros', ['Comoros', 'Comores', 'Comorian']),
 'CG': ('Republic of the Congo', ['Republic of Congo', 'Republic of the Congo', 'Congo-Brazzaville', 'Republique du Congo', 'Congo Brazzaville']),
 'CD': ('Democratic Republic of the Congo', ['Democratic Republic of Congo', 'Democratic Republic of the Congo', 'DRC', 'DR Congo', 'Republique democratique du Congo', 'RDC', 'Zaire']),
 'CI': ("Côte d'Ivoire", ["Cote d'Ivoire", 'Cote d Ivoire', 'Ivory Coast', 'Ivorian', 'Ivoirien']), 'DJ': ('Djibouti', ['Djibouti', 'Djiboutian']),
 'EG': ('Egypt', ['Egypt', 'Egyptian', 'Egypte']), 'GQ': ('Equatorial Guinea', ['Equatorial Guinea', 'Guinee equatoriale']),
 'ER': ('Eritrea', ['Eritrea', 'Eritrean']), 'SZ': ('Eswatini', ['Eswatini', 'Swaziland', 'Swazi']), 'ET': ('Ethiopia', ['Ethiopia', 'Ethiopian', 'Ethiopie']),
 'GA': ('Gabon', ['Gabon', 'Gabonese']), 'GM': ('The Gambia', ['Gambia', 'Gambian', 'Gambie']), 'GH': ('Ghana', ['Ghana', 'Ghanaian']),
 'GN': ('Guinea', ['Guinea', 'Guinee', 'Guinean', 'Guinea Conakry']), 'GW': ('Guinea-Bissau', ['Guinea-Bissau', 'Guinea Bissau', 'Guinee-Bissau']),
 'KE': ('Kenya', ['Kenya', 'Kenyan']), 'LS': ('Lesotho', ['Lesotho', 'Basotho']), 'LR': ('Liberia', ['Liberia', 'Liberian']),
 'LY': ('Libya', ['Libya', 'Libyan', 'Libye']), 'MG': ('Madagascar', ['Madagascar', 'Malagasy']), 'MW': ('Malawi', ['Malawi', 'Malawian']),
 'ML': ('Mali', ['Mali', 'Malian']), 'MR': ('Mauritania', ['Mauritania', 'Mauritanian', 'Mauritanie']), 'MU': ('Mauritius', ['Mauritius', 'Mauritian', 'Maurice']),
 'MA': ('Morocco', ['Morocco', 'Moroccan', 'Maroc']), 'MZ': ('Mozambique', ['Mozambique', 'Mozambican']), 'NA': ('Namibia', ['Namibia', 'Namibian']),
 'NE': ('Niger', ['Niger', 'Nigerien']), 'NG': ('Nigeria', ['Nigeria', 'Nigerian']), 'RW': ('Rwanda', ['Rwanda', 'Rwandan', 'Rwandese']),
 'EH': ('Sahrawi Arab Democratic Republic', ['Sahrawi', 'Saharawi', 'SADR', 'Western Sahara']), 'ST': ('São Tomé and Príncipe', ['Sao Tome', 'Sao Tome and Principe']),
 'SN': ('Senegal', ['Senegal', 'Senegalese', 'Senegalais']), 'SC': ('Seychelles', ['Seychelles', 'Seychellois']), 'SL': ('Sierra Leone', ['Sierra Leone', 'Sierra Leonean']),
 'SO': ('Somalia', ['Somalia', 'Somali', 'Somalie']), 'ZA': ('South Africa', ['South Africa', 'South African', 'Afrique du Sud']),
 'SS': ('South Sudan', ['South Sudan', 'South Sudanese', 'Soudan du Sud']), 'SD': ('Sudan', ['Sudan', 'Sudanese', 'Soudan']),
 'TZ': ('Tanzania', ['Tanzania', 'Tanzanian', 'Zanzibar']), 'TG': ('Togo', ['Togo', 'Togolese']), 'TN': ('Tunisia', ['Tunisia', 'Tunisian', 'Tunisie']),
 'UG': ('Uganda', ['Uganda', 'Ugandan']), 'ZM': ('Zambia', ['Zambia', 'Zambian', 'Zambie']), 'ZW': ('Zimbabwe', ['Zimbabwe', 'Zimbabwean'])}
CAPITALS = {'GM': 'Banjul', 'NE': 'Niamey', 'ET': 'Addis Ababa', 'SN': 'Dakar', 'CI': 'Abidjan|Yamoussoukro', 'BF': 'Ouagadougou', 'TZ': 'Arusha|Dar es Salaam',
            'MR': 'Nouakchott', 'AO': 'Luanda', 'RW': 'Kigali', 'EG': 'Sharm el-Sheikh|Cairo', 'ZA': 'Pretoria|Cape Town|Johannesburg', 'NG': 'Abuja',
            'CM': 'Yaounde', 'BJ': 'Cotonou', 'TG': 'Lome', 'KE': 'Nairobi', 'UG': 'Kampala', 'ZW': 'Harare', 'TN': 'Tunis', 'DZ': 'Algiers',
            'LY': 'Tripoli', 'ML': 'Bamako', 'BI': 'Bujumbura', 'CG': 'Brazzaville', 'CD': 'Kinshasa', 'MZ': 'Maputo', 'GA': 'Libreville', 'EH': 'Tindouf'}

def pat(words):
    ws = sorted({norm(w) for w in words}, key=len, reverse=True)
    acr = [w for w in ws if w.isupper()]; rest = [w for w in ws if not w.isupper()]
    p = r'(?<![A-Za-z])(?:(?i:' + '|'.join(re.escape(w) for w in rest) + r')' + (('|' + '|'.join(re.escape(w) for w in acr)) if acr else '') + r')(?![A-Za-z])'
    return re.compile(p)
CPAT = {k: pat(v[1]) for k, v in AF.items()}
# 'Niger' must not match 'Nigeria'; 'Sudan' must not match inside 'South Sudan'; 'Guinea' not inside 'Equatorial Guinea'/'Guinea-Bissau'/'Papua'
EXCL = {'NE': re.compile(r'Niger(?:ia|ian)|River Niger|Niger Delta', re.I), 'SD': re.compile(r'South Sudan', re.I), 'GN': re.compile(r'Equatorial Guinea|Guinea[- ]Bissau|Papua New Guinea|Guinee equatoriale|Guinee-Bissau', re.I),
        'CG': re.compile(r'Democratic Republic of (?:the )?Congo|Republique democratique du Congo', re.I), 'CF': re.compile(r'\bCAR\b(?= ?[a-z])')}

# venue and boilerplate segments: where the Commission met or sits, document headers, signatures
VENUE = re.compile(r'(?:(?:held|meeting|met|convened|took place|holding|organi[sz]ed|hosted|done|adopted|session)[^.;\n]{0,90}?\b(?:in|at)\s+(?:the\s+)?(?:city of\s+)?[A-Z][\w\' -]{2,40}(?:,\s*(?:the\s+)?(?:Republic of\s+)?[A-Z][\w\' -]{2,30})?)'
                   r'|(?:Kairaba Avenue|P\.?\s?O\.?\s?Box|Tel[:.]|Fax[:.]|E-?mail[:.]|www\.|achpr\.org|au-banjul)[^\n]{0,120}'
                   r'|Banjul,?\s*(?:The\s+)?Gambia|Banjul\b|virtual(?:ly)?', re.I)

def clean_venue(text):
    venues = collections.Counter()
    def rep(m):
        seg = m.group(0)
        for k, p in CPAT.items():
            if p.search(seg): venues[k] += 1
        for k, c in CAPITALS.items():
            if re.search(c, seg): venues[k] += 1
        return ' '
    return VENUE.sub(rep, text), venues

def count_countries(text):
    c = {}
    for k, p in CPAT.items():
        t = EXCL[k].sub(' ', text) if k in EXCL else text
        n = len(p.findall(t))
        if n: c[k] = n
    return c

RESP = re.compile(r'(?:\bv\.?|\bvs\.?|\bc\.|\bcontre|\bagainst)\s+(?:the\s+|la\s+|le\s+|l\')?(?:(?:Federal|United|Islamic|Democratic|People\'s|Arab)\s+)*(?:Republic|Republique|Kingdom|Royaume|State|Union|Etat)?\s*(?:of|du|de la|de|des)?\s*(?:the\s+)?([A-Z][\w\' -]{2,40})', re.I)

CITE = re.compile(r'(?:Communications?|Comm\.)\s*(?:No\.?\s*)?\d{1,3}\s*/\s*\d{2,4}[^.;\n]{0,180}|\b\d{1,3}\s*/\s*\d{2,4}\s*[-–:]\s*[^.;\n]{0,150}?\bv\.?\s[^.;\n]{0,60}', re.I)
INSTRUMENTS = {'Charter', 'Protocol', 'Treaty', 'Convention', 'Soft Law', 'Policies', 'Legal Instruments'}
ALSO_TYPES = {'Decisions on Communications', 'Adopted Resolutions', 'Press Releases', 'Statements', 'Mission Reports', 'Special Mechanisms Reports', 'Communiqués', 'Updates', 'Concluding Observations', 'State Reports'}
def countries_for(doc, typ, text):
    title = norm(doc['t'])
    body, venues = clean_venue(norm(text))
    own = set(re.findall(r'\d{1,3}\s*/\s*\d{2,4}', title))
    body = CITE.sub(lambda m: m.group(0) if any(o in m.group(0) for o in own) else ' ', body)
    cnt = count_countries(body)
    tcnt = count_countries(title)
    resp = set()
    for m in RESP.finditer(title):
        resp |= set(count_countries(m.group(1)))
    total = sum(cnt.values()) or 1
    top = max(cnt.values()) if cnt else 0
    multi = len([k for k, v in cnt.items() if v >= 2]) >= 8  # compilations, communiqués, agendas
    subject, also = set(), set()
    for k, v in cnt.items():
        if k in resp or k in tcnt:
            subject.add(k)
        elif typ == 'Decisions on Communications' and (resp or tcnt):
            if v >= 3: also.add(k)
        elif not multi and v >= 3 and v >= 0.4 * top and typ not in ('Final Communiqués', 'Agenda', 'Activity Reports', 'Intersession Activity Reports', 'List of Participants'):
            subject.add(k)
        elif v >= 2:
            also.add(k)
    for k in tcnt: subject.add(k)
    if typ in INSTRUMENTS and not tcnt: subject, also = set(), set()
    sub_top = max([cnt.get(k, 0) for k in subject] or [0])
    if typ not in ALSO_TYPES or multi: also = set()
    else: also = {k for k in also if cnt[k] >= (6 if k in ('GM', 'ET') else 3) and (typ == 'Decisions on Communications' or cnt[k] >= 0.25 * max(sub_top, 1))}
    if typ in ('Information', 'Meetings', 'Agenda', 'List of Participants', 'Opening Ceremonies') and not re.search(r'situation|mission|report of|state report', title, re.I):
        venues.update({k: 1 for k in subject - set(tcnt)}); subject &= set(tcnt)
    venue_only = {k for k in venues if k not in cnt and k not in tcnt}
    return {'subject': sorted(subject), 'also': sorted(also - subject), 'venue': sorted(venue_only), 'counts': cnt, 'multi': multi}

THEMES = [
 ("Women's rights", r"wom[ae]n|gender|maputo protocol|\bgirls?\b|femmes?\b|genital mutilation|\bfgm\b|maternal|widow|child marriage|early marriage|violence against women|sexual and gender"),
 ("Children", r"\bchildren\b|\bchild\b|enfants?\b|juvenile|\bminors\b|child soldier|birth registration"),
 ("Death penalty", r"death penalty|peine de mort|capital punishment|death row|death sentence|moratorium on (?:the )?(?:use of the )?death|abolition of the death"),
 ("Torture and ill-treatment", r"tortur|robben island guidelines|cruel,? inhuman|ill-treatment|degrading treatment|\bcpta\b"),
 ("Prisons, detention and policing", r"\bprisons?\b|detention|detainee|custody|\bpolice\b|policing|pre-?trial|incommunicado|arbitrar(?:y|ily) (?:arrest|detain)"),
 ("Killings and enforced disappearances", r"extra-?judicial|summary (?:or arbitrary )?execution|arbitrary killing|enforced disappearance|disappeared|massacre|unlawful killing"),
 ("Freedom of expression and access to information", r"freedom of expression|journalist|\bmedia\b|press freedom|access to information|internet shutdown|\binternet\b|online|digital rights|censorship|defamation"),
 ("Human rights defenders and civic space", r"human rights defenders?|defenseurs? des droits|civic space|civil society organi|reprisal|freedom of association|freedom of (?:peaceful )?assembly|peaceful protest|protesters?|activists?"),
 ("Elections, democracy and governance", r"elections?\b|electoral|democra(?!tic republic)|unconstitutional change|coup d|constitutional amendment|term limit|good governance|political transition"),
 ("Conflict and crisis situations", r"armed conflict|armed groups?|\bconflict\b|civil war|humanitarian (?:situation|crisis|law)|hostilities|ceasefire|insecurity|attacks on civilians|militia"),
 ("Refugees, displacement and migration", r"refugees?\b|asylum|internally displaced|\bidps?\b|migrants?\b|migration|stateless|right to (?:a )?nationality|deportation|mass expulsion"),
 ("Indigenous peoples and minorities", r"indigenous|autochtones?|ogiek|endorois|batwa|\btwa\b|\bsan\b|minorit|pastoralist|hunter-gatherer|ancestral land"),
 ("Older persons, disability and albinism", r"older persons|elderly|ageing|persons with disabilit|disabilities|handicap|albinism"),
 ("Health, HIV and pandemics", r"right to health|\bhealth\b|\bhiv\b|\baids\b|covid|pandemic|ebola|tuberculosis|malaria|sexual and reproductive"),
 ("Economic, social and cultural rights", r"economic, social and cultural|right to (?:food|water|education|housing|work)|poverty|forced evictions?|social security|labour rights|right to education"),
 ("Land, environment, climate and extractives", r"extractive|mining|environment|climate change|natural resources|\bland\b|business and human rights|\boil\b|pollution|deforestation"),
 ("Justice, fair trial and accountability", r"fair trial|judicia|judges?\b|impunity|accountability|transitional justice|military court|independence of the judiciary|rule of law|access to justice"),
 ("Terrorism and security", r"terroris|counter-terror|state of emergency|security forces|violent extremism"),
 ("Sexual orientation and gender identity", r"sexual orientation|gender identity|\blgbt|intersex|same-sex|homosexual"),
 ("Slavery and trafficking", r"slavery|trafficking|forced labou?r|esclavage|servitude"),
 ("Corruption", r"corruption|illicit financial flows|embezzlement"),
 ("Peoples' rights to self-determination and development", r"self-determination|right to development|occupied territor|decoloni"),
 ("The Commission's own work", r"rules of procedure|\bbudget(?:ary)?\b|strategic plan|staff matters|recruitment|procurement|terms of reference|request for (?:proposals|quotations)|vacanc"),
]
TRX = [(n, re.compile(r, re.I)) for n, r in THEMES]

def themes_for(doc, text, mechs=()):
    t = norm(doc['t']); b = norm(text)
    L = max(len(b), 1)
    out = []
    for i, (n, rx) in enumerate(TRX):
        th = len(rx.findall(t)); bh = len(rx.findall(b))
        need = max(3, min(12, L // 6000))
        if th or bh >= need:
            out.append((i, th, bh))
    if out:
        top = max(bh + 10 * th for _, th, bh in out)
        out = [x for x in out if x[1] or (x[2] + 10 * x[1]) >= 0.3 * top]
    return out
