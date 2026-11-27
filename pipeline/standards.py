"""Extract the Commission's recommendations (who is asked to do what, citing which standards) from full texts."""
import re, json, collections
from tagger import norm as _n, count_countries

def clean(s):
    s = _n(s or '')
    s = re.sub(r'\s*\d+\s*\|\s*P\s*a\s*g\s*e\s*', ' ', s)      # page footers
    s = re.sub(r'[ \t ]+', ' ', s)
    return s

# ---------------- standards ----------------
STD = [
 ('African Charter on Human and Peoples\' Rights', r"african charter(?! on (?:the rights and welfare|democracy))|banjul charter|charte africaine des droits de l.homme"),
 ('Maputo Protocol (rights of women)', r"maputo protocol|protocol to the african charter on human and peoples.? rights on the rights of women|protocole de maputo"),
 ('African Children\'s Charter', r"african charter on the rights and welfare of the child|acrwc"),
 ('Kampala Convention (IDPs)', r"kampala convention|convention for the protection and assistance of internally displaced"),
 ('OAU Refugee Convention 1969', r"oau convention governing the specific aspects of refugee|1969 oau convention|oau refugee convention"),
 ('African Charter on Democracy, Elections and Governance', r"african charter on democracy, elections and governance|acdeg"),
 ('AU Convention on Corruption', r"african union convention on preventing and combating corruption"),
 ('Protocol on the Rights of Older Persons', r"protocol to the african charter on human and peoples.? rights on the rights of older persons|older persons protocol"),
 ('Protocol on the Rights of Persons with Disabilities', r"protocol to the african charter on human and peoples.? rights on the rights of persons with disabilities|disability protocol"),
 ('Protocol establishing the African Court', r"protocol (?:to the african charter on human and peoples.? rights )?on the establishment of an african court|article 34\s*\(6\)"),
 ('AU Convention on Ending Violence against Women and Girls', r"convention on ending violence against women and girls"),
 ('Malabo Convention (cyber security)', r"convention on cyber security and personal data|malabo convention"),
 ('Robben Island Guidelines (torture)', r"robben island guidelines"),
 ('Luanda Guidelines (arrest and detention)', r"luanda guidelines|guidelines on the conditions of arrest, police custody and pre-?trial detention"),
 ('Declaration of Principles on Freedom of Expression and Access to Information', r"declaration of principles on freedom of expression"),
 ('Model Law on Access to Information', r"model law on access to information"),
 ('Guidelines on Freedom of Association and Assembly', r"guidelines on freedom of association and assembly"),
 ('Guidelines for the Policing of Assemblies', r"guidelines (?:for|on) the policing of assemblies"),
 ('Principles on the Decriminalisation of Petty Offences', r"decriminali[sz]ation of petty offences"),
 ('Principles and Guidelines on a Fair Trial and Legal Assistance', r"principles and guidelines on the right to a fair trial"),
 ('Principles and Guidelines on ESC Rights (Nairobi)', r"principles and guidelines on the implementation of economic, social and cultural rights|nairobi principles"),
 ('Pretoria Declaration on ESC Rights', r"pretoria declaration"),
 ('Principles and Guidelines on Human Rights while Countering Terrorism', r"principles and guidelines on human and peoples.? rights while countering terrorism"),
 ('Abidjan Principles (right to education)', r"abidjan principles"),
 ('Guidelines on Combating Sexual Violence', r"guidelines on combating sexual violence"),
 ('Guidelines on the Right to Water', r"guidelines on the right to water"),
 ('Guidelines on Access to Information and Elections', r"guidelines on access to information and elections"),
 ('Guiding Principles on the Right to Life (General Comment 3)', r"general comment no\.? ?3\b|general comment on the right to life"),
 ('General Comment 4 (redress for torture)', r"general comment no\.? ?4\b"),
 ('General Comment 5 (freedom of movement)', r"general comment no\.? ?5\b"),
 ('General Comment 1 and 2 (Maputo Protocol, HIV and reproductive health)', r"general comments? (?:no\.? ?)?(?:1|2)\b(?! ?\d)"),
 ('General Comment 6 and 7 (Maputo Protocol property rights, state obligations on private provision)', r"general comments? no\.? ?(?:6|7)\b"),
 ('Kigali Declaration on human rights defenders', r"kigali declaration"),
 ('Grand Bay (Mauritius) Declaration', r"grand bay"),
 ('Ouagadougou Declaration (prisons)', r"ouagadougou declaration"),
 ('Kampala Declaration on Prison Conditions', r"kampala declaration on prison"),
 ('Universal Declaration of Human Rights', r"universal declaration of human rights"),
 ('ICCPR', r"international covenant on civil and political rights|iccpr"),
 ('ICESCR', r"international covenant on economic, social and cultural rights|icescr"),
 ('UN Convention against Torture / OPCAT', r"convention against torture|\bopcat\b|optional protocol to the convention against torture"),
 ('CEDAW', r"\bcedaw\b|convention on the elimination of all forms of discrimination against women"),
 ('Convention on the Rights of the Child', r"convention on the rights of the child(?! ?\))|\buncrc\b"),
 ('Convention on the Rights of Persons with Disabilities', r"convention on the rights of persons with disabilities|\bcrpd\b"),
 ('1951 Refugee Convention', r"1951 (?:un )?(?:refugee )?convention|convention relating to the status of refugees"),
 ('Convention on Enforced Disappearance', r"convention for the protection of all persons from enforced disappearance"),
 ('UN Declaration on the Rights of Indigenous Peoples', r"\bundrip\b|declaration on the rights of indigenous peoples"),
 ('UN Declaration on Human Rights Defenders', r"declaration on (?:the right and responsibility of individuals|human rights defenders)"),
 ('Nelson Mandela Rules / Bangkok Rules', r"mandela rules|standard minimum rules for the treatment of prisoners|bangkok rules"),
 ('UN Basic Principles on the Use of Force and Firearms', r"basic principles on the use of force and firearms"),
 ('UN Guiding Principles on Business and Human Rights', r"guiding principles on business and human rights"),
 ('Rome Statute (ICC)', r"rome statute"),
 ('Second Optional Protocol to the ICCPR (death penalty)', r"second optional protocol"),
 ('ILO Convention 169', r"ilo convention (?:no\.? ?)?169"),
 ('Sustainable Development Goals / Agenda 2063', r"sustainable development goals|\bsdgs?\b|agenda 2063"),
]
STDRX = [(n, re.compile(p, re.I)) for n, p in STD]
ART = re.compile(r"\barticles?\s+(\d{1,2})(?:\s*\(\d\))?(?:\s*(?:,|and|&)\s*(\d{1,2}))*(?=[^.;]{0,80}(?:african charter|of the charter|charter\b))", re.I)
RESREF = re.compile(r"(?:ACHPR|CADHP)\s*/\s*Res\.?\s*(\d{1,3})", re.I)
def standards(text):
    t = text
    out = [n for n, rx in STDRX if rx.search(t)]
    arts = set()
    for m in ART.finditer(t):
        for g in re.findall(r'\d{1,2}', m.group(0)[:60]):
            if 1 <= int(g) <= 68: arts.add(int(g))
    return out, sorted(arts), sorted({int(x) for x in RESREF.findall(t)})

# ---------------- addressees ----------------
ADDR = [
 ('Respondent State', r"respondent state|l.etat defendeur"),
 ('All States Parties', r"(?:all )?states? part(?:y|ies)\b|member states|african states|all states|etats parties|states which have not|states that have not|governments of african|african governments"),
 ('African Union organs', r"african union|\bau\b|peace and security council|au commission|assembly of heads|executive council|pan.african parliament|regional economic communities|\brecs?\b|ecowas|sadc|igad|eac\b"),
 ('United Nations and international partners', r"united nations|\bun\b|international community|development partners|donors|security council|unhcr|ohchr|human rights council|international partners"),
 ('National human rights institutions', r"national human rights (?:institution|commission)|\bnhris?\b|ombudsman|human rights commission"),
 ('Civil society and NGOs', r"civil society|\bngos?\b|non.governmental|human rights defenders and|community-based"),
 ('Parties to conflict and armed groups', r"parties to the conflict|armed groups|all (?:the )?parties|belligerent|rebel|militia|warring"),
 ('Business and companies', r"companies|corporations|business enterprises|private sector|extractive (?:industry )?companies"),
 ('Media', r"\bmedia\b|journalists and"),
 ('Traditional and religious leaders', r"traditional (?:and religious )?leaders|religious leaders|community leaders"),
 ('Parliament, judiciary and security forces', r"parliament|national assembly|judiciary|courts\b|police|security forces|armed forces|prison authorities|law enforcement"),
]
ADDRX = [(n, re.compile(p, re.I)) for n, p in ADDR]
INTERNAL = re.compile(r"\b(?:secretariat|the commission itself|special rapporteur to|working group to|committee to|chairperson of the commission|commissioners? to)\b", re.I)
GOV = re.compile(r"(?:government|authorities|state|republic|kingdom)\s+of\s+(?:the\s+)?([A-Z][\w'’\- ]{2,40})|(?:the\s+)?(?:governments? of|authorities (?:of|in))\s+([A-Z][\w'’\- ]{2,40})", re.I)
OBJ = re.compile(r"(?:calls? (?:up)?on|calls? for|urges?|requests?|encourages?|recommends?(?: that)?|appeals? to|invites?|demands?|exhorts?|implores?|enjoins?|condemns?|reminds|reiterates its call (?:on|to))\s+(.{0,160}?)(?:\s+to\s+(?!the )|\s+to\s+the\s+(?:extent|end)|\s+that\s|\s+which\s|,|;|:|$)", re.I)
def object_of(s):
    m = OBJ.search(s)
    return m.group(1) if m else s[:120]
def addressees(lead, doc_c, typ):
    a = []
    s = object_of(lead)
    for n, rx in ADDRX:
        if rx.search(s): a.append(n)
    states = set(count_countries(s))
    if re.search(r"\b(?:the )?(?:government|authorities|state|executive|ministry|ministries)\b", s, re.I) and not states and doc_c and 'All States Parties' not in a:
        states = set(doc_c[:1]) if len(doc_c) == 1 else set()
    if 'Respondent State' in a and doc_c:
        states |= set(doc_c[:1])
    return a, sorted(states)

# ---------------- segmentation ----------------
LEAD = re.compile(r"^(?:\W{0,6}|\(?[0-9ivxlc]{1,5}[.)]\s*|\(?[a-z][.)]\s*)?(?:(?:the (?:african )?commission|the commission|commission|the working group|the special rapporteur|the committee|it|and|further|furthermore|also|strongly|again|once again|therefore|hereby|accordingly|finally|lastly|moreover|in addition|additionally)\s+)*(calls? (?:up)?on|calls? for|urges?|requests?|encourages?|recommends?|appeals? to|invites?|demands?|exhorts?|implores?|enjoins?|condemns?|strongly condemns|reiterates its call|reminds|holds|finds|declares)\b", re.I)
VERBS = r"(?:take|ensure|adopt|establish|repeal|amend|guarantee|provide|allocate|strengthen|develop|implement|investigate|release|bring|consider|submit|accelerate|put|facilitate|promote|protect|train|domesticate|expedite|undertake|increase|improve|abolish|withdraw|lift|respect|desist|refrain|allow|grant|conduct|set up|combat|criminali[sz]e|decriminali[sz]e|ratify|accede|enact|review|harmoni[sz]e|pay|compensate|reinstate|restore|return|recognise|recognize|end|stop|cease|prosecute|punish|publish|disseminate|create|raise|sensiti[sz]e|support|cooperate|collaborate|engage|reform|align|incorporate|integrate|address|prevent|eliminate|eradicate|fight|monitor|report|inform|reopen|halt|refrain|deposit|make|issue|invite|extend|accept|continue|redouble|intensify|prioriti[sz]e|enhance|expand|reduce|revise|uphold|observe|apply|enforce|introduce|organi[sz]e|hold|appoint|resource|fund|finance|budget|align|work|seek|explore|study|collect|disaggregate|launch|celebrate|commemorate|involve|include|translate|clarify|define|regulate|license|register|decentrali[sz]e|declare|provide|offer|open|close|relocate|resettle|repatriate|account|apologise|apologize|acknowledge)"
ITEM = re.compile(r"^(?:\W{0,4}|\(?[0-9ivxlc]{1,5}[.)]\s*|\(?[a-z][.)]\s*)" + VERBS + r"\b", re.I)
TOHEAD = re.compile(r"^(?:[\divxIVX]{1,4}[.)]\s*)?(?:recommendations?\s+)?(?:to|addressed to|for|à|aux?|au)\s+(?:the\s+|l[ae]s?\s+)?(government|state|authorities|national human rights|civil society|ngos|non-governmental|parliament|judiciary|police|security|african union|international community|united nations|donors|development partners|media|companies|the commission|traditional|religious|national assembly|ministry|ministries|states parties|member states|all parties|parties|armed groups|national commission|human rights commission|gouvernement|etat|soci[ée]t[ée] civile)\b[^\n]{0,60}:?\s*$", re.I)
RECHEAD = re.compile(r"^(?:[\divxIVX]{1,4}[.)]\s*|[A-H][.)]\s*|chapter \w+\W*|part \w+\W*)?(?:recommendations?|recommandations|recommendations and conclusions|conclusions and recommendations|the african commission recommends)\b", re.I)
def units(text):
    t = clean(text)
    t = re.sub(r";\s*(?=[A-Z(])", ";\n", t)
    t = re.sub(r"(?<=[.;:])\s+(?=(?:\(?[0-9]{1,2}[.)]|\(?[ivx]{1,5}[.)]|\(?[a-h][.)])\s+[A-Z])", "\n", t)
    t = re.sub(r"\s+(?=(?:Calls? (?:up)?on|Urges?|Requests?|Encourages?|Recommends?|Appeals? to|Invites?|Demands?|Condemns?|Strongly condemns|Exhorts?)\b)", "\n", t)
    t = re.sub(r"(?=(?:FINALLY |FURTHER |ALSO |STRONGLY |AGAIN )?(?:CALLS? (?:UP)?ON|URGES|REQUESTS|ENCOURAGES|RECOMMENDS|APPEALS TO|INVITES|DEMANDS|CONDEMNS|EXHORTS|REITERATES)\b)", "\n", t)
    t = re.sub(r"\s*[•▪●◦]\s*", "\n", t)
    for line in t.split('\n'):
        line = line.strip(' ;')
        if len(line) >= 3: yield line

STATE_TYPES = {'State Reports'}
SKIP_TYPES = {'Activity Reports', 'Agenda', 'List of Participants', 'Information', 'Meetings', 'Announcements', 'Media Advisories', 'Updates', 'Opening Ceremonies', 'Final Communiqués', 'Communiqués', 'NGO Statements', 'Speeches', 'Charter', 'Treaty', 'Protocol', 'Convention', 'Policies', 'Messages', 'Colloquium', 'Conferences', 'Other Documents'}

def extract(text, typ, doc_c):
    if typ in STATE_TYPES or typ in SKIP_TYPES: return []
    out = []; lead_ctx = None; head_ctx = None; in_rec = typ in ('Adopted Resolutions', 'Press Releases', 'Statements')
    lines = list(units(text))
    n = len(lines)
    for i, line in enumerate(lines):
        low = line.lower()
        if RECHEAD.match(line) and len(line) < 140:
            in_rec = True; head_ctx = None; lead_ctx = None
            if not re.search(r"recommends?|calls|urges", low): continue
        if TOHEAD.match(line) and len(line) < 160:
            head_ctx = line; lead_ctx = None; in_rec = True; continue
        m = LEAD.match(line)
        if m:
            verb = m.group(1).lower()
            if verb in ('holds', 'finds', 'declares'):
                if typ != 'Decisions on Communications': continue
                lead_ctx = None; continue
            if INTERNAL.search(line[:160]) and not re.search(r"state|government", line[:160], re.I): continue
            if typ in ('Press Releases', 'Statements', 'Intersession Activity Reports') and not re.search(r"calls? (?:up)?on|urges?|appeals? to|requests?|recommends?|encourages?|condemns?|demands?", verb): continue
            if line.rstrip().endswith(':') or len(line) < 70:
                lead_ctx = line;
                if len(line) >= 70: pass
                else: continue
            out.append({'lead': line, 'text': line, 'verb': verb, 'head': head_ctx}); continue
        if in_rec and (lead_ctx or head_ctx) and ITEM.match(line) and len(line) > 25:
            ctx = lead_ctx or head_ctx
            out.append({'lead': ctx, 'text': line, 'verb': 'recommends', 'head': head_ctx}); continue
        if lead_ctx and not ITEM.match(line) and len(line) > 160: lead_ctx = None
    res = []; seen = set()
    for r in out:
        txt = re.sub(r"\s+", " ", r['text']).strip()
        if len(txt) < 30: continue
        key = txt.lower()[:120]
        if key in seen: continue
        seen.add(key)
        src = r['lead'] if r['lead'] != r['text'] else txt
        a, st = addressees(src, doc_c, typ)
        if r['head']:
            a2, st2 = addressees('recommends ' + re.sub(r'^\W*(?:[\divx]+[.)]\s*)?(?:recommendations?\s+)?(?:to|for|addressed to)\s+', '', r['head'], flags=re.I), doc_c, typ)
            a = sorted(set(a) | set(a2)); st = sorted(set(st) | set(st2))
        if typ == 'Decisions on Communications' and not a and doc_c: a, st = ['Respondent State'], doc_c[:1]
        res.append({'t': txt[:600], 'lead': None if r['lead'] == r['text'] else re.sub(r"\s+", " ", r['lead'])[:200], 'v': r['verb'], 'a': a, 's': st})
    return res

# ---------------- section-based extraction (reports, concluding observations, decisions) ----------------
SEC_START = re.compile(r"(?:^|\n|\s)(?:[IVXLC]{1,5}[.)]?|\d{1,2}(?:\.\d)?[.)]?|[A-H][.)]|chapter\s+\w+|part\s+\w+)?\s*(?:recommendations?|recommandations|conclusions? and recommendations?|recommendations? and conclusions?|conclusions et recommandations|decision (?:of the (?:african )?commission )?on the merits|d[ée]cision (?:de la commission )?sur le fond|for these reasons|in view of the above|par ces motifs|operative part)\b\s*[:\-–]?", re.I)
SEC_END = re.compile(r"\n\s*(?:[IVXLC]{1,5}[.)]\s*)?(?:annex(?:es|ure)?|appendix|list of (?:persons|participants|people)|bibliography|references)\b|done (?:in|at) [A-Z]|adopted (?:at|during) (?:the|its) \d|fait [àa] [A-Z]", re.I)
PARA = re.compile(r"(?:(?<=\s)|^)(\d{1,3})\.\s+(?=[A-Z(\"'«])")
SUB = re.compile(r"(?:(?<=[\s:;])|^)\(?((?:x{0,2}(?:ix|iv|v?i{1,3})|[a-z]))[.)]\s+(?=[a-zA-Z])")
MODAL = re.compile(r"\b(should|must|ought to|is (?:urged|requested|encouraged|called upon)|are (?:urged|requested|encouraged|called upon)|recommends?|requests?|urges?|calls? (?:up)?on|encourages?|appeals?|invites?|devrait|devraient|doit|doivent|recommande|demande|exhorte|invite|encourage)\b", re.I)
SUBHEAD = re.compile(r"^([A-Z][A-Za-z,'’&/\- ]{3,70}?)\s+(?=\d{1,3}\.\s)")
WHO_SHOULD = re.compile(r"^\W*(?:\d{1,3}\.\s*)?(?:that\s+)?(?:the\s+)?([A-Z][\w'’\- ]{1,60}?)\s+(?:should|must|devrait|doit|is (?:urged|requested|encouraged)|are (?:urged|requested|encouraged))\b")
def find_section(t, typ):
    hits = [m for m in SEC_START.finditer(t)]
    if not hits: return None
    n = len(t)
    late = [m for m in hits if m.start() > n * (0.5 if typ == 'Decisions on Communications' else 0.25)]
    m = (late[0] if typ != 'Decisions on Communications' else late[-1]) if late else hits[-1]
    if typ not in ('Decisions on Communications',):
        # prefer the occurrence that is followed by numbered paragraphs or 'should'
        for c in (late or hits):
            seg = t[c.end(): c.end() + 1500]
            if MODAL.search(seg) and (PARA.search(seg) or SUB.search(seg)): m = c; break
    start = m.end(); end = n
    e = SEC_END.search(t, start + 200)
    if e: end = e.start()
    return t[start:min(end, start + 120000)]
def section_extract(text, typ, doc_c):
    t = clean(text)
    sec = find_section(t, typ)
    if not sec: return []
    # split into numbered paragraphs (or keep whole if unnumbered)
    idx = [m.start() for m in PARA.finditer(sec)]
    paras = [sec[a:b] for a, b in zip(idx, idx[1:] + [len(sec)])] if len(idx) >= 2 else re.split(r"\n{2,}|(?<=\.)\s{2,}", sec)
    out = []; heading = None
    for p in paras:
        p = re.sub(r"\s+", " ", p).strip()
        if len(p) < 25: 
            if 3 < len(p) < 80: heading = p
            continue
        mh = SUBHEAD.match(p)
        to = re.match(r"^\W*(?:\d{1,3}\.\s*)?(?:to|addressed to|à|au|aux)\s+(?:the\s+|l[ae]s?\s+)?([^:]{3,80}):", p, re.I)
        if to: heading = 'To ' + to.group(1)
        subs = [m for m in SUB.finditer(p)]
        if len(subs) >= 2 and ':' in p[:subs[0].start() + 2]:
            lead = p[:subs[0].start()].strip()
            for a, b in zip(subs, subs[1:] + [None]):
                item = p[a.end(): b.start() if b else len(p)].strip(' ;.')
                if len(item) < 20: continue
                out.append((lead, item, heading))
        elif MODAL.search(p) and len(p) <= 1400:
            out.append((None, p, heading))
    res = []; seen = set()
    for lead, item, head in out:
        if re.search(r"https?://|www\.|available at|^see |^\W*ibid|^\W*\d+\s*$", item, re.I): continue
        txt = (lead + ' … ' + item) if lead else item
        txt = re.sub(r"^[\W\d]{0,6}(?:\d{1,3}\.\s*)?", "", txt).strip()
        txt = txt[0].upper() + txt[1:] if txt else txt
        key = txt.lower()[:140]
        if key in seen: continue
        seen.add(key)
        src = (head or '') + ' ' + (lead or item)
        a, st = addressees('recommends ' + src, doc_c, typ)
        w = WHO_SHOULD.match(lead or item)
        if w:
            a2, st2 = addressees('recommends ' + w.group(1), doc_c, typ); a = sorted(set(a) | set(a2)); st = sorted(set(st) | set(st2))
            if re.search(r"government|state|authorities|executive", w.group(1), re.I) and not st and len(doc_c) == 1: st = list(doc_c)
        m2 = re.search(r"\b(all states(?: parties)?|states parties|member states|african states|states|governments)\s+(?:should|must|shall|are (?:urged|encouraged|called))", (lead or item)[:260], re.I)
        if m2 and not st: a = sorted(set(a) | {'All States Parties'})
        if st and 'All States Parties' in a and not re.search(r"all states|states parties should|member states should", (lead or item)[:200], re.I): a = [x for x in a if x != 'All States Parties']
        if typ in ('Concluding Observations', 'Decisions on Communications') and not a and not st and len(doc_c) == 1:
            st = list(doc_c)
        if typ == 'Decisions on Communications' and not a: a = ['Respondent State']
        res.append({'t': txt[:700], 'lead': None, 'v': 'recommends', 'a': a, 's': st, 'h': (head or '')[:80] or None})
    return res

SECTION_TYPES = {'Concluding Observations', 'Mission Reports', 'Special Mechanisms Reports', 'Study', 'Reports', 'Publications', 'Soft Law', 'Working Documents', 'Intersession Activity Reports', 'Decisions on Communications'}
def extract_all(text, typ, doc_c, title=''):
    if re.search(r'newsletter|torture watch|bulletin|voice of the indigenous', title or '', re.I): return [], typ
    if 'concluding observ' in _n(title).lower() or 'observations finales' in _n(title).lower(): typ = 'Concluding Observations'
    if typ in SECTION_TYPES:
        r = section_extract(text, typ, doc_c)
        r2 = extract(text, typ, doc_c) if typ in ('Decisions on Communications', 'Intersession Activity Reports', 'Soft Law', 'Special Mechanisms Reports') else []
        keys = {x['t'].lower()[:100] for x in r}
        return r + [x for x in r2 if x['t'].lower()[:100] not in keys], typ
    return extract(text, typ, doc_c), typ

# ---------------- quality filter (added after audit) ----------------
NARR = re.compile(r"^\W*(?:the (?:african )?commission (?:agrees|finds|notes|observes|considers|is of the (?:view|opinion)|takes the view|recalls|reiterates that|holds|has|was|is)|commends|congratulates|welcomes|notes|takes note(?! with concern)|from the|under article|should the conference|a member of the commission|in this (?:section|report|chapter)|this (?:study|report|chapter|section) (?:lays|sets|presents|describes|examines)|according to|it (?:is|was) (?:noted|observed|reported)|reportedly)", re.I)
BADTITLE = re.compile(r"^C\d+\b|\bILO\b|international covenant|universal declaration|^UN |united nations convention|compendium|collection of|recueil", re.I)
EN = re.compile(r"\b(?:the|and|of|to|should|in|for|that|with|on)\b", re.I)
NOTEN = re.compile(r"\b(?:de|la|le|les|et|des|du|do|da|dos|das|que|em|para|une?|est|sont|doit|devrait|deverao)\b", re.I)
SIGNAL = re.compile(r"\b(?:should|must|ought|shall|urge[sd]?|calls? (?:up)?on|call(?:ed)? upon|requests?|recommends?|encourages?|appeals?|invites?|demands?|condemns?|exhorts?)\b", re.I)
def good(r, title):
    t = r['t']; lead = r.get('lead') or ''
    whole = (lead + ' ' + t)
    if len(EN.findall(whole)) < 1.3 * len(NOTEN.findall(whole)): return False
    first = t.split(' … ')[0]
    if NARR.match(first) and not re.match(r"^\W*the (?:african )?commission (?:urges|calls|requests|recommends|encourages|appeals|invites)", first, re.I): return False
    if not SIGNAL.search(whole[:400]) and ' … ' not in t: return False
    return True
_extract_all = extract_all
def extract_all(text, typ, doc_c, title=''):
    if BADTITLE.search(title or '') and typ not in ('Adopted Resolutions', 'Concluding Observations', 'Decisions on Communications'): return [], typ
    R, typ = _extract_all(text, typ, doc_c, title)
    return [r for r in R if good(r, title)], typ

# second audit pass
BADTITLE2 = re.compile(r"rules of procedure|r[eè]glement int[eé]rieur|request for proposals?|call for (?:applications|proposals|papers)|vacanc|tender|expression of interest|terms of reference", re.I)
NARR2 = re.compile(r"^\W*(?:(?:the )?(?:african )?commission commends|it (?:was|is) (?:encouraging|important|essential|worth)|these (?:issues|cases|are|were)|this (?:is|was)|there (?:is|are|was|were)|the (?:delegation|mission|rapporteur|special rapporteur|working group) (?:notes|noted|observed|was|met|visited|would like)|during|in (?:the course of|its|his|her)|appeals? to (?:the government|h\.?\s?e)\b.{0,80}\d{4})", re.I)
OPER = re.compile(r"^\W*(?:that\s+)?(?:the (?:african )?commission\s+)?(?:further |also |strongly )?(?:urges?|requests?|calls?|recommends?|invites?|encourages?|orders?|holds?|finds?|declares?|appeals?|demands?|requires?)\b|^\W*(?:the )?(?:respondent )?(?:state|government)\b", re.I)
MANDATE = re.compile(r"to the (?:african )?commission for (?:its )?(?:consideration|adoption)|^\W*(?:request|gather|receive|exchange|undertake studies)\b,", re.I)
_good = good
def good(r, title):
    if not _good(r, title): return False
    t = r['t']; first = t.split(' … ')[0]
    if NARR2.match(first) and not re.search(r"recommend|urge", first[:200], re.I): return False
    if MANDATE.search(t[:200]): return False
    return True
_ea2 = extract_all
def extract_all(text, typ, doc_c, title=''):
    if BADTITLE2.search(title or ''): return [], typ
    R, typ = _ea2(text, typ, doc_c, title)
    if typ == 'Decisions on Communications':
        R = [r for r in R if OPER.match(r['t']) or WHO_SHOULD.match(r['t'])]
    if typ in ('Intersession Activity Reports', 'Working Documents'):
        R = [r for r in R if r['a'] or r['s']]
    return R, typ

# third audit pass
CONCERN = re.compile(r"notes the following|areas? of concern|is concerned|expresses (?:its )?concern|regrets", re.I)
NARR3 = re.compile(r"^\W*(?:discussing|upon request|following (?:the|a|its|this)|article \d+ of the constitution|the [\w\- ]{2,30} case\b|in (?:19|20)\d\d,? the commission (?:already|had)|(?:urgent )?appeals? to\b|joint letter)", re.I)
_good3 = good
def good(r, title):
    if not _good3(r, title): return False
    t = r['t']; first = t.split(' … ')[0]
    if NARR3.match(first): return False
    if ' … ' in t and CONCERN.search(first) and not re.search(r"recommend|urge|should|calls? (?:up)?on", first, re.I): return False
    return True

# fourth audit pass
NARR4 = re.compile(r"^\W*(?:about the|the delegation (?:comprised|was composed|consisted)|members of the delegation|sources of information|the assembly of heads of state and government may|the measures taken by)", re.I)
_good4 = good
def good(r, title):
    if not _good4(r, title): return False
    t = r['t']; first = t.split(' … ')[0]
    if NARR4.match(first) or re.search(r"delegation (?:comprised|was composed|consisted)", first, re.I): return False
    if ' … ' in t:
        item = t.split(' … ', 1)[1]
        if re.match(r"^\W*to the\b", item, re.I) and len(item) < 90: return False
    return True

# court rules reprinted in publications
COURT = re.compile(r"\bregistrar\b|\bthe court shall\b|rules of court|upon the instructions of the court", re.I)
_good5 = good
def good(r, title):
    return _good5(r, title) and not COURT.search(r['t'][:300])

# fifth audit pass: narrative lines that slipped through
NARR5 = re.compile(r"^\W*(?:minister\b|on the [\w\s]{2,30}(?:he|she) said|(?:he|she|they|we|i) (?:said|noted|explained|stated|provided|informed|added|indicated)\b|i provided|it should (?:as well )?be noted|it is our view|the conference recogni[sz]es|the commission considered the|it was (?:agreed|noted|observed)|the (?:minister|chairperson|commissioner|president|delegation|participants?) (?:dilated|said|noted|explained|informed|indicated|stated))", re.I)
UPHEAD = re.compile(r"^\W*(?:[A-Z]{3,}[\s,;:-]+){4,}")
_good6 = good
def good(r, title):
    if not _good6(r, title): return False
    first = r['t'].split(' … ')[0]
    if NARR5.match(first) or UPHEAD.match(r['t']): return False
    if re.search(r"\b(?:he|she) (?:said|noted|explained|informed)\b", first[:160], re.I) and not re.search(r"recommend|urge|should|calls? (?:up)?on", first[:200], re.I): return False
    return True
_good7 = good
def good(r, title):
    return _good7(r, title) and not re.search(r"available at\s*:?|https?://|www\.", r['t'], re.I)
