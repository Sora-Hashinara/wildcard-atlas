"""Turns the extracted Persona 3 Reload tables into atlas/data/p3r.json (facts only). No game needed."""
import csv, json, os
from where import folder
G = folder('ATLAS_P3R_TABLES')+'/'  # the tables_csv folder
def T(f): return list(csv.DictReader(open(G+f+'.csv', encoding='utf-8-sig')))
N = lambda f: {int(x['id']): list(x.values())[1].strip() for x in T('English/Xrd777/Blueprints/common/Names/'+f)}
B, C = 'Xrd777/Battle/Tables/', 'Xrd777/UI/Tables/Combine/'
PN, SN, RN = N('DatPersonaNameDataAsset'), N('DatSkillNameDataAsset'), N('DatRaceDataAsset')
grow, aff, sk = T(B+'DatPersonaGrowthDataAsset'), T(B+'DatPersonaAffinityDataAsset'), T(B+'DatSkillDataAsset'); key = lambda n, k, f: n+('' if k == 0 else '[%d]' % k)+f
assert all(int(x['id']) == k for L in (grow, aff, sk) for k, x in enumerate(L))
slots = [c for c in aff[0] if c.startswith('attr')]; shown = [0, 1, 2, 3, 4, 5, 6, 8, 9]; P = []  # slash, strike, pierce, fire, ice, electric, wind, light, dark
for x in T(B+'DatPersonaDataAsset'):
    i, fl, lv = int(x['id']), int(x['flag']), int(x['level'])
    if fl & 0x3d or not lv: continue
    learn = [[int(grow[i][key('skillEvent', k, '.level')]), int(grow[i][key('skillEvent', k, '.skillId')])] for k in range(16) if grow[i][key('skillEvent', k, '.eventId')] == '1']; v = [int(aff[i][c]) for c in slots]
    P.append(dict(id=i, name=PN[i], arcana=int(x['race']), level=lv, flags=fl, stats=[int(x[key('params', k, '')]) for k in range(5)], skills=[s for w, s in learn if w == 0][:8], inherit=int(x['succession']), learns=learn, trait=0, affinity=[[v[k] >> 8, v[k] & 255] for k in shown]))
names = {}
for p in P: names.setdefault(p['name'], []).append(p)
for n, L in names.items():
    if len(L) > 1:
        for p in L: p['name'] = '%s (base level %d)' % (n, p['level'])
ids = {p['id'] for p in P}; grid = [list(bytes.fromhex(x['Races'])) for x in T(C+'NormalSpreadDataAsset')]; special = []
for x in T(C+'SpecialSpreadDataAsset'):
    part = [int(x[key('SourceID', k, '')]) for k in range(6)]; part = [q for q in part if q]
    if part: assert int(x['ResultID']) in ids and set(part) <= ids, x; special.append(dict(result=int(x['ResultID']), needs=None, ingredients=part))
lift = [dict(persona=int(x['PersonaID']), any=int(x['OrFlag']), all=int(x['AndFlag'])) for x in T(C+'PersonaLiftDataAsset') if int(x['PersonaID'])]
gifts = {int(x['Value']): int(x['Flag']) for x in T(C+'CombineBirthDataAsset') if int(x['Value'])}
Q = [dict(id=int(x['id']), kind=x['Request.PersonaType'].split('::')[1], persona=int(x['Request.ID']), value=int(x['Request.Value']), received=int(x['ReceivedFlag']), done=int(x['EndFlag']), number=int(x['QuestIndex']), after=[int(x['OpenNo[%d]' % k]) for k in range(3) if int(x['OpenNo[%d]' % k])], month=int(x['StartMonth']), day=int(x['StartDay'])) for x in T('Xrd777/UI/Tables/VelvetRoomQuestDataAsset') if x['Request.Type'].endswith('::Persona')]
J = dict(game='Persona 3 Reload', arcana=[RN.get(k, '') for k in range(max(RN)+1)], skill_rank=[int(x['targetLv']) for x in sk], skill_element=[int(x['attr']) for x in sk], inherit_bits=[int(x['Bit']) for x in T(C+'SkillAffinityDataAsset')], inherit_slots=[[int(x['TotalSkillNum']), int(x['InheritanceSkillNum'])] for x in T(C+'SkillLimitDataAsset')],
    confidants={}, personas=P, grid=grid, treasure=[], special=special, unlocks=lift, gifts=gifts, skill_names={int(x['id']): SN[int(x['id'])] for x in sk if SN.get(int(x['id'])) and int(x['id']) and not SN[int(x['id'])].lower().startswith(('unused', 'blank', 'reserve', '未'))}, trait_names={}, errands=dict(who='Elizabeth', list=sorted(Q, key=lambda q: q['number'])))
json.dump(J, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'atlas', 'data', 'p3r.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(P), 'personas', len(special), 'recipes', len(J['skill_names']), 'skills', J['arcana']); print([p['name'] for p in P if not p['name'].isascii() or 'base level' in p['name']], len(grid), {len(r) for r in grid}, slots[:3], [s for p in P for _, s in p['learns'] if s not in J['skill_names']])
