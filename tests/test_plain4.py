"""Normal plans for P4G: compendium planner against every possible way, held personas timing, replays. No game needed. test_plain4.py SEED SECONDS"""
import sys, os, random, time, itertools; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
from atlas.rules_p4g import Rules; from atlas import planner as P; from atlas.triple import fuse
R = Rules(); ids = sorted(R.p); random.seed(int(sys.argv[1])); T = time.perf_counter; end = T()+float(sys.argv[2])*.6; base = lambda i: R.p[i]['level']; n = wrong = longer = dear = 0
def replay(plan, held, book, tgt):
    hand = dict(held); reg = {i: v[0] for i, v in book.items()}
    for t in plan.todo:
        for i, how, l, y in t.parts:
            if how == 'buy': assert i not in hand; hand[i] = l; assert reg.get(i, base(i)) == l
            assert hand[i] == l
        [hand.pop(q[0]) for q in t.parts]; k = [q[0] for q in t.parts]
        assert fuse(R, k, [q[2] for q in t.parts]) == t.result if len(k) < 4 else any(set(s['ingredients']) == set(k) and s['result'] == t.result for s in R.special); assert t.result not in hand; hand[t.result] = base(t.result); reg.setdefault(t.result, base(t.result))
    assert tgt in hand
while T() < end:
    own = {i: base(i)+random.choice((0, 0, 6)) for i in random.sample(ids, 5)}; book = {i: (l, random.randrange(2000, 9000)) for i, l in own.items()}; depth = {}; low = {i: v[1] for i, v in book.items()}
    def go(have, d):
        for w in (2, 3):
            for c in itertools.combinations(sorted(have), w):
                r = fuse(R, list(c), [own.get(i, base(i)) for i in c])
                if r and r not in have:
                    if d+1 < depth.get(r, 9): depth[r] = d+1
                    if d < 1: go(have | {r}, d+1)
    go(frozenset(own), 0)
    for tgt in random.sample(sorted(depth), min(10, len(depth))):
        q = P.plan_compendium(R, [], book, tgt); n += 1
        if not q: wrong += 1; print('MISSED', R.name(tgt), depth[tgt]); continue
        replay(q, {}, book, tgt); longer += len(q.todo) > depth[tgt]; z = P.plan_compendium(R, [], book, tgt, cheapest=True); replay(z, {}, book, tgt); dear += z.yen > q.yen
print('compendium: %d targets, wrong %d, longer than the best %d, "lowest cost" dearer than "fewest" %d' % (n, wrong, longer, dear), flush=True)
for size, used in ((12, 5), (12, 6), (8, 8), (6, 6)):
    ro = [(i, base(i)+3) for i in random.sample(ids, size)]; t = T(); a = P.plan_roster(R, ro, None, max_used=used); d = T()-t; tgt = random.choice([i for i in a] or ids); t = T(); q = P.plan_roster(R, ro, tgt, max_used=used); print('held %d, up to %d used: list of %d in %.1fs, one target %.1fs' % (size, used, len(a), d, T()-t), flush=True)
    for i, st in a.items():
        h = dict(ro)
        for s in st.order(): k = [P.pid(x) for x in s.parts]; r = fuse(R, k, [h[i2] for i2 in k]) if len(k) < 4 else s.result; assert r == s.result; [h.pop(i2) for i2 in k]; assert r not in h; h[r] = base(r)
mk = {i: (base(i), R.fresh_price(i)) for i in random.sample(ids, 120)}; held = [(i, base(i)) for i in random.sample(sorted(mk), 12)]
for ch in (False, True): t = T(); a = P.plan_compendium(R, held, mk, None, 99, cheapest=ch); print('120 registered, whole list: %d in %.1fs' % (len(a), T()-t), flush=True); [replay(q, held, mk, i) for i, q in a.items()]
print('\n'.join(P.explain(R, P.plan_roster(R, [(i, base(i)) for i, _ in ro], random.choice(sorted(P.plan_roster(R, ro, None))))[0]) if 1 else [])); sys.exit(wrong > 0)
