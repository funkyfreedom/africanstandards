"""Repair words split where a PDF dropped the 'ti', 'tt', 'ft', 'fi', 'ffi', 'fl' ligature glyphs,
e.g. 'Na onal cons tu ons' -> 'National constitutions'. A join is made only when the joined
word occurs at least 5 times elsewhere in the corpus and the pieces are not words themselves."""
import json, re, os
V = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audit/vocab.json')))
LIG = ['ti', 'tt', 'ft', 'fi', 'ffi', 'fl', 'ff', 'tf']
def fix(t):
    toks = re.split(r'(\s+)', t)
    words = toks[0::2]; seps = toks[1::2]
    out = []; i = 0
    while i < len(words):
        w = words[i]; done = False
        for span in (3, 2):
            if i + span - 1 < len(words):
                parts = words[i:i + span]
                core = [re.sub(r'[^\w]', '', p) for p in parts]
                if not all(core) or any(len(p) > 0 and p.lower() in V and len(p) > 3 for p in core[1:-1]): continue
                if span == 3 and core[1].lower() in LIG:
                    cand = core[0] + core[1] + core[2]
                    if cand.lower() in V and V[cand.lower()] >= 5:
                        lead = re.match(r'^[^\w]*', parts[0]).group(0); trail = re.search(r'[^\w]*$', parts[-1]).group(0)
                        out.append(lead + cand + trail); i += span; done = True; break
                for lig in LIG:
                    for lig2 in (LIG if span == 3 else ['']):
                        cand = core[0] + lig + core[1] + (lig2 + core[2] if span == 3 else '')
                        if cand.lower() in V and V[cand.lower()] >= 5 and not (core[0].lower() in V and core[-1].lower() in V and len(core[0]) > 3 and len(core[-1]) > 3):
                            lead = re.match(r'^[^\w]*', parts[0]).group(0); trail = re.search(r'[^\w]*$', parts[-1]).group(0)
                            out.append(lead + cand + trail); i += span; done = True; break
                    if done: break
            if done: break
        if not done: out.append(w); i += 1
    return ' '.join(out)
if __name__ == '__main__':
    for s in ["Na onal cons tu ons should codify the right to freedom of informa on, and domes c legal regimes should establish an independent, e ffi cient, and non-", "The state should not s pulate by law the existence of par cular or exclusive regional or na onal federa ons of associa ons", "Calls on States Parties to protect the right to life and the national constitution"]:
        print(fix(s))
