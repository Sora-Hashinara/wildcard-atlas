"""How long chains take: exact chain counts, brute force timing, and the real planner. P5R rules. No game needed."""
import sys, os, random, time, itertools, statistics as st; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p5r import Rules; from atlas import planner as P
from collections import Counter
R = Rules(); ids = list(R.p); lv = lambda i: R.p[i]['level']; T = time.perf_counter
t = T(); pairs = [(a, b, r) for a, b in itertools.combinations(ids, 2) for r in [R.fuse(a, b)] if r]; print('pairs', len(pairs), 'made in %.2fs' % (T()-t), flush=True)
W = [{i: 1 for i in ids}]
for n in range(1, 9):
    c = Counter()
    for a, b, r in pairs:
        c[r] += sum(W[i].get(a, 0)*W[n-1-i].get(b, 0) for i in range(n))
    W.append(c); print('chains with', n, 'fusions:', format(sum(c.values()), ','), flush=True)
n = len(pairs); print('first x second pairs of fusions:', format(n*(n-1)//2, ','), flush=True)
if 'brute' in sys.argv:
    idx = {p: k for k, p in enumerate(ids)}; tab = [[0]*len(ids) for _ in ids]
    for a, b, r in pairs: tab[idx[a]][idx[b]] = tab[idx[b]][idx[a]] = r
    res = [idx[r] for _, _, r in pairs]; t = T(); hit = 0; tgt = max(W[1], key=W[1].get)
    for k in range(n):
        row = tab[res[k]]
        for j in range(k+1, n):
            if row[res[j]] == tgt: hit += 1
    print('brute force, all of them, one target: %.1fs, target %s, hits %s' % (T()-t, R.name(tgt), format(hit, ',')), flush=True)
    c1 = W[1]; same = sum(c1.get(a, 0)*c1.get(b, 0) for a, b, r in pairs if r == tgt)
    print('the same count worked out another way:', format(same, ','), flush=True)
random.seed(1); low = sorted(ids, key=lv)
def show(name, ts, ls): print('%s: %d runs, typical %.3fs, slowest %.3fs, plan found %d, chain length typical %s longest %s' % (name, len(ts), st.median(ts), max(ts), len(ls), st.median(ls) if ls else '-', max(ls) if ls else '-'), flush=True)
for size in (5, 10, 25, 54, 150):
    for kind, pool in (('low level', low[:max(size, 40)]), ('any level', ids)):
        ts, ls = [], []; all_ = []
        for k in range(3):
            book = {i: (lv(i), R.fresh_price(i)) for i in random.sample(pool, size)}
            for tgt in random.sample([i for i in ids if i not in book], 25):
                t = T(); q = P.plan_compendium(R, [], book, tgt); ts.append(T()-t)
                if q: ls.append(len(q.todo))
            t = T(); P.plan_compendium(R, [], book, None); all_.append(T()-t)
        show('compendium %d registered, %s' % (size, kind), ts, ls); print('   whole list of what can be made: slowest %.2fs' % max(all_), flush=True)
for size in (6, 8, 10, 12):
    ts, ls = [], []
    for k in range(2):
        ro = [(i, lv(i)) for i in random.sample(ids, size)]; t = T(); cut = T()+60
        q = P.plan_roster(R, ro, None, cancelled=lambda: T() > cut); ts.append(T()-t); ls += [len(x.order()) for x in q.values()] if q else []
    show('held personas only, %d held, up to 7 used, whole list (60s cut-off)' % size, ts, ls)
for size in (8, 12):  # the limits the window really uses
    ts, ls, al = [], [], []
    for k in range(3):
        ro = [(i, lv(i)) for i in random.sample(ids, size)]; m = size if size <= 8 else 6; t = T(); q = P.plan_roster(R, ro, None, max_used=size if size <= 8 else 5); al.append(T()-t)
        for tgt in random.sample([i for i in ids if i not in dict(ro)], 8):
            t = T(); q = P.plan_roster(R, ro, tgt, max_used=m); ts.append(T()-t); ls += [len(q[0].order())] if q else []
    show('as in the window, held only, %d held, one target' % size, ts, ls); print('   whole list: slowest %.2fs' % max(al), flush=True)
