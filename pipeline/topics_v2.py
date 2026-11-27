"""Unified topic list: the Commission's useful official tags plus topics found in the full text."""
import json, re, collections
from tagger import norm, themes_for, THEMES

L = json.load(open('site/library.json')); T = [t['n'] for t in L['types']]
F = json.load(open('text/full.json'))

DROP = {'Charter', 'Right', 'Announcements', 'Sessions', 'Violations', 'Monitoring', 'Punishment', 'NGOs', 'Final Communiqué', 'Promotion Mission',
        'Court', 'Convention', 'Call for Contributions', 'Call for input', 'Call for Nominations', 'Call for Papers', 'Call for Expressions of interest',
        'Movement', 'Residence', 'Ordinary', 'Observations', 'Sensitization', 'Inter-Session Activity Report', 'Procurement', 'Pre-Session Forum of States Parties',
        'Special Mechanisms', 'Implementation of Recommendations', 'Inter-Mechanism Dialogue', 'Instruments of ratification', 'Celebration of the Anniversary of Independence',
        'Anniversary of the Organization of African Unity', 'African Union Day', 'Africa Day', 'International Human Rights Day', 'Joint Forum of the Special Mechanisms',
        'Equality', 'Displaced', 'Asylum', 'Migration', 'Gender', 'Electoral', 'Minorities', 'conflicts', 'Policing', 'Prisons', 'Detention', 'Extra-Judicial'}
# official tags folded into a clearer name
RENAME = {'Indigenous Populations/Communities and Minorities in Africa': 'Indigenous peoples and minorities', 'People Living with HIV': 'HIV and AIDS',
          'Human Rights situation': 'Country situations', 'Freedom of Association and Assembly in Africa': 'Freedom of association and assembly',
          'Extractive Industries, Environment and Human Rights': 'Extractive industries', 'artificial intelligence (AI)': 'Artificial intelligence',
          'Human and Peoples’ Rights and Emerging Technologies': 'Artificial intelligence', 'Climate change': 'Climate change', 'Death Penalty': 'Death penalty',
          'Enforced Disappearances': 'Enforced disappearances', 'Freedom of Expression': 'Freedom of expression', 'Human Rights Defenders': 'Human rights defenders',
          'Older Persons': 'Older persons', 'Disabilities': 'Persons with disabilities', 'Sexual Violence': 'Sexual violence', 'Statelessness': 'Statelessness and nationality',
          'Trafficking': 'Trafficking in persons', 'Transitional Justice': 'Transitional justice', 'Access to Information': 'Access to information', 'Elections': 'Elections',
          'Torture': 'Torture', 'Refugees': 'Refugees', 'Migrants': 'Migrants', 'Reprisals': 'Reprisals', 'Agenda 2063': 'Agenda 2063',
          "International Women's Day": "Women's rights days", 'International Migrants Day': 'Migrants', 'Kampala Convention': 'Internally displaced persons',
          'Economic, Social and Cultural Rights': 'Economic, social and cultural rights'}
# topics found in the full text: name -> pattern
NEW = {
 'Climate change': r'climate change|global warming',
 'COVID-19': r'covid|coronavirus|sars-cov',
 'Female genital mutilation': r'genital mutilation|\bfgm\b|excision',
 'Child marriage': r'child marriage|early marriage|forced marriage|mariage (?:precoce|force)',
 'Sexual orientation and gender identity': r'sexual orientation|gender identity|\blgbt|same-sex|homosexual|intersex',
 'Artificial intelligence': r'artificial intelligence|\bAI\b(?= (?:systems|technolog|tools|governance))|algorithm',
 'Boko Haram and the Lake Chad region': r'boko haram|lake chad basin',
 'Tigray conflict': r'tigray',
 'Darfur': r'darfur',
 'Anglophone crisis in Cameroon': r'anglophone|north-west and south-west regions|northwest and southwest regions',
 'Cabo Delgado': r'cabo delgado',
 'The Sahel': r'\bsahel',
 'Western Sahara': r'western sahara|sahrawi',
 'Statelessness and nationality': r'stateless|right to (?:a )?nationality',
 'Internet shutdowns': r'internet shut ?downs?|shutdown of the internet|network disruption',
 'Online and digital rights': r'digital rights|online expression|data protection|privacy online|digital technologies|cyber',
 'Xenophobia': r'xenophob',
 'Forced evictions': r'forced evictions?|demolitions? of homes',
 'Abortion and reproductive health': r'safe abortion|abortion|reproductive health|reproductive rights|contracepti',
 'Death row': r'death row|death sentences?|executions? carried out',
 'Petty offences and vagrancy laws': r'petty offences|vagrancy|loitering',
 'Prison overcrowding': r'overcrowd',
 'Police use of force': r'use of force|police brutality|excessive force|firearms',
 'Digital violence against women': r'digital violence|online violence against women|cyber ?violence',
 'Coups and unconstitutional changes of government': r"coups? d.?etat|military coup|unconstitutional changes? of government",
 'Water and sanitation': r'right to water|drinking water|water and sanitation|access to (?:clean |safe )?water',
 'Right to food': r'right to food|food security|food insecurity|hunger|famine',
 'Transitional justice': r'transitional justice|truth (?:and reconciliation )?commission|reparations? for victims',
 'Trade in torture tools': r'tools of torture|torture (?:tools|equipment)|trade in (?:goods|tools)',
 'Slavery': r'slavery|slave trade',
 'Trafficking in persons': r'trafficking in persons|human trafficking|trafficked',
 'Safety of journalists': r'safety of journalists|journalists? (?:killed|arrested|detained|attacked)|attacks on journalists',
 'Criminal defamation': r'criminal defamation|insult laws|sedition',
 'Informal economy workers': r'informal (?:economy|sector)',
 'Albinism': r'albinism',
 'Witchcraft and ritual attacks': r'witchcraft|ritual (?:killings?|attacks?)|accusations of witchcraft',
 'Land rights and land grabbing': r'land grab|land rights|ancestral land|land tenure|access to land',
 'Ogiek': r'ogiek',
 'Endorois': r'endorois',
 'Batwa': r'batwa|\btwa\b',
 'Mining and oil': r'\bmining\b|oil (?:spill|exploration|extraction|companies)|petroleum',
 'Business and human rights': r'business and human rights|corporate|multinational',
 'Corruption': r'corruption|illicit financial flows',
 'Birth registration': r'birth registration',
 'Child soldiers': r'child soldiers?|children associated with armed',
 'Sexual violence in conflict': r'sexual violence (?:in|during) (?:armed )?conflict|conflict-related sexual violence|rape as a weapon',
 'Freedom of religion': r'freedom of (?:religion|conscience|belief)|religious (?:minorities|freedom)',
 'Right to education': r'right to education|access to education|school(?:s)? (?:attacks|closures)',
 'Right to health': r'right to health|access to health',
 'Internally displaced persons': r'internally displaced|kampala convention',
 'Older persons': r'older persons|elderly',
 'Persons with disabilities': r'persons with disabilities|disabilit',
 'Refugees': r'refugees?\b',
 'Migrants': r'\bmigrants?\b',
 'Torture': r'tortur',
 'Enforced disappearances': r'enforced disappearance|disappeared persons',
 'Death penalty': r'death penalty|capital punishment|peine de mort',
 'Freedom of expression': r'freedom of expression|liberte d.expression',
 'Access to information': r'access to information',
 'Human rights defenders': r'human rights defenders?|defenseurs? des droits',
 'Reprisals': r'reprisal',
 'Freedom of association and assembly': r'freedom of (?:association|assembly)|peaceful assembly',
 'Elections': r'\belections?\b|electoral',  # body needs 2x
 'Sexual violence': r'sexual violence|\brape\b',
 'HIV and AIDS': r'\bhiv\b|\baids\b',
 'Indigenous peoples and minorities': r'indigenous|autochtone',
 'Extractive industries': r'extractive',
 'Economic, social and cultural rights': r'economic, social and cultural',
 'Country situations': r'human rights situation in|situation of human rights in',
}
# a document gets a found topic if the title matches, or the body matches often enough for its length
RX = {n: re.compile(p, re.I) for n, p in NEW.items()}
names = sorted(set(NEW) | {RENAME.get(t['n'], t['n']) for t in L['topics'] if t['n'] not in DROP})
idx = {n: i for i, n in enumerate(names)}
off_count = collections.Counter(); new_count = collections.Counter()
for k, d in enumerate(L['docs']):
    off = set()
    for i in d.get('tp', []):
        n = L['topics'][i]['n']
        if n in DROP: continue
        off.add(idx[RENAME.get(n, n)])
    title = norm(d['t']); body = norm(F[str(k)]['b'] + ' ' + F[str(k)]['p'])
    need = max(2, min(8, len(body) // 8000))
    if T[d['ty']] in ('Activity Reports', 'Agenda', 'List of Participants'): need = max(need, 10)
    found = set()
    for n, rx in RX.items():
        n_need = need * (2 if n in ('Elections', 'Refugees', 'Migrants', 'Torture', 'Human rights defenders', 'Freedom of expression', 'HIV and AIDS', 'Persons with disabilities', 'Access to information', 'Older persons') else 1)
        if n == 'Country situations': n_need = 10**9
        if rx.search(title) or len(rx.findall(body)) >= n_need:
            found.add(idx[n])
    d['tp'] = sorted(off)
    nn = sorted(found - off)
    if nn: d['tn'] = nn
    else: d.pop('tn', None)
    off_count.update(off); new_count.update(found - off)
L['topics'] = [{'n': n, 'o': off_count.get(i, 0), 'f': new_count.get(i, 0), 'cnt': off_count.get(i, 0) + new_count.get(i, 0)} for i, n in enumerate(names)]

# themes from full text (top layer)
TN = [n for n, _ in THEMES]
mname = {m['n']: i for i, m in enumerate(L['mechs'])}
MECH_THEME = {"Special Rapporteur on the Rights of Women in Africa": "Women's rights", "Committee for the Prevention of Torture in Africa": "Torture and ill-treatment",
              "Special Rapporteur on Prisons, Conditions of Detention and Policing in Africa": "Prisons, detention and policing",
              "Working Group on Death Penalty, Extra-Judicial, Summary or Arbitrary Killings and Enforced Disappearances in Africa": "Death penalty",
              "Special Rapporteur on Freedom of Expression and Access to Information": "Freedom of expression and access to information",
              "Special Rapporteur on Human Rights Defenders and Focal Point on Reprisals in Africa": "Human rights defenders and civic space",
              "Special Rapporteur on Refugees, Asylum Seekers, Internally Displaced Persons and Migrant in Africa": "Refugees, displacement and migration",
              "Working Group on Indigenous Populations/Communities and Minorities in Africa": "Indigenous peoples and minorities",
              "Working Group on the Rights of Older Persons and People with Disabilities in Africa": "Older persons, disability and albinism",
              "Committee on the Protection of the Rights of People Living With HIV (PLHIV) and Those at Risk, Vulnerable to and Affected by HIV": "Health, HIV and pandemics",
              "Working Group on Economic, Social and Cultural Rights": "Economic, social and cultural rights",
              "Working Group on Extractive Industries, Environment and Human Rights Violations": "Land, environment, climate and extractives"}
thc = collections.Counter()
for k, d in enumerate(L['docs']):
    typ = T[d['ty']]
    body = F[str(k)]['b'] + ' ' + F[str(k)]['p']
    th = themes_for(d, body)
    keep = [i for i, t, b in sorted(th, key=lambda x: -(x[2] + 10 * x[1]))]
    if typ == 'Decisions on Communications': keep = [i for i in keep if TN[i] != "The Commission's own work"]
    if typ in ('Activity Reports', 'Intersession Activity Reports', 'Final Communiqués', 'Agenda', 'Media Advisories', 'List of Participants'): keep = keep[:3]
    else: keep = keep[:5]
    if typ == 'Media Advisories': keep = [i for i in keep if not TN[i].startswith('Freedom of expression')]
    for mi in d.get('m', []):
        n = MECH_THEME.get(L['mechs'][mi]['n'])
        if n and TN.index(n) not in keep: keep.append(TN.index(n))
    if keep: d['th'] = sorted(set(keep))
    else: d.pop('th', None)
    thc.update(d.get('th', []))
L['themes'] = [{'n': n, 'cnt': thc.get(i, 0)} for i, n in enumerate(TN)]
json.dump(L, open('site/library.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('topics', len(names), 'docs with any topic', sum(1 for d in L['docs'] if d.get('tp') or d.get('tn')), 'docs with a theme', sum(1 for d in L['docs'] if d.get('th')))
for t in sorted(L['topics'], key=lambda t: -t['cnt']): print(f"{t['cnt']:5} official {t['o']:4} found {t['f']:4}  {t['n']}")
