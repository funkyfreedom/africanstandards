import json, re, unicodedata, collections
def norm(s): return unicodedata.normalize('NFD', s or '').encode('ascii','ignore').decode().lower()
# name, keyword stems (EN + FR + PT), mechanisms that imply the theme
THEMES = [
 ("Women's rights", r"wom[ae]n|gender|maputo protocol|\bgirls?\b|femmes?\b|fgm|genital mutilation|maternal|feminic|sexual (and gender|violence)|violence against women|mulher", ["Special Rapporteur on the Rights of Women in Africa"]),
 ("Children", r"\bchild|enfant|\bminors?\b|juvenile|crianca", []),
 ("Death penalty", r"death penalty|peine de mort|capital punishment|moratorium|abolition|pena de morte", []),
 ("Torture and ill-treatment", r"tortur|robben island|cruel, inhuman|ill[- ]treatment|cpta", ["Committee for the Prevention of Torture in Africa"]),
 ("Prisons, detention and policing", r"prison|detention|detenu|detained|custody|police|policing|pre-?trial|incarcerat", ["Special Rapporteur on Prisons, Conditions of Detention and Policing in Africa"]),
 ("Killings and enforced disappearances", r"extra-?judicial|summary (or arbitrary )?execution|arbitrary killing|disappear|killings?\b|massacre", ["Working Group on Death Penalty, Extra-Judicial, Summary or Arbitrary Killings and Enforced Disappearances in Africa"]),
 ("Freedom of expression and access to information", r"expression|journalist|media|press freedom|access to information|internet|digital|online|shutdown|libert[ey] de la presse|liberte d.expression", ["Special Rapporteur on Freedom of Expression and Access to Information"]),
 ("Human rights defenders and civic space", r"defenders?\b|defenseur|civic space|civil society|reprisal|freedom of (association|assembly)|peaceful assembly|protest|activist", ["Special Rapporteur on Human Rights Defenders and Focal Point on Reprisals in Africa"]),
 ("Elections, democracy and governance", r"election|electoral|democra|unconstitutional change|coup d|constitutional|governance|political transition", []),
 ("Conflict and crisis situations", r"conflict|armed|\bwar\b|humanitarian|crisis|hostilit|ceasefire|guerre|insecurity|attacks? on civilians", []),
 ("Refugees, displacement and migration", r"refugee|asylum|displaced|\bidps?\b|migra|stateless|nationality|refugie|deplace", ["Special Rapporteur on Refugees, Asylum Seekers, Internally Displaced Persons and Migrant in Africa"]),
 ("Indigenous peoples and minorities", r"indigenous|autochtone|ogiek|endorois|batwa|\btwa\b|san people|minorit|pastoralist|hunter-gatherer", ["Working Group on Indigenous Populations/Communities and Minorities in Africa"]),
 ("Older persons, disability and albinism", r"older persons|elderly|ageing|aging|disabilit|handicap|albinism", ["Working Group on the Rights of Older Persons and People with Disabilities in Africa"]),
 ("Health, HIV and pandemics", r"\bhealth|\bhiv\b|aids\b|covid|pandemic|ebola|sante|tuberculosis|malaria", ["Committee on the Protection of the Rights of People Living With HIV (PLHIV) and Those at Risk, Vulnerable to and Affected by HIV"]),
 ("Economic, social and cultural rights", r"economic, social|social and cultural|right to (food|water|education|housing|work)|poverty|housing|education|food security|forced evictions?|sanitation|social protection", ["Working Group on Economic, Social and Cultural Rights"]),
 ("Land, environment, climate and extractives", r"extractive|mining|environment|climate|natural resources|\bland\b|business and human rights|\boil\b|deforest|dam\b|pollution", ["Working Group on Extractive Industries, Environment and Human Rights Violations"]),
 ("Justice, fair trial and accountability", r"fair trial|judicia|judge|impunity|accountab|transitional justice|justice|court|tribunal|amnesty law|rule of law", []),
 ("Terrorism and security", r"terror|counter-terror|security forces|extremis|state of emergency", []),
 ("Sexual orientation and gender identity", r"sexual orientation|gender identity|lgbt|intersex|homosexual", []),
 ("Slavery and trafficking", r"slavery|trafficking|forced labou?r|esclavage", []),
 ("The Commission's own work", r"rules of procedure|budget|secretariat|bureau of the commission|strategic plan|activity report|staff matters|election of (the )?(chair|vice)", ["Advisory Committee on Budgetary and Staff Matters","Working Group on Specific Issues Related to the work of the African Commission","Working Group on Communications","Committee on Resolutions"]),
]
L = json.load(open('site/library.json'))
mname = [m['n'] for m in L['mechs']]
rx = [re.compile(r, re.I) for _, r, _ in THEMES]
cnt = collections.Counter(); none = 0
for d in L['docs']:
    text = norm(d['t'] + ' ' + d.get('ex', ''))
    ms = {mname[i] for i in d.get('m', [])}
    th = [i for i, (n, _, mm) in enumerate(THEMES) if rx[i].search(text) or ms & set(mm)]
    if th: d['th'] = th; cnt.update(th)
    else: d.pop('th', None); none += 1
L['themes'] = [{'n': n, 'cnt': cnt[i]} for i, (n, _, _) in enumerate(THEMES)]
json.dump(L, open('site/library.json', 'w'), ensure_ascii=False, separators=(',', ':'))
open('site/library.js', 'w').write('window.LIB=' + open('site/library.json').read() + ';')
T = [t['n'] for t in L['types']]
print('docs with a theme', len(L['docs']) - none, 'of', len(L['docs']))
for i, (n, _, _) in enumerate(THEMES): print(f'{cnt[i]:5}  {n}')
by = collections.Counter(T[d['ty']] for d in L['docs'] if not d.get('th'))
print('untagged by type', by.most_common(8))
