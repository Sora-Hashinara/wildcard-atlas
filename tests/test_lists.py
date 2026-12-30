"""The "can be made now" list of held personas against every possible order of fusions, on random stocks. No game needed. test_lists.py GAME SEED SECONDS   (p5r, p4g, p3r)"""
import sys, os, random, itertools, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas import rules_p5r, rules_p4g, rules_p3r, planner as P
R = dict(p5r=rules_p5r, p4g=rules_p4g, p3r=rules_p3r)[sys.argv[1]].Rules(); random.seed(int(sys.argv[2])); end = time.time()+float(sys.argv[3]); base = lambda i: R.p[i]['level']; big = [s for s in R.special if len(s['ingredients']) > 2]; ids = sorted(R.p); n = total = 0; miss = []
def brute(held):
    out = set(); seen = set()
    def go(h):
        if h in seen: return
        seen.add(h); new = []
        for w in (2, 3) if R.TRIPLE else (2,):
            for c in itertools.combinations(sorted(h), w): new.append(((R.fuse if w == 2 else R.fuse3)(*[x[0] for x in c], *[x[1] for x in c]), c))
        have = {x[0] for x in h}; new += [(s['result'], [x for x in h if x[0] in s['ingredients']]) for s in big if set(s['ingredients']) <= have]
        for r, c in new:
            rest = h-set(c)
            if r and r not in {z[0] for z in rest}: out.add(r); go(rest | {(r, base(r))})
    go(frozenset(held)); return out-{i for i, _ in held}
while time.time() < end:
    size = random.choice((4, 5) if R.TRIPLE else (4, 5, 5, 6)); pool = random.sample(ids, size)
    if random.random() < .3: q = random.choice(R.special)['ingredients']; pool = list(dict.fromkeys(q[:size]+pool))[:size]
    held = [(i, min(99, base(i)+random.choice((0, 0, 7)))) for i in pool]; want = brute(held); got = P.plan_roster(R, held, None); n += 1; total += len(want)
    for i, s in got.items():  # every plan must be possible in its order
        h = dict(held)
        for x in s.order(): k = [P.pid(q) for q in x.parts]; [h.pop(q) for q in k]; assert x.result not in h; h[x.result] = base(x.result)
    for i in want ^ set(got): miss.append(([(R.name(a), l) for a, l in held], R.name(i), 'missing' if i in want else 'extra'))
    for i in random.sample(sorted(want), min(2, len(want))):
        if not P.plan_roster(R, held, i): miss.append(([(R.name(a), l) for a, l in held], R.name(i), 'single plan missing'))
print('%s seed %s: %d stocks, %d personas, wrong %d %s' % (sys.argv[1], sys.argv[2], n, total, len(miss), miss[:2])); sys.exit(bool(miss))
