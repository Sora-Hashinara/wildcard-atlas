"""Skill planner: every plan is replayed with the plain rules, and compared with an exhaustive search on small compendiums. No game needed.
test_skills.py SEED SECONDS [p3r]"""
import sys, os, random, time, itertools; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas import skills as S; from atlas import rules_p5r, rules_p3r; Rules = rules_p3r.Rules if 'p3r' in sys.argv else rules_p5r.Rules
R = Rules(); ids = list(R.p); seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1; random.seed(seed); T = time.perf_counter; end = T()+(float(sys.argv[2]) if len(sys.argv) > 2 else 40)
def check(plan, held, book, target, wanted, train=0):
    """do it like the game: nothing twice in hand, right result, only skills the skill screen offers, exactly as many as it allows"""
    hand = {i: (l, tuple(sk)) for i, l, sk in held}; made = {}
    def raised(x, l, sk):
        if not x.trained: assert (x.level, x.skills) == (l, tuple(sk)); return
        assert x.trained <= train and x.level == l+x.trained; legal = set(sk) | {s for w, s in R.p[x.id]['learns'] if l < R.p[x.id]['level']+w <= x.level}; assert set(x.skills) <= legal and len(x.skills) <= 8
    for x, row in zip(plan.steps, plan.rows):
        assert [q[0] for q in row] == list(x.parts)
        for p, how, y in row:
            if how == 'summon': assert p.id not in hand; hand[p.id] = book[p.id][:2]
            elif how == 'made': assert id(p) in made
            else: assert p.how == 'held'
            raised(p, *hand[p.id])
        for p in x.parts: del hand[p.id]
        n = [p.id for p in x.parts]; assert len(set(n)) == len(n)
        if len(n) == 2: assert R.fuse(n[0], n[1], x.parts[0].level, x.parts[1].level) == x.id
        else: assert any(set(q['ingredients']) == set(n) and q['result'] == x.id for q in R.special)
        own = R.p[x.id]['skills']; can, k = R.inheritance(x.id, own, [p.skills for p in x.parts]); assert len(x.picked) == k == len(set(x.picked)) and set(x.picked) <= set(can)
        assert x.id not in hand; hand[x.id] = (R.p[x.id]['level'], tuple(own)+x.picked); made[id(x)] = 1
    raised(plan.goal, *hand[target] if plan.steps else book[target][:2]); assert plan.goal.id == target and set(wanted) <= set(plan.goal.skills)
def all_ways(book, depth):
    """every (persona, exact skills) that can be made with up to `depth` fusions in total, every choice of skills tried"""
    layer = [{(i, frozenset(v[1])) for i, v in book.items()}]; seen = set(layer[0])
    for d in range(1, depth+1):
        new = set()
        for a in range((d+1)//2):
            for x, y in itertools.product(layer[a], layer[d-1-a]):
                r = R.fuse(x[0], y[0], *(book[z[0]][0] if z in layer[0] else R.p[z[0]]['level'] for z in (x, y))) if x[0] != y[0] else None
                if not r: continue
                own = R.p[r]['skills']; can, k = R.inheritance(r, own, [sorted(x[1]), sorted(y[1])])
                for c in itertools.combinations(can, k):
                    z = (r, frozenset(own) | set(c))
                    if z not in seen: new.add(z)
        seen |= new; layer.append(new)
    return layer
n = longer = missed = 0
while T() < end:
    book = {i: (R.p[i]['level'], R.p[i]['skills'], 1000) for i in random.sample([i for i in ids if len(R.p[i]['skills']) <= 4], 4)}; L = all_ways(book, 2); flat = [(d, z) for d in (1, 2) for z in L[d] if z[0] not in book]
    if not flat: continue
    for _ in range(12):
        d, z = random.choice(flat); w = random.sample(sorted(z[1]), min(len(z[1]), random.choice((1, 2, 3, 4)))); d = min(e for e, q in flat if q[0] == z[0] and set(w) <= q[1]); p = S.plan(R, [], book, z[0], w); n += 1
        if not p: missed += 1; print('MISSED', d, R.name(z[0]), w); continue
        check(p, [], book, z[0], w); longer += p.fusions > d; assert p.fusions >= d or p.fusions == d
print('seed %d against every possible way (up to 2 fusions): %d targets, missed %d, longer than the shortest %d' % (seed, n, missed, longer)); m = found = trained = 0; end = T()+(float(sys.argv[2]) if len(sys.argv) > 2 else 40)/2
while T() < end:  # bigger: held personas, compendium, training; only the replay is checked
    pool = random.sample(ids, 40); mk = lambda i: (R.p[i]['level'], tuple(R.p[i]['skills']), 1000); book = {i: mk(i) for i in pool[:30]}; held = [(i, *mk(i)[:2]) for i in pool[28:36]]; tr = random.choice((0, 0, 10)); have = sorted({s for i in pool[:36] for s in R.p[i]['skills']}); tgt = random.choice([i for i in ids if i not in pool]); ok = [s for s in have if R.can_inherit(tgt, s)]
    if len(ok) < 3: continue
    w = random.sample(ok, 3); stop = T()+6; p = S.plan(R, held, book, tgt, w, train=tr, cancelled=lambda: T() > stop); m += 1
    if p: check(p, held, book, tgt, w, tr); found += 1; trained += any(q.trained for x in p.steps for q in x.parts + (p.goal,))
print('seed %d bigger cases: %d tried, %d plans, all replayed correctly (%d with training)' % (seed, m, found, trained))
def in_hand(held):
    """every order of fusions with these personas and every choice of skills: persona -> list of (personas used, skills)"""
    out = {}; seen = set()
    def go(h):
        if h in seen: return
        seen.add(h); names = {x[0] for x in h}
        for x, y in itertools.combinations(h, 2):
            r = R.fuse(x[0], y[0], x[1], y[1]); rest = h-{x, y}
            if not r or r in {z[0] for z in rest}: continue
            own = R.p[r]['skills']; can, k = R.inheritance(r, own, [sorted(x[2]), sorted(y[2])])
            for c in itertools.combinations(can, k): z = (r, R.p[r]['level'], frozenset(own) | set(c), x[3]+y[3]); out.setdefault(r, set()).add((z[3], z[2])); go(rest | {z})
    go(frozenset((i, l, frozenset(sk), 1) for i, l, sk in held)); return out
n = wrong = longer = 0; end = T()+(float(sys.argv[2]) if len(sys.argv) > 2 else 40)/2
while T() < end:
    held = [(i, R.p[i]['level'], tuple(R.p[i]['skills'])) for i in random.sample([i for i in ids if len(R.p[i]['skills']) <= 4], 4)]; every = in_hand(held); mine = {h[0] for h in held}; pool = sorted({s for h in held for s in h[2]})
    for tgt in random.sample(sorted(every), min(6, len(every))):
        if tgt in mine: continue
        for k in (1, 2, 3):
            w = random.sample(pool, min(k, len(pool))); d = min([u for u, sk in every[tgt] if set(w) <= sk] or [0]); q = S.plan_held(R, held, tgt, w); n += 1
            if bool(q) != bool(d): wrong += 1; print('WRONG', R.name(tgt), w, d, bool(q))
            elif q: check(q, held, {}, tgt, w); longer += len({h for x in q.steps for p in x.parts if p.how == 'held' for h in [p.id]}) > d
print('seed %d held only, against every possible way: %d targets, wrong %d, longer %d' % (seed, n, wrong, longer)); sys.exit(missed > 0 or wrong > 0)
