"""Turns the P4G tables into atlas/data/p4g.json. Numbers come from the extracted tables, English names from the running game (read only)."""
import json, os, struct, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.game_p4g import Game
from where import folder
D = folder('ATLAS_P4G_TABLES')+'/'  # the folder with PERSONA.TBL and shops_and_fusion
ftd = lambda n: (lambda b: (b[16:16+struct.unpack_from('<I', b)[0]], struct.unpack_from('<I', b, 4)[0]))(open(D+'shops_and_fusion/%s.ftd' % n, 'rb').read())
def rows(n): q, k = ftd(n); z = len(q)//k; return [q[i*z:i*z+z] for i in range(k)]
def segs(f):
    b = open(D+f, 'rb').read(); o = 0; S = []
    while o+4 <= len(b):
        n = struct.unpack_from('<I', b, o)[0]
        if not n: break
        S.append(b[o+4:o+4+n]); o = (o+4+n+15) & ~15
    return S
g = Game(); B = g.base; text = lambda a, z, n: [g.read(B+a+z*i, z).split(b'\0')[0].decode('latin1') for i in range(n)]
PN = text(0x1047A00, 21, 256); SK = text(0x10423C0, 23, 602); ARC = text(0x1042135-21, 21, 29)
stat, grow = segs('PERSONA.TBL')[:2]; aff = segs('UNIT.TBL')[2]; el = segs('SKILL.TBL')[0]; el = [struct.unpack_from('b', el, 2*i)[0] for i in range(624)]
assert PN[189] == 'Izanagi-no-Okami' and SK[1] == 'Agi' and ARC[1] == 'Fool', 'names have moved'
P = []; used = [0, 1, 2, 3, 4, 6, 7]  # physical, fire, ice, electric, wind, light, dark
for i in range(256):
    r = stat[14*i:14*i+14]; fl = struct.unpack_from('<H', r)[0]; w = [struct.unpack_from('<BBH', grow, 70*i+6+4*j) for j in range(16)]; learn = [[a, s] for a, k, s in w if k == 1]
    if fl & 0x1c or fl in (0x22, 0xA6) or not r[3]: continue  # empty, party, enemy versions
    P.append(dict(id=i, name=PN[i], arcana=r[2], level=r[3], flags=fl, stats=list(r[4:9]), skills=[s for a, s in learn if a == 0][:8], inherit=struct.unpack_from('<H', r, 10)[0], learns=learn, trait=0, affinity=[[aff[32*i+2*k+1], aff[32*i+2*k]] for k in used]))
ids = {p['id'] for p in P}; SP = []
for f in ('NormalSP', 'ThirdSP', 'Fourth', 'Fifth', 'Sixth', 'Twelfth'):
    for r in rows('fclCombineTable_'+f):
        v = struct.unpack('<HHi18H', r); part = [x for x in v[5:17] if x]; assert v[0] in ids and set(part) <= ids and not v[1] and not any(v[17:]), r
        SP.append(dict(result=v[0], needs=None, ingredients=part))
grid = lambda n: [list(r) for r in rows(n)]; rank = list(ftd('fclCombineSkillTargetLv')[0])
ask = []
for k, r in enumerate(rows('MarguriteCmmTbl')):  # row n: what Margaret wants at rank n; 15 numbers, the first three are kind 0, persona, skill
    v = struct.unpack('<15i', r)
    if v[0] == 0: ask.append(dict(rank=k, persona=v[1], skill=v[2]))
assert [a['rank'] for a in ask] == list(range(1, 10))
J = dict(requests=dict(who='Margaret', link=20, arcana='Empress', list=ask), game='Persona 4 Golden', arcana=ARC, skill_rank=rank, skill_element=el, inherit_weight=[list(struct.unpack('<19h', r[:38])) for r in rows('fclCombineSkillAffinity')], inherit_slots=[list(r[:2]) for r in rows('fclCombineSkillLimit')], confidants={},
    personas=P, grid=grid('fclCombineTable_Normal'), grid_low=grid('fclCombineTable_Third_1'), grid_top=grid('fclCombineTable_Third_2'), treasure=[], special=SP, unlocks=[dict(needs=c, persona=p, kind=k) for c, p, k in (struct.unpack('<iHH', r) for r in rows('fclCombineLift'))],
    discounts=[[f, pct] for _, pct, _, f, _ in (struct.unpack('<HHiii', r) for r in rows('fclBookBonus'))],
    skill_names={s: SK[s] for s in range(1, 602) if SK[s].strip() and SK[s] != 'Blank' and not (len(SK[s]) == 3 and int('0'+SK[s], 16) == s if all(c in '0123456789ABCDEF' for c in SK[s]) else False)}, trait_names={})
json.dump(J, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'atlas', 'data', 'p4g.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(P), 'personas', len(SP), 'recipes', len(J['skill_names']), 'skills', ARC, len(rank), {s for p in P for _, s in p['learns']}-set(J['skill_names'])); print('affinity table in memory is the persona one:', g.read(struct.unpack('<Q', g.read(B+0xEC0988, 8))[0], 8192) == aff)
