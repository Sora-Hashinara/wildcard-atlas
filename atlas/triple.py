"""Planning for games with three-persona fusion (Persona 4 Golden). Works on whole blocks of combinations with numpy."""
import itertools
import numpy as np
from .skills import Have, Plan, replay, most
BIG = 200
class Fuser:
    """the fusion rules for arrays of personas. A persona is its place in self.ids; len(ids) means no result"""
    def __init__(s, rules):
        R = s.R = rules; s.ids = sorted(R.p); s.at = {i: k for k, i in enumerate(s.ids)}; s.none = n = len(s.ids); s.arc = np.array([R.p[i]['arcana'] for i in s.ids]+[0]); s.base = np.array([R.p[i]['level'] for i in s.ids]+[0])
        def square(g): m = np.zeros((30, 30), np.int64); [m.__setitem__((a+1, b+1), g[min(a, b)][max(a, b)]) for a in range(len(g)) for b in range(len(g))]; return m
        s.pair, s.low, s.high = square(R.grid), square(R.data['grid_low']), square(R.data['grid_top'])
        s.list = []; s.up = np.zeros((30, 160), np.int64); s.down = np.zeros((30, 160), np.int64); s.top = np.full(30, n); s.toplevel = np.zeros(30, np.int64)
        for g in range(30):
            L = sorted((l, i) for l, i in R.by.get(g, ()))
            for order, table, fits in ((L, s.up, lambda l, t: l >= t), (sorted(L, key=lambda x: (-x[0], x[1])), s.down, lambda l, t: l <= t)):
                o = len(s.list); s.list += [s.at[i] for _, i in order]+[-1]
                for t in range(160): table[g, t] = o+next((k for k, (l, _) in enumerate(order) if fits(l, t)), len(order))
            if L: s.toplevel[g] = max(l for l, _ in L); s.top[g] = s.at[min(i for l, i in L if l == s.toplevel[g])]
        s.list = np.array(s.list); s.two = [(sorted(s.at[i] for i in q['ingredients']), s.at[q['result']]) for q in R.special if len(q['ingredients']) == 2 and q['result'] not in R.unavailable]; s.three = [(sorted(s.at[i] for i in q['ingredients']), s.at[q['result']]) for q in R.special if len(q['ingredients']) == 3 and q['result'] not in R.unavailable]
    def pick(s, table, g, t, parts):
        k = table[g, t]
        for _ in parts:
            r = s.list[k]; hit = np.zeros(r.shape, bool)
            for p in parts: hit |= r == p
            k = k+hit
        r = s.list[k]; r = np.where(r >= 0, r, np.where(s.toplevel[g] < t, s.top[g], s.none))
        for p in parts: r = np.where(r == p, s.none, r)
        return np.where(g == 0, s.none, r)
    def fuse2(s, a, b):
        g = s.pair[s.arc[a], s.arc[b]]; t = (s.base[a]+s.base[b])//2+1; same = (g == s.arc[a]) & (g == s.arc[b]); r = np.where(same, s.pick(s.down, g, t, (a, b)), s.pick(s.up, g, t, (a, b))); r = np.where(a == b, s.none, r); lo, hi = np.minimum(a, b), np.maximum(a, b)
        for q, x in s.two: r = np.where((lo == q[0]) & (hi == q[1]), x, r)
        return r
    def fuse3(s, a, b, c, la, lb, lc):
        """la, lb, lc: current levels"""
        x, y, z = s.arc[a], s.arc[b], s.arc[c]; ka, kb, kc = la*64-x, lb*64-y, lc*64-z; first = (ka >= kb) & (ka >= kc); second = ~first & (kb >= kc)
        m = np.where(first, s.low[y, z], np.where(second, s.low[x, z], s.low[x, y])); h = np.where(first, x, np.where(second, y, z)); g = np.where(m == 0, 0, s.high[h, m])
        r = s.pick(s.up, g, (s.base[a]+s.base[b]+s.base[c])//3+5, (a, b, c)); r = np.where((a == b) | (b == c) | (a == c), s.none, r)
        for q, w in s.three: hit = np.ones(r.shape, bool); [hit.__iand__((a == v) | (b == v) | (c == v)) for v in q]; r = np.where(hit, w, r)
        return r
def fuse(R, ids, levels):
    """the plain rules for two or three personas"""
    return R.fuse(*ids, *levels) if len(ids) == 2 else R.fuse3(*ids, *levels)
def partitions(bits):
    """ways to share out a set of skills over at most three personas"""
    if not bits: return [()]
    b = bits & -bits; out = []
    for p in partitions(bits ^ b): out += [p+(b,)]*(len(p) < 3)+[p[:k]+(p[k] | b,)+p[k+1:] for k in range(len(p))]
    return out
class Skills:
    """what a set of wanted skills means for every persona"""
    def __init__(s, R, F, wanted, target):
        s.R, s.F = R, F; W = tuple(dict.fromkeys(wanted)); s.bit = {q: 1 << k for k, q in enumerate(W)}; s.full = (1 << len(W))-1; s.can = {}; s.own = [tuple(R.p[i]['skills']) for i in F.ids]; s.inh = np.array([sum(b for q, b in s.bit.items() if R.can_inherit(i, q)) for i in F.ids]+[0]); s.omask = np.array([s.mask(o) for o in s.own]+[0]); s.on = np.array([len(o) for o in s.own]+[8]); s.slots = np.array([R.slots_for(n) for n in range(130)]); s.sub = [np.array([m for m in range(s.full+1) if m & ~M == 0]) for M in range(s.full+1)]; s.pop = np.array([bin(m).count('1') for m in range(s.full+1)]); s.target = target
    def mask(s, sk): return sum(s.bit[q] for q in set(sk) if q in s.bit)
    def child(s, r, parts, fee=lambda i: 0):
        """the persona made from these parts, one for every worthwhile choice of skills"""
        R = s.R; i = s.F.ids[r]; O = s.own[r]
        if r not in s.can: s.can[r] = {q for q in range(1, len(R.data['skill_rank'])) if R.can_inherit(i, q)}
        seen = list(dict.fromkeys(q for p in parts for q in p.skills if q in s.can[r] and q not in O)); k = min(8-len(O), R.slots_for(sum(p.n for p in parts)), len(seen)); good = [q for q in seen if q in s.bit]; rest = [q for q in seen if q not in s.bit]; c = (1+sum(p.cost[0] for p in parts), sum(p.cost[1] for p in parts), sum(p.cost[2] for p in parts)+fee(i))
        for g in (good,) if len(good) <= k else itertools.combinations(good, k): pick = tuple(g)+tuple(rest[:k-len(g)]); yield Have(i, R.p[i]['level'], O+pick, s.mask(O+pick), c, 'fuse', tuple(parts), pick, used=sum(p.used for p in parts))
    def trained(s, x, train):
        """the same persona after enough levels to learn a wanted skill"""
        p = s.R.p[x.id]; late = [(p['level']+w, q) for w, q in p['learns'] if w]
        for top in sorted({l for l, q in late if q in s.bit and x.level < l <= min(99, x.level+train)}):
            new = [q for l, q in late if x.level < l <= top and q not in x.skills]; keep = [q for q in list(x.skills)+new if q in s.bit]; sk = tuple((keep+[q for q in list(x.skills)+new if q not in keep])[:8]); m = s.mask(sk)
            if m & ~x.mask: yield Have(x.id, top, sk, m, (x.cost[0], x.cost[1]+top-x.level, x.cost[2]), x.how, x.parts, x.picked, top-x.level, x.used)
def allowed(R, recipe_ok, max_level): return [s for s in R.special if len(s['ingredients']) > 3 and s['result'] not in R.unavailable and recipe_ok(s) and R.p[s['result']]['level'] <= max_level]
def possible(R, target, wanted, train): return len(set(wanted)-set(R.p[target]['skills'])) <= most(R, target)+len([1 for w, _ in R.p[target]['learns'] if 0 < w <= train])
def plan_held(rules, held, target, wanted=(), max_level=99, max_used=6, train=0, recipe_ok=lambda s: True, fee=lambda i: 0, cancelled=lambda: False, limit=1, every=None):
    """Only the personas in hand, each used once; the fewest of them, then the fewest fusions. Returns up to `limit` plans.
    every: a dict to fill with a plan for each persona that can be made (then target is None)"""
    R = rules
    if target is not None and not possible(R, target, wanted, train): return []
    F = Fuser(R); K = Skills(R, F, wanted, target); n = len(held); own = {F.at[i] for i, _, _ in held}; big = allowed(R, recipe_ok, max_level); level = [R.p[i]['level'] <= max_level for i in F.ids]+[False]; okay = np.array(level); reach = {}; goal = F.at[target] if target is not None else -1; found = []; seen = set(); place = {i: 1 << k for k, (i, _, _) in enumerate(held)}; bits = np.array([place.get(i, 0) for i in F.ids]+[0])
    class Box:  # everything one group of held personas can become
        def __init__(s): s.by = {}; s.items = None
        def put(s, x):
            if x.how == 'fuse': x.again = place.get(x.id, 0)
            for p in x.parts: x.again |= p.again  # held personas that are made anew on the way
            L = s.by.setdefault(x.id, [])
            if any(y.mask & x.mask == x.mask and y.n >= x.n and y.cost[0] <= x.cost[0] and not y.again & ~x.again for y in L): return
            if x.again & x.used and replay(x, {i for i, b in place.items() if b & x.used}, {}) is None: return
            L[:] = [y for y in L if not (x.mask & y.mask == y.mask and x.n >= y.n and x.cost[0] <= y.cost[0] and not x.again & ~y.again)]+[x]
            if train and not x.trained: [s.put(y) for y in K.trained(x, train)]
        def close(s): s.items = [x for L in s.by.values() for x in L]; s.arr = np.array([(F.at[x.id], x.level, x.mask, x.n, x.cost[0], x.again) for x in s.items], np.int64).reshape(-1, 6); return s
    def cover(need, m):
        if not need: return [()] if not m else []
        out = []; q = m
        while q:
            if q in reach:
                for x in reach[q].by.get(need[0], ()): out += [(x,)+t for t in cover(need[1:], m ^ q)]
            q = (q-1) & m
        return sorted(out, key=lambda t: (sum(x.cost[0] for x in t), -sum(x.mask for x in t)))[:12]
    for k, (i, l, sk) in enumerate(held): sk = tuple(q for q in sk if q); b = Box(); b.put(Have(i, l, sk, K.mask(sk), (0, 0, 0), 'held', used=1 << k)); reach[1 << k] = b.close()
    for size in range(2, min(n, max_used)+1):
        ends = []
        for combo in itertools.combinations(range(n), size):
            if cancelled(): return []
            m = sum(1 << k for k in combo); box = Box(); low = m & -m; rest = m ^ low; rows = {2: [], 3: []}; q = rest
            while True:  # every split in two or three; the lowest one always goes first
                a, o = low | (rest ^ q), q
                if o:
                    A, O = reach[a], reach[o]
                    if len(A.items) and len(O.items): rows[2].append((a, o))
                    first = o & -o; z = o ^ first; y = z
                    while y:
                        b, c = first | (z ^ y), y
                        if len(A.items) and reach[b].items and reach[c].items: rows[3].append((a, b, c))
                        y = (y-1) & z
                if not q: break
                q = (q-1) & rest
            for w, L in rows.items():
                if not L: continue
                ix = [np.meshgrid(*[np.arange(len(reach[p].items)) for p in t], indexing='ij') for t in L]; which = np.concatenate([np.full(g[0].size, k) for k, g in enumerate(ix)]); idx = [np.concatenate([g[d].ravel() for g in ix]) for d in range(w)]; V = [np.concatenate([reach[t[d]].arr[g[d].ravel()] for t, g in zip(L, ix)]) for d in range(w)]
                r = F.fuse2(V[0][:, 0], V[1][:, 0]) if w == 2 else F.fuse3(*[v[:, 0] for v in V], *[v[:, 1] for v in V]); u = K.omask[r]
                for v in V: u = u | (v[:, 2] & K.inh[r])
                cost = 1+sum(v[:, 4] for v in V); tot = sum(v[:, 3] for v in V); room = np.minimum(8-K.on[r], K.slots[tot]); again = bits[r]
                for v in V: again = again | v[:, 5]
                key = (((r*256+u)*16+room)*64+cost)*4096+again; good = np.nonzero((r != F.none) & okay[r])[0]; good = good[np.argsort(key[good], kind='stable')]; kk = key[good]; first = np.concatenate(([True], kk[1:] != kk[:-1])) if len(kk) else np.zeros(0, bool); run = np.arange(len(kk))-np.maximum.accumulate(np.where(first, np.arange(len(kk)), 0)) if len(kk) else first
                for j in good[first | (again[good] > 0) & (run < 4)]:
                    for x in K.child(int(r[j]), [reach[p].items[int(idx[d][j])] for d, p in enumerate(L[which[j]])]): box.put(x)
            for s in big:
                if size >= len(s['ingredients']):
                    for t in cover(s['ingredients'], m): [box.put(x) for x in K.child(F.at[s['result']], t)]
            if every is not None:
                for i, L in box.by.items():
                    if F.at[i] not in own:
                        for x in sorted(L, key=lambda x: x.cost):
                            if i in every and every[i].fusions <= x.cost[0]: break
                            p = replay(x, [h[0] for h in held], {}, (), fee)
                            if p: every[i] = p
            if target is not None: ends += [x for x in box.by.get(target, ()) if x.mask == K.full]
            reach[m] = box.close()
        for x in sorted(ends, key=lambda x: (x.cost, sum(p.level for p in x.parts))):
            p = replay(x, [h[0] for h in held], {}, (), fee); sign = tuple(sorted((y.id, tuple(sorted(q.id for q in y.parts))) for y in p.steps)) if p else None
            if p and sign not in seen: seen.add(sign); found.append(p)
            if len(found) >= limit: break
        if found: break
    return found
def plan(rules, held, book, target, wanted, max_level=99, train=0, recipe_ok=lambda s: True, fee=lambda i: 0, cancelled=lambda: False, stats=None, free=()):
    """Personas in hand and the compendium, with wanted skills. First with everything, then without held personas that cannot be bought back as they are."""
    if not possible(rules, target, wanted, train): return None
    same = lambda i, l, sk: i in book and book[i][0] == l and set(filter(None, book[i][1])) == set(filter(None, sk)); odd = {i for i, l, sk in held if not same(i, l, sk)}
    q = search(rules, held, book, target, wanted, max_level, train, recipe_ok, fee, cancelled, stats, odd, ())
    return q if q or not odd or cancelled() else search(rules, held, book, target, wanted, max_level, train, recipe_ok, fee, cancelled, stats, odd, odd)
def search(R, held, book, target, wanted, max_level, train, recipe_ok, fee, cancelled, stats, odd, skip):
    """best[node, set of skills] = fewest fusions; repeated until nothing shorter can exist. A node is a persona at one level."""
    F = Fuser(R); K = Skills(R, F, wanted, target); mine = {i for i, _, _ in held}; order = [i for i, _, _ in held]; goal = F.at[target]; big = [s for s in allowed(R, recipe_ok, max_level) if s['result'] not in mine]
    node = {}; who = []; lev = []; best = np.full((0, K.full+1), BIG, np.int64); count = np.zeros((0, K.full+1), np.int64); label = []
    def place(i, l):
        nonlocal best, count
        if (i, l) not in node: node[i, l] = len(who); who.append(F.at[i]); lev.append(l); best = np.vstack((best, np.full(K.full+1, BIG))); count = np.vstack((count, np.zeros(K.full+1, np.int64))); label.append([None]*(K.full+1))
        return node[i, l]
    def keep(x):
        k = place(x.id, x.level); new = False
        for m in K.sub[x.mask]:
            if x.cost[0] < best[k, m] or x.cost[0] == best[k, m] and (x.n, -x.cost[1], -x.cost[2]) > (count[k, m], -label[k][m].cost[1], -label[k][m].cost[2]): new |= x.cost[0] < best[k, m]; best[k, m] = x.cost[0]; count[k, m] = x.n; label[k][m] = x
        if train and not x.trained:
            for y in K.trained(x, train): new |= keep(y)
        return new
    for i, l, sk in held:
        if i not in skip: sk = tuple(q for q in sk if q); keep(Have(i, l, sk, K.mask(sk), (0, 0, 0), 'held', used=1 << order.index(i) if i in odd else 0))
    for i, (l, sk, y) in book.items():
        if i not in mine: sk = tuple(q for q in sk if q); keep(Have(i, l, sk, K.mask(sk), (0, 0, y), 'book'))
    if (target, book.get(target, (0,))[0]) in node and target not in mine and label[node[target, book[target][0]]][K.full]: return Plan(label[node[target, book[target][0]]][K.full], [], [], 0, fee)
    usable = np.array([i not in mine and R.p[i]['level'] <= max_level and i not in R.unavailable for i in F.ids]+[False]); parts = [(S, p) for S in range(K.full+1) for p in partitions(S)]
    for i in F.ids: place(i, R.p[i]['level'])
    home = np.array([node[i, R.p[i]['level']] for i in F.ids]+[0]); known = {}; most_size = K.on+np.minimum(8-K.on, max(K.slots[:25]))
    def result(k):
        """what node k makes with every two others (kept, because the same fusions come back for every set of skills)"""
        if k not in known or len(known[k]) != len(who): n = len(who); x, y = (v.ravel() for v in np.indices((n, n))); known[k] = F.fuse3(np.full(n*n, A[k]), A[x], A[y], np.full(n*n, L[k]), L[x], L[y]).reshape(n, n).astype(np.uint8)
        return known[k]
    def visit(S, p, rnd, aim):
        """every combination that shares out the skills S as in p and takes rnd fusions in total. aim: only the wanted persona counts"""
        full = S | K.omask; fits = usable & (S & ~K.inh == 0) & (S & K.omask == 0)
        if aim: fits &= np.arange(F.none+1) == goal
        else: now = best[home, full]; fits &= (now > rnd) | (now == rnd) & (count[home, full] < most_size)
        if not fits.any(): return
        for w in (2, 3):
            if len(p) > w: continue
            sets = tuple(sorted(list(p)+[0]*(w-len(p)), reverse=True))
            for cc in itertools.product(*[costs[m] for m in sets]):
                if sum(cc) != rnd-1 or any(sets[d] == sets[d+1] and cc[d] > cc[d+1] for d in range(w-1)): continue  # each combination once
                N = [at[m, v] for m, v in zip(sets, cc)]; g = []
                if w == 2: r = pairs[N[0][:, None], N[1]]; h = np.nonzero(fits[r]); g = [N[0][h[0]], N[1][h[1]]]; r = r[h]
                else:
                    d0 = min(range(3), key=lambda d: len(N[d])); d1, d2 = [d for d in range(3) if d != d0]; got = []
                    for k in N[d0]:
                        if cancelled(): return
                        q = result(int(k))[N[d1][:, None], N[d2]]; h = np.nonzero(fits[q])
                        if len(h[0]): got.append((np.full(len(h[0]), k), N[d1][h[0]], N[d2][h[1]], q[h]))
                    if not got: continue
                    v = [np.concatenate(x) for x in zip(*got)]; g = [None]*3; g[d0], g[d1], g[d2] = v[:3]; r = v[3].astype(np.int64)
                okay = np.ones(len(r), bool)
                for d in range(w-1):
                    if sets[d] == sets[d+1] and cc[d] == cc[d+1]: okay &= g[d] < g[d+1]
                tot = sum(count[v, m] for v, m in zip(g, sets)); size = K.on[r]+np.minimum(8-K.on[r], K.slots[tot]); okay &= K.pop[S] <= size-K.on[r]
                if not aim: k = home[r]; okay &= (best[k, full[r]] > rnd) | (size > count[k, full[r]])
                j = np.nonzero(okay)[0]
                if not len(j): continue
                j = j[np.lexsort((-size[j], r[j]))]; q = r[j]; first = np.concatenate(([True], q[1:] != q[:-1])); run = np.arange(len(q))-np.maximum.accumulate(np.where(first, np.arange(len(q)), 0))
                for x in j[run < (200 if aim else 2)]:
                    t = [label[int(g[d][x])][sets[d]] for d in range(w)]; u = [y.used for y in t if y.used]
                    if sum(u) == int(np.bitwise_or.reduce(u or [0])): yield from K.child(int(r[x]), t, fee)
    for rnd in range(1, 40):  # round n makes everything that takes n fusions in total
        A = np.array(who); L = np.array(lev); at = {}; x, y = (v.ravel() for v in np.indices((len(who), len(who)))); pairs = F.fuse2(A[x], A[y]).reshape(len(who), len(who))
        for m in range(K.full+1):
            for v in np.unique(best[:, m]):
                if v < rnd: at[m, int(v)] = np.nonzero(best[:, m] == v)[0]
        costs = [sorted(v for m2, v in at if m2 == m) for m in range(K.full+1)]; S = K.full & ~int(K.omask[goal])
        ends = [x for p in partitions(S) for x in visit(S, p, rnd, True) if x.id == target and x.mask == K.full]
        for x in sorted(ends, key=lambda x: x.cost):
            q = replay(x, mine, book, (), fee)
            if q: return q
        ends = []; new = [x for S, p in parts for x in visit(S, p, rnd, False)]
        if cancelled(): return None
        for x in new: keep(x)
        for s in big:
            q = [[label[k][m] for (i, _), k in node.items() if i == p for m in range(K.full+1) if best[k, m] < rnd] for p in s['ingredients']]
            if any(not v for v in q): continue
            sets = [((), 0, 0, 0)]; use = int(K.inh[F.at[s['result']]])
            for v in q:
                new = sorted([(ps+(z,), m | z.mask & use, n+z.n, c+z.cost[0]) for ps, m, n, c in sets for z in {id(z): z for z in v}.values() if c+z.cost[0] < rnd], key=lambda t: t[3]); sets = []; top = {}
                for t in new:
                    if all(top.get(m, -1) < t[2] for m in (t[1],)) and not any(M & t[1] == t[1] and v2 >= t[2] for M, v2 in top.items()): sets.append(t); top[t[1]] = t[2]
            for t in sets:
                u = [x.used for x in t[0] if x.used]
                if len(t[0]) == len(s['ingredients']) and t[3]+1 == rnd and sum(u) == int(np.bitwise_or.reduce(u or [0])):
                    for x in K.child(F.at[s['result']], t[0], fee):
                        if x.id == target and x.mask == K.full: ends.append(x)
                        keep(x)
        if stats is not None: stats['looked'] = int((best < BIG).sum()); stats['depth'] = rnd
        for x in sorted(ends, key=lambda x: x.cost):
            q = replay(x, mine, book, (), fee)
            if q: return q
        if rnd > 3*int(best[best < BIG].max()): return None  # nothing left that could be combined
    return None
