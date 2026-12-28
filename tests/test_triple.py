"""P4G planners against every possible way on small cases, and replays of bigger plans with the plain rules. No game needed. test_triple.py SEED SECONDS PART (held, book, big)"""
import sys, os, random, time, itertools; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p4g import Rules; from atlas import triple as X
R = Rules(); ids = sorted(R.p); seed = int(sys.argv[1]); random.seed(seed); T = time.perf_counter; end = T()+float(sys.argv[2]); part = sys.argv[3]; base = lambda i: R.p[i]['level']
def check(plan, held, book, target, wanted, train=0):
    hand = {i: (l, tuple(sk)) for i, l, sk in held}; made = set()
    def ready(x):
        l, sk = hand[x.id]
        if x.trained: assert x.trained <= train and x.level == l+x.trained and set(x.skills) <= set(sk) | {s for w, s in R.p[x.id]['learns'] if l < base(x.id)+w <= x.level} and len(x.skills) <= 8
        else: assert (x.level, set(x.skills)) == (l, set(sk)), (x.level, x.skills, l, sk)
    for x, row in zip(plan.steps, plan.rows):
        for p, how, y in row:
            if how == 'summon': assert p.id not in hand; hand[p.id] = book[p.id][:2]
            elif how == 'made': assert id(p) in made
            ready(p)
        n = [p.id for p in x.parts]; lv = [p.level for p in x.parts]; [hand.pop(i) for i in n]
        if len(n) <= 3: assert X.fuse(R, n, lv) == x.id, (n, lv, x.id)
        else: assert any(set(q['ingredients']) == set(n) and q['result'] == x.id for q in R.special)
        own = R.p[x.id]['skills']; can, k = R.inheritance(x.id, own, [p.skills for p in x.parts]); assert len(x.picked) == k and set(x.picked) <= set(can); assert x.id not in hand; hand[x.id] = (base(x.id), tuple(own)+x.picked); made.add(id(x))
    if plan.steps: ready(plan.goal)
    assert plan.goal.id == target and set(wanted) <= set(plan.goal.skills)
def results(h):
    """every single fusion possible with the hand h of (id, level, skills, used)"""
    for w in (2, 3):
        for c in itertools.combinations(h, w):
            r = X.fuse(R, [x[0] for x in c], [x[1] for x in c])
            if r: yield r, c
def children(r, c): own = R.p[r]['skills']; can, k = R.inheritance(r, own, [sorted(x[2]) for x in c]); return [frozenset(own) | set(q) for q in itertools.combinations(can, k)]
short = [i for i in ids if len(R.p[i]['skills']) <= 3]; n = wrong = longer = 0
if part == 'held':
    while T() < end:
        size = random.choice((4, 4, 5)); held = [(i, base(i)+random.choice((0, 0, 7)), tuple(R.p[i]['skills'])) for i in random.sample(short, size)]; out = {}; seen = set(); plain = random.random() < .5
        def go(h):
            if h in seen or T() > end+15: return
            seen.add(h)
            for r, c in results(h):
                rest = h-set(c)
                if r in {z[0] for z in rest}: continue
                for sk in ([frozenset()] if plain else children(r, c)): z = (r, base(r), sk, sum(x[3] for x in c)); out.setdefault(r, set()).add((z[3], sk)); go(rest | {z})
        go(frozenset((i, l, frozenset() if plain else frozenset(sk), 1) for i, l, sk in held)); mine = {h[0] for h in held}; pool = sorted({s for h in held for s in h[2]}); every = {}
        if T() > end+15: break
        if plain: X.plan_held(R, held, None, every=every); a, b = set(every), set(out)-mine; n += 1; wrong += a != b; a != b and print('LIST', [R.name(i) for i in a ^ b])
        for tgt in random.sample(sorted(out), min(8, len(out))):
            if tgt in mine: continue
            for k in ((0,) if plain else (1, 2, 3)):
                w = random.sample(pool, min(k, len(pool))); d = min([u for u, sk in out[tgt] if set(w) <= sk] or [0]); q = X.plan_held(R, held, tgt, w); n += 1
                if bool(q) != bool(d): wrong += 1; print('WRONG', [R.name(h[0]) for h in held], R.name(tgt), w, d, bool(q))
                elif q: check(q[0], held, {}, tgt, w); longer += len([1 for x in q[0].steps for p in x.parts if p.how == 'held']) > d
elif part == 'book':
    while T() < end:
        book = {i: (base(i)+random.choice((0, 0, 9)), R.p[i]['skills'], 1000) for i in random.sample(short, 4)}; first = [(i, v[0], frozenset(v[1]), 0) for i, v in book.items()]; one = {(r, sk) for r, c in results(first) for sk in children(r, c)}; two = set(); have = first+[(r, base(r), sk, 1) for r, sk in one]
        for w in (2, 3):
            for a in have[4:]:
                for c in itertools.combinations(first, w-1):
                    c = (a,)+c
                    if len({x[0] for x in c}) < w: continue
                    r = X.fuse(R, [x[0] for x in c], [x[1] for x in c])
                    if r: two |= {(r, sk) for sk in children(r, c)}
        every = [(1, z) for z in one if z[0] not in book]+[(2, z) for z in two if z[0] not in book]
        for _ in range(12):
            if not every: break
            d, z = random.choice(every); w = random.sample(sorted(z[1]), min(len(z[1]), random.choice((1, 2, 3, 4)))); d = min(e for e, q in every if q[0] == z[0] and set(w) <= q[1]); q = X.plan(R, [], book, z[0], w); n += 1
            if not q: wrong += 1; print('MISSED', d, R.name(z[0]), w); continue
            check(q, [], book, z[0], w); longer += q.fusions > d; assert q.fusions >= d
else:
    ts = {}; none = cut = 0
    while T() < end:
        size = random.choice((15, 54, 120)); mk = lambda i: (min(99, base(i)+random.choice((0, 0, 4))), tuple(R.p[i]['skills']), 1000); pool = random.sample(ids, size+6); book = {i: mk(i) for i in pool[:size]}; held = [(i, *mk(i)[:2]) for i in pool[size-4:]]; k = random.choice((1, 2, 3, 4)); tr = random.choice((0, 0, 10)); tgt = random.choice([i for i in ids if i not in {h[0] for h in held}]); ok = [s for s in sorted({s for i in pool for s in R.p[i]['skills']}) if R.can_inherit(tgt, s)]
        if len(ok) < k: continue
        w = random.sample(ok, k); t = T(); stop = t+20; q = X.plan(R, held, book, tgt, w, train=tr, cancelled=lambda: T() > stop); d = T()-t; n += 1; ts.setdefault(k, []).append((d, q.fusions if q else None))
        if q: check(q, held, book, tgt, w, tr)
        elif d > 20: cut += 1
        else: none += 1
    for k, L in sorted(ts.items()): D = sorted(x for x, _ in L); print('%d skills: %d runs, typical %.2fs, slowest %.2fs, fusions %s' % (k, len(L), D[len(D)//2], D[-1], [f for _, f in L]))
    print('none', none, 'cut', cut)
print('seed %d %s: %d targets, wrong %d, longer %d' % (seed, part, n, wrong, longer)); sys.exit(wrong > 0)
