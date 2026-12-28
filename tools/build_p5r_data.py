"""Turns the extracted P5R tables into atlas/data/p5r.json (facts only: names, levels, arcana, recipes, unlock conditions)."""
import json, os, struct
from where import folder
G = folder('ATLAS_P5R_TABLES')  # the game_data folder
def ftd(name):
    d = open(G+'/english/INIT/unpacked_FCLTABLE/%s.ftd' % name, 'rb').read(); o = struct.unpack_from('>I', d, 16)[0]
    _, sz, n, _ = struct.unpack_from('>4I', d, o); q = d[o+16:o+16+sz]; z = sz//n; return [q[i*z:i*z+z] for i in range(n)]
def names(k):
    b = open(G+'/english/BATTLE/TABLE/NAME.TBL', 'rb').read(); o = 0; S = []
    while o+4 <= len(b): n = struct.unpack_from('>I', b, o)[0]; S.append(b[o+4:o+4+n]); o = (o+4+n+15) & ~15
    a, t = S[2*k], S[2*k+1]; return [t[x:t.find(b'\0', x)].decode('latin1') for x in struct.unpack('>%dH' % (len(a)//2), a)]
ARC, PN = names(0), names(4); FIX = {201: 'Arsène', 366: 'Izanagi-no-Okami Picaro', 194: 'Magatsu-Izanagi Picaro'}
t = open(G+'/base/BATTLE/TABLE/PERSONA.TBL', 'rb').read()[4:]; P = []
o = (4+6496+15) & ~15; grow = open(G+'/base/BATTLE/TABLE/PERSONA.TBL', 'rb').read()[o+4:]
def start(i):  # skills a persona has when it is made (0 levels to wait); kind 1 is a skill, 3 a trait
    return [s for w, k, s in (struct.unpack_from('>BBH', grow, i*70+6+4*j) for j in range(16)) if k == 1 and w == 0][:8]
def rows(i): return [struct.unpack_from('>BBH', grow, i*70+6+4*j) for j in range(16)]
def learns(i): return [[w, s] for w, k, s in rows(i) if k == 1]  # levels after the base level, skill
def trait(i): return next((s for w, k, s in rows(i) if k == 3), 0)
u = open(G+'/base/BATTLE/TABLE/UNIT.TBL', 'rb').read(); o = 0
for _ in range(2): o = (o+4+struct.unpack_from('>I', u, o)[0]+15) & ~15
aff = u[o+4:]
def affinity(i): return [list(aff[i*40+2*k:i*40+2*k+2]) for k in range(20)]  # flags, multiplier in 5 percent steps
sk = open(G+'/base/BATTLE/TABLE/SKILL.TBL', 'rb').read()[4:]; RANK = [sk[i*8+2] for i in range(1056)]
for i in range(464):
    fl, ar, lv = struct.unpack_from('>HBB', t, i*14); n = FIX.get(i, PN[i])
    # 1 evolved, 4, 8 not registerable, 0x10 story, 0x20 party: never owned by Joker as normal personas
    if i and lv and not fl & 0x3d and 'RESERVE' not in n.upper() and 'nused' not in n and n.isprintable() and '?' not in n: P.append(dict(id=i, name=n, arcana=ar, level=lv, flags=fl, stats=list(t[i*14+4:i*14+9]), skills=start(i), inherit=struct.unpack_from('>H', t, i*14+10)[0], learns=learns(i), trait=trait(i), affinity=affinity(i)))
dup = {}
for p in P: dup.setdefault(p['name'], []).append(p)
for n, L in dup.items():
    if len(L) > 1:  # two DLC versions share a name: tell them apart by level
        for p in L: p['name'] = '%s (base level %d)' % (n, p['level'])
SH = {0: 0, 1: 1, 2: 2, 3: -1, 4: -2}; ids = {p['id'] for p in P}
def rec(row): r, has, cond = struct.unpack_from('>HHI', row, 0); return dict(result=r, needs=cond if has else None, ingredients=[x for x in struct.unpack('>16H', row[12:44]) if x])
d = open(G+'/english/INIT/unpacked_CMM/cmmFormat.ctd', 'rb').read(); o = struct.unpack_from('>I', d, 16)[0]+16; CONF = {}
for i in range(1, 38): CONF.setdefault(d[o+i*0xBC+8], []).append(i)  # arcana -> confidants
D = dict(game='Persona 5 Royal', arcana=ARC, skill_rank=RANK, skill_element=[struct.unpack_from('b', sk, i*8)[0] for i in range(1056)], inherit_weight=[list(struct.unpack('>23h', r[:46])) for r in ftd('fclCombineSkillAffinity')], inherit_slots=[[r[0], r[1]] for r in ftd('fclCombineSkillLimit')], confidants={k: v for k, v in CONF.items() if k}, personas=P, grid=[list(r) for r in ftd('fclCombineTable_Normal')],
    treasure=[[SH[c >> 5] for c in r] for r in ftd('fclCombineTable_NormalHouma')],
    special=[rec(r) for f in ('fclCombineTable_NormalSP', 'fclCombineTable_HighSpread') for r in ftd(f)],
    unlocks=[dict(needs=c, persona=p, kind=k) for c, p, k in (struct.unpack('>IHH', r) for r in ftd('fclCombineLift'))])
for s in D['special']: assert s['result'] in ids and set(s['ingredients']) <= ids, s
SK, TR = names(1), names(5); D['skill_names'] = {s: SK[s] for s in range(1, min(1056, len(SK))) if SK[s].strip()}; D['trait_names'] = {p['trait']: TR[p['trait']] for p in P if p['trait']}
# the sisters' requests are only in their dialogue: persona, skill, and the words that must be in the text
ASK = [('Jack Frost', 'Mabufu'), ('Ame-no-Uzume', 'Frei'), ('Flauros', 'Tarukaja'), ('Phoenix', 'Counter'), ('Setanta', 'Rakukaja'), ('Neko Shogun', 'Dekaja'), ('Lachesis', 'Tetraja'), ('Hecatoncheires', 'Masukunda'), ('Bugs', 'Samarecarm'), ('Seth', 'High Counter')]
import re
TX = [open(G+'/text_english/%s.txt' % f, encoding='utf-8', errors='replace').read() for f in ('FIELD_INIT', 'SCRIPT_FIELD')]; byname = {p['name']: p['id'] for p in P}
for k, (a, b) in enumerate(ASK):
    t = ' '.join((TX[0] if k == 0 else ' '.join(re.findall(r'\[MSG_PER_CHK_%02d_[01]\d\d\][^\[]*' % k, TX[1]))).split()); assert a in t and b in t, (k, a, b)
D['requests'] = dict(who='Caroline and Justine', link=12, arcana='Strength', list=[dict(rank=k, persona=byname[a], skill=SK.index(b)) for k, (a, b) in enumerate(ASK)])
json.dump(D, open(os.path.join(os.path.dirname(__file__), '..', 'atlas', 'data', 'p5r.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(P), 'personas', len(D['special']), 'special recipes; needing an unlock:', sum(s['needs'] is not None for s in D['special'])); print([p['name'] for p in P if '(base level' in p['name']], [p['name'] for p in P if not p['name'].isascii()])
