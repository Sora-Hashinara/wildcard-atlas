"""How long skill plans take, on random compendiums. No game needed. time_skills.py SEED"""
import sys, os, random, time, statistics as st; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p5r import Rules; from atlas import skills as S
R = Rules(); ids = list(R.p); T = time.perf_counter; random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1); end = T()+45
for size in ([int(sys.argv[2])] if len(sys.argv) > 2 else (15, 54)):
    for k in (1, 2, 4, 6, 8):
        ts = []; ln = []; no = cut = 0; look = []
        for _ in range(8):
            if T() > end: break
            book = {i: (R.p[i]['level'], R.p[i]['skills'], R.fresh_price(i)) for i in random.sample(ids, size)}; have = sorted({s for v in book.values() for s in v[1]}); tgt = random.choice([i for i in ids if i not in book and len(R.p[i]['skills']) <= 8-k] or ids)
            ok = [s for s in have if R.can_inherit(tgt, s)]; stop = T()+20; q = {}
            if len(ok) < k: continue
            t = T(); p = S.plan(R, [], book, tgt, random.sample(ok, k), cancelled=lambda: T() > stop, stats=q); d = T()-t; ts.append(d); look.append(q.get('looked', 0))
            if p: ln.append(p.fusions)
            elif T() > stop: cut += 1
            else: no += 1
        if ts: print('%d registered, %d skills: %d runs, typical %.2fs, slowest %.2fs, found %d (fusions %s), none %d, cut at 20s %d, remembered up to %d' % (size, k, len(ts), st.median(ts), max(ts), len(ln), sorted(ln), no, cut, max(look)), flush=True)
