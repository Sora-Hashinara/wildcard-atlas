"""Plans a persona WITH chosen skills. Instead of every chain, it remembers the best way to each (persona, wanted skills it carries)."""
import itertools
import numpy as np
class Have:
    """one persona on the way: how = 'held', 'book' (summon) or 'fuse'. trained: levels to gain before it is used"""
    __slots__ = ('id', 'level', 'skills', 'mask', 'n', 'cost', 'how', 'parts', 'picked', 'trained', 'used', 'again')
    def __init__(s, id, level, skills, mask, cost, how, parts=(), picked=(), trained=0, used=0): s.again, s.used, s.id, s.level, s.skills, s.mask, s.n, s.cost, s.how, s.parts, s.picked, s.trained = 0, used, id, level, skills, mask, len(skills), cost, how, parts, picked, trained
class Plan:
    """steps: the fusions in order. rows: for each step, (part, 'yours' | 'made' | 'summon', yen) for its ingredients. room: extra persona slots needed"""
    def __init__(s, goal, steps, rows, room, fee): s.goal, s.steps, s.rows, s.room = goal, steps, rows, room; s.fusions = len(steps); s.summons = sum(y for r in rows for _, _, y in r); s.fees = sum(fee(x.id) for x in steps); s.yen = s.summons+s.fees
def most(rules, target):
    """the most skills that can be passed to this persona by fusion, with full ingredients (a pair, or its special recipe)"""
    n = max([2]+[len(q['ingredients']) for q in rules.special if q['result'] == target]); return min(8-len(rules.p[target]['skills']), rules.slots_for(8*n))
def why_not(rules, target, wanted):
    """skills that can never end up on this persona by fusion alone, and how it could learn them: [(skill, level or None)]"""
    p = rules.p[target]; learn = {s: p['level']+w for w, s in p['learns']}
    return [(s, learn.get(s)) for s in wanted if s not in p['skills'] and not rules.can_inherit(target, s)]
def replay(goal, held, book, free=(), fee=lambda i: 0):
    """order the fusions so no persona is made or summoned while you hold it; None if that fails"""
    def forks(x): q = [p for p in x.parts if p.how == 'fuse']; return (len(q) > 1)+sum(map(forks, q))
    for flips in range(1 << min(6, forks(goal))):  # which half goes first at each fork
        turn = [0]; hand = set(held); own = set(held); gift = set(free); steps = []; rows = []; room = 0
        def make(x):
            nonlocal room
            q = sorted((p for p in x.parts if p.how == 'fuse'), key=lambda p: -p.cost[0])
            if len(q) > 1:
                if flips >> turn[0] & 1: q.reverse()
                turn[0] += 1
            for p in q:
                if not make(p): return False
            row = []
            for p in x.parts:
                if p.how == 'fuse': row.append((p, 'made', 0)); continue
                if p.how == 'held' and p.id in own: own.discard(p.id); row.append((p, 'yours', 0)); continue
                if p.id in hand or p.id not in book or p.how == 'held' and p.used: return False
                y = 0 if p.id in gift else book[p.id][2]; gift.discard(p.id); hand.add(p.id); room = max(room, len(hand)-len(held)); row.append((p, 'summon', y))
            for p in x.parts: hand.discard(p.id)
            if x.id in hand: return False
            hand.add(x.id); room = max(room, len(hand)-len(held)); steps.append(x); rows.append(row); return True
        if make(goal): return Plan(goal, steps, rows, room, fee)
    return None
def distances(R, ids, target, pair):
    """at least how many more fusions each persona is away from the target (partners taken for granted)"""
    before = {i: set() for i in R.p}; arc = {}
    for i in R.p: arc.setdefault(R.p[i]['arcana'], []).append(i)
    for a, b in itertools.combinations(ids, 2):
        if R.is_treasure(a) != R.is_treasure(b):  # the result depends on levels: allow the whole arcana
            m = b if R.is_treasure(a) else a
            for r in arc[R.p[m]['arcana']]: before[r].update((a, b))
        r = pair(a, b)
        if r: before[r].update((a, b))
    for s in R.special: before[s['result']].update(s['ingredients'])
    far = {target: 0}; line = [target]
    for i in line:
        for j in before[i]:
            if j not in far: far[j] = far[i]+1; line.append(j)
    return far
def plan(rules, held, book, target, wanted, max_level=99, train=0, recipe_ok=lambda s: True, fee=lambda i: 0, cancelled=lambda: False, stats=None, free=()):
    """Personas in hand and the compendium; see search(). First with everything, then without held personas that cannot be bought back as they are."""
    if len(set(wanted)-set(rules.p[target]['skills'])) > most(rules, target)+(len([1 for w, _ in rules.p[target]['learns'] if 0 < w <= train])): return None
    same = lambda i, l, sk: i in book and book[i][0] == l and set(filter(None, book[i][1])) == set(filter(None, sk)); odd = {i for i, l, sk in held if not same(i, l, sk)}
    q = search(rules, held, book, target, wanted, max_level, train, recipe_ok, fee, cancelled, stats, free, odd, ())
    return q if q or not odd or cancelled() else search(rules, held, book, target, wanted, max_level, train, recipe_ok, fee, cancelled, stats, free, odd, odd)
def search(rules, held, book, target, wanted, max_level, train, recipe_ok, fee, cancelled, stats, free, odd, skip):
    """held: [(id, level, skills)], each there once. book: id -> (level, skills, yen). wanted: at most 8 skill ids.
    Fewest fusions. train: levels a persona may be raised to learn a wanted skill (0 = no training). odd: held personas that exist once. skip: leave these in hand. Returns Plan or None."""
    R = rules; W = tuple(dict.fromkeys(wanted)); K = len(W); bit = {s: 1 << k for k, s in enumerate(W)}; full = (1 << K)-1; ids = sorted(R.p); at = {i: k for k, i in enumerate(ids)}; lv = {i: p['level'] for i, p in R.p.items()}
    if K > 8: return None
    can = {i: {s for s in range(1, len(R.data['skill_rank'])) if R.can_inherit(i, s)} for i in ids}; mask = lambda sk: sum(bit[s] for s in set(sk) if s in bit); own = {i: tuple(R.p[i]['skills']) for i in ids}
    inh = np.array([mask(can[i]) for i in ids]+[0], np.int64); omask = np.array([mask(own[i]) for i in ids]+[0], np.int64); on = np.array([len(own[i]) for i in ids]+[0], np.int64); slots = np.array([R.slots_for(n) for n in range(130)], np.int64)
    if train == 0 and full & ~int(inh[at[target]] | omask[at[target]]): return None
    late = {i: [(p['level']+w, s) for w, s in p['learns'] if w] for i, p in R.p.items()}; mine = {i for i, _, _ in held}
    bad = {frozenset(s['ingredients']) for s in R.special if len(s['ingredients']) == 2 and not recipe_ok(s)}
    big = [s for s in R.special if len(s['ingredients']) > 2 and s['result'] not in R.unavailable and recipe_ok(s) and s['result'] not in mine and lv[s['result']] <= max_level]; needs = {}
    for s in big:
        for i in s['ingredients']: needs.setdefault(i, []).append(s)
    def pair(a, b, la=None, lb=None):
        if a == b or frozenset((a, b)) in bad: return None
        r = R.fuse(a, b, la, lb); return r if r and r not in mine and lv[r] <= max_level else None
    far = distances(R, ids, target, pair); none = len(ids)  # index of "no result"
    # results by kind; a kind is (persona, level), because Treasure Demons look at the partner's level
    kinds = {}; grid = np.full((64, 64), none, np.int64); dist = np.array([far.get(i, 99) for i in ids]+[99], np.int64)
    def kind(i, l):
        nonlocal grid
        k = kinds.get((i, l))
        if k is None:
            k = kinds[i, l] = len(kinds)
            if k >= len(grid): n = np.full((2*k, 2*k), none, np.int64); n[:k, :k] = grid[:k, :k]; grid = n
            for (j, m), q in kinds.items():
                r = pair(i, j, l, m)
                if r: grid[k, q] = grid[q, k] = at[r]
        return k
    # best[persona, mask, total skills] = fewest fusions of anything at least as good
    best = np.full((none+1, 1 << K, 9), 99, np.int16); sub = [np.array([m for m in range(1 << K) if m & ~M == 0]) for M in range(1 << K)]; bucket = {}; tick = itertools.count()
    def push(x, yen_order=0):
        if x.id not in far: return
        i = at[x.id]; g = x.cost[0]
        if not (x.id == target and x.mask == full):
            if best[i, x.mask, x.n] <= g: return
            b = best[i, sub[x.mask], :x.n+1]; best[i, sub[x.mask], :x.n+1] = np.minimum(b, g)
        bucket.setdefault((g+far[x.id], g), []).append(x)
        for top in sorted({l for l, s in late[x.id] if s in bit and x.level < l <= min(99, x.level+train-x.trained)}) if train else ():
            new = [s for l, s in late[x.id] if x.level < l <= top and s not in x.skills]; keep = [s for s in x.skills if s in bit]+[s for s in new if s in bit]; sk = tuple((keep+[s for s in list(x.skills)+new if s not in keep])[:8]); m = mask(sk)
            if m & ~x.mask: push(Have(x.id, top, sk, m, (g, x.cost[1]+top-x.level, x.cost[2]), x.how, x.parts, x.picked, x.trained+top-x.level, x.used))
    def child(r, parts):
        """every worthwhile choice of skills for this fusion"""
        c = (1+sum(p.cost[0] for p in parts), sum(p.cost[1] for p in parts), sum(p.cost[2] for p in parts)+fee(r)); O = own[r]; pool = can[r]
        seen = list(dict.fromkeys(s for p in parts for s in p.skills if s in pool and s not in O)); k = min(8-len(O), int(slots[sum(p.n for p in parts)]), len(seen)); good = [s for s in seen if s in bit]; rest = [s for s in seen if s not in bit]
        i = at[r]; base = int(omask[i]); n = len(O)+k; aim = r == target; view = best[i]
        for g in (good,) if len(good) <= k else itertools.combinations(good, k):
            m = base
            for s in g: m |= bit[s]
            if view[m, n] <= c[0] and not (aim and m == full): continue  # something as good is known
            pick = tuple(g)+tuple(rest[:k-len(g)]); sk = O+pick; push(Have(r, lv[r], sk, m, c, 'fuse', parts, pick, used=sum(p.used for p in parts)))
    order = [i for i, _, _ in held]
    for i, l, sk in held: sk = tuple(s for s in sk if s); i in skip or push(Have(i, l, sk, mask(sk), (0, 0, 0), 'held', used=1 << order.index(i) if i in odd else 0))
    for i, (l, sk, y) in book.items():
        if i not in mine: sk = tuple(s for s in sk if s); push(Have(i, l, sk, mask(sk), (0, 0, 0 if i in free else y), 'book'))
    done = []; DK, DM, DN, DG, DU = (np.zeros(1024, np.int64) for _ in range(5)); spots = {i: [] for i in ids}; tries = 0; tried = {}; goalk = at[target]
    while bucket:
        key = min(bucket); batch = bucket.pop(key); g = key[1]
        for x in sorted((x for x in batch if x.id == target and x.mask == full), key=lambda x: x.cost):
            if x.how != 'fuse': return Plan(x, [], [], 0, fee)
            q = replay(x, mine, book, free, fee); tries += 1
            if q: return q
        if tries > 5000: return None
        fresh = [x for x in batch if not (x.id == target and x.mask == full) and not (best[at[x.id], [m for m in range(1 << K) if m & x.mask == x.mask], x.n:].min() < g)]
        fresh.sort(key=lambda x: x.cost); start = len(done)
        for x in fresh:
            if len(done) == len(DK): DK, DM, DN, DG, DU = (np.concatenate((v, np.zeros_like(v))) for v in (DK, DM, DN, DG, DU))
            n = len(done); DK[n], DM[n], DN[n], DG[n], DU[n] = kind(x.id, x.level), x.mask, x.n, g, x.used; done.append(x); spots[x.id].append(x)
        if stats is not None: stats['looked'] = len(done); stats['depth'] = key[0]
        N = len(done); step = max(1, 400000//max(N, 1))
        for lo in range(start, N, step):  # a block of new ones against everything so far
            if cancelled(): return None
            hi = min(N, lo+step); r = grid[DK[lo:hi, None], DK[None, :N]]; a, b = np.nonzero((r != none) & ((DU[lo:hi, None] & DU[None, :N]) == 0)); ok = b < a+lo; a, b = a[ok], b[ok]; r = r[a, b]; a = a+lo
            room = np.minimum(8-on[r], slots[DN[a]+DN[b]]); m = (DM[a] | DM[b]) & inh[r] & ~omask[r]; all_ = m | omask[r]; c = 1+DG[a]+DG[b]; goal = (r == goalk) & (all_ == full)
            ok = (dist[r] < 99) & ((best[r, all_, on[r]+room] > c) | goal); a, b, r, room, m, c, goal = a[ok], b[ok], r[ok], room[ok], m[ok], c[ok], goal[ok]
            if not len(a): continue
            code = ((r*256+m)*9+room)*64+np.minimum(c, 63); order = np.argsort(code, kind='stable'); code = code[order]; first = np.concatenate(([True], code[1:] != code[:-1])); run = np.arange(len(code))-np.maximum.accumulate(np.where(first, np.arange(len(code)), 0))
            pick = run < 3; line = order[pick]
            for q, o in zip(code[pick].tolist(), line.tolist()):  # a few examples of each kind of outcome in the whole search
                if tried.get(q, 0) >= (40 if goal[o] else 3): continue
                tried[q] = tried.get(q, 0)+1; child(ids[r[o]], (done[a[o]], done[b[o]]))
        for r in {s['result']: s for x in done[start:N] for s in needs.get(x.id, ()) if s['result'] in far}.values():
            if cancelled(): return None
            if any(not spots[p] for p in r['ingredients']): continue
            use = int(inh[at[r['result']]]); sets = [((), 0, 0, 0)]
            for p in r['ingredients']:  # join the ingredients one by one, keeping only combinations worth having
                new = [(ps+(z,), m | z.mask & use, n+z.n, c+z.cost[0]) for ps, m, n, c in sets for z in spots[p]]; new.sort(key=lambda t: t[3]); sets = []; top = np.full(1 << K, -1)
                for t in new:
                    if top[t[1]] < t[2]: sets.append(t); q = sub[t[1]]; top[q] = np.maximum(top[q], t[2])
            for t in sets:
                u = [p.used for p in t[0] if p.used]
                if sum(u) == int(np.bitwise_or.reduce(u or [0])): child(r['result'], t[0])
    return None
def plan_held(rules, held, target, wanted, max_level=99, max_used=6, train=0, recipe_ok=lambda s: True, fee=lambda i: 0, cancelled=lambda: False):
    """only the personas in hand, each used once: tries every group of them, smallest first"""
    R = rules; bit = {s: 1 << k for k, s in enumerate(dict.fromkeys(wanted))}; full = (1 << len(bit))-1; mask = lambda sk: sum(bit[s] for s in set(sk) if s in bit); lv = {i: p['level'] for i, p in R.p.items()}; n = len(held); can = {}; memo = {}
    if len(set(wanted)-set(R.p[target]['skills'])) > most(R, target)+len([1 for w, _ in R.p[target]['learns'] if 0 < w <= train]): return None
    bad = {frozenset(s['ingredients']) for s in R.special if len(s['ingredients']) == 2 and not recipe_ok(s)}; big = [s for s in R.special if len(s['ingredients']) > 2 and s['result'] not in R.unavailable and recipe_ok(s) and lv[s['result']] <= max_level]
    reach = {}; ids = [i for i, _, _ in held]; place = {i: 1 << k for k, i in enumerate(ids)}
    def put(box, x):
        if x.how == 'fuse': x.again = place.get(x.id, 0)
        for p in x.parts: x.again |= p.again  # held personas that are made anew on the way
        L = box.setdefault(x.id, [])
        if any(y.mask & x.mask == x.mask and y.n >= x.n and y.cost[0] <= x.cost[0] and not y.again & ~x.again for y in L) and x.mask != full: return
        if x.again & x.used and replay(x, {i for i in ids if place[i] & x.used}, {}) is None: return
        L[:] = [y for y in L if y.mask == full or not (x.mask & y.mask == y.mask and x.n >= y.n and x.cost[0] <= y.cost[0] and not x.again & ~y.again)]+[x]
        late = [(R.p[x.id]['level']+w, s) for w, s in R.p[x.id]['learns'] if w]
        for top in sorted({l for l, s in late if s in bit and x.level < l <= min(99, x.level+train-x.trained)}):
            new = [s for l, s in late if x.level < l <= top and s not in x.skills]; keep = [s for s in list(x.skills)+new if s in bit]; sk = tuple((keep+[s for s in list(x.skills)+new if s not in keep])[:8]); m = mask(sk)
            if m & ~x.mask: put(box, Have(x.id, top, sk, m, (x.cost[0], x.cost[1]+top-x.level, 0), x.how, x.parts, x.picked, x.trained+top-x.level, x.used))
    def child(box, r, parts):
        if r not in can: can[r] = {s for s in range(1, len(R.data['skill_rank'])) if R.can_inherit(r, s)}
        O = tuple(R.p[r]['skills']); seen = list(dict.fromkeys(s for p in parts for s in p.skills if s in can[r] and s not in O)); k = min(8-len(O), R.slots_for(sum(p.n for p in parts)), len(seen)); good = [s for s in seen if s in bit]; rest = [s for s in seen if s not in bit]; c = (1+sum(p.cost[0] for p in parts), sum(p.cost[1] for p in parts), 0)
        for g in (good,) if len(good) <= k else itertools.combinations(good, k): pick = tuple(g)+tuple(rest[:k-len(g)]); put(box, Have(r, lv[r], O+pick, mask(O+pick), c, 'fuse', parts, pick, used=sum(p.used for p in parts)))
    def cover(need, m):
        """groups that make each needed ingredient; a few choices each"""
        if not need: return [()] if not m else []
        out = []; q = m
        while q:
            for x in reach.get(q, {}).get(need[0], ()): out += [(x,)+t for t in cover(need[1:], m ^ q)]
            q = (q-1) & m
        return sorted(out, key=lambda t: -sum(bin(x.mask).count('1') for x in t))[:12]
    for k, (i, l, sk) in enumerate(held): sk = tuple(s for s in sk if s); reach[1 << k] = {}; put(reach[1 << k], Have(i, l, sk, mask(sk), (0, 0, 0), 'held', used=1 << k))
    for size in range(2, min(n, max_used)+1):
        ends = []
        for combo in itertools.combinations(range(n), size):
            if cancelled(): return None
            m = sum(1 << k for k in combo); box = {}; low = m & -m; rest = m ^ low; q = rest
            while True:
                A, B = low | (rest ^ q), q
                if B:
                    for a, L in reach.get(A, {}).items():
                        for b, M in reach.get(B, {}).items():
                            if a == b or frozenset((a, b)) in bad: continue
                            for x in L:
                                for y in M:
                                    key = (a, b, x.level, y.level)
                                    if key not in memo: memo[key] = R.fuse(*key)
                                    r = memo[key]
                                    if r and lv[r] <= max_level: child(box, r, (x, y))  # r may still be in hand here; replay() puts the steps in a possible order
                if not q: break
                q = (q-1) & rest
            for s in big:
                if size >= len(s['ingredients']):
                    for t in cover(s['ingredients'], m): child(box, s['result'], t)
            ends += [x for x in box.get(target, ()) if x.mask == full]; reach[m] = {i: [x for x in L if not (i == target and x.mask == full)] for i, L in box.items()}
        for x in sorted(ends, key=lambda x: (x.cost, sum(p.level for p in x.parts))):
            q = replay(x, set(ids), {}, (), fee)
            if q: return q
    return None
def explain(rules, plan, fee_text=lambda i: ''):
    """plain text steps for a screen reader"""
    L = []; made = {}; N = rules.skill
    for k, (x, row) in enumerate(zip(plan.steps, plan.rows), 1):
        w = []
        for p, how, y in row:
            t = rules.name(p.id)+(' (yours, level %d)' % (p.level-p.trained) if how == 'yours' else ' from step %d' % made[id(p)] if how == 'made' else ' (summon, level %d, %s)' % (p.level-p.trained, format(y, ',')+' yen' if y else 'free the first time'))
            w.append(t+(', first raised to level %d to learn %s' % (p.level, ', '.join(N(s) for s in p.skills if s not in rules.p[p.id]['skills'] and s in {q for l, q in rules.p[p.id]['learns'] if p.level-p.trained < rules.p[p.id]['level']+l <= p.level}) or 'its skill') if p.trained else ''))
        made[id(x)] = k; L.append('%d. %s %s and %s to make %s. %s%s' % (k, 'Special recipe: fuse' if set(p.id for p in x.parts) in [set(q['ingredients']) for q in rules.special] else 'Fuse', ', '.join(w[:-1]), w[-1], rules.describe(x.id), 'Pass on: %s.' % ', '.join(N(s) for s in x.picked) if x.picked else 'Nothing to pass on.', fee_text(x.id)))
    g = plan.goal
    if g.trained: L.append('Then raise %s to level %d.' % (rules.name(g.id), g.level))
    L.append('It ends with: %s.' % ', '.join(N(s) for s in g.skills)); return L
