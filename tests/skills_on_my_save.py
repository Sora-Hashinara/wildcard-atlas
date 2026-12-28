# Example skill plans on the running game's save (read only). Run from the Wildcard Atlas folder.
import sys,time,random; sys.path.insert(0,'.'); sys.stdout.reconfigure(encoding='utf-8')
from atlas.rules_p5r import Rules; from atlas.game_p5r import Game; from atlas import skills as S
import struct; from atlas.game_p5r import ROSTER,SLOT
R=Rules();g=Game();R.set_unavailable(g.unavailable(R));N={R.name(i):i for i in R.p};K={v:int(k) for k,v in R.data['skill_names'].items()}
book={i:(l,[s for s in sk if s],R.price(sk,st,g.discount())) for i,(l,sk,st) in g.registered(R).items()}
held=[]
for k in range(g.slots()):
    r=g.read(g.base+ROSTER+SLOT*k,48); f,i=struct.unpack_from('<HH',r)
    if f&1 and i in R.p: held.append((i,r[4],[s for s in struct.unpack_from('<8H',r,12) if s]))
J=g.joker_level();print('Joker',J,'money',g.money(),'book',len(book));[print('held',R.name(i),l,[R.skill(s) for s in sk]) for i,l,sk in held]
ok=lambda s:g.recipe_ready(s); random.seed(4); T=time.perf_counter; have={}
for i,(l,sk,y) in book.items():
    for s in sk: have.setdefault(s,[]).append(R.name(i))
print('skills around:',sorted(R.skill(s) for s in have)); ts=[]; shown=0
heldids={h[0] for h in held}
for t in range(14):
    tgt=random.choice([i for i in R.p if J-12<=R.p[i]['level']<=J and i not in heldids and i not in R.unavailable and not R.is_dlc(i) and not R.is_treasure(i)]); c=[s for s in have if R.can_inherit(tgt,s) and s not in R.p[tgt]['skills']]
    k=(2,3,4)[t%3]; w=random.sample(c,k); a=T(); stop=a+12; p=S.plan(R,held,book,tgt,w,max_level=J,recipe_ok=ok,cancelled=lambda:T()>stop); d=T()-a; ts.append(d)
    print('%.1fs'%d,R.describe(tgt),[R.skill(s) for s in w],p and (p.fusions,p.yen))
    if p and p.fusions<=2 and shown<2: shown+=1; print('\n'.join(S.explain(R,p)))
print('real save: slowest %.1f'%max(ts))
