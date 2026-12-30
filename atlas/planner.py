"""Finds fusion chains. Roster mode: every persona is used up once. Compendium mode: owned personas can be bought again."""
import heapq, itertools
class Step:
    """one fusion: parts are Steps (made earlier) or (id, level) tuples (owned)"""
    __slots__ = ('result', 'parts', 'special', 'sequence', 'again')  # again: held personas that are made anew on the way (bits)
    def __init__(s, result, parts, special=False): s.result, s.parts, s.special, s.sequence, s.again = result, parts, special, None, 0
    def order(s):
        """fusions in the order to do them (schedule() sets a safe one for roster plans)"""
        if s.sequence: return s.sequence
        out = []
        for p in s.parts:
            if isinstance(p, Step): out += p.order()
        return out + [s]
    def used(s): return [q for p in s.parts for q in (p.used() if isinstance(p, Step) else [p])]
def pid(x): return x.result if isinstance(x, Step) else x[0]
def schedule(plan, roster):
    """An order in which you never make a persona you are still holding (the game forbids that), or None."""
    steps = plan.order(); dead = set()
    def go(done, hand):
        if len(done) == len(steps): return []
        if done in dead: return None
        for k, s in enumerate(steps):
            if k in done or any(isinstance(p, Step) and not any(p is steps[j] for j in done) for p in s.parts): continue
            h = list(hand)
            for p in s.parts: h.remove(pid(p))
            if s.result in h: continue
            r = go(done | {k}, tuple(h+[s.result]))
            if r is not None: return [s]+r
        dead.add(done); return None
    return go(frozenset(), tuple(i for i, _ in roster))
def plan_roster(rules, roster, target, max_level=99, max_used=7, recipe_ok=lambda s: True, limit=5, cancelled=lambda: False, fee=lambda i: 0):
    """roster: list of (id, current level). Returns up to `limit` plans using the fewest personas (= fewest fusions).
    fee(id): yen for making a persona above Joker's level. target None: every persona that can be made -> its plan."""
    if rules.TRIPLE: return plan_triple(rules, roster, target, max_level, max_used, recipe_ok, limit, cancelled, fee)
    n = len(roster); R = rules; lv = {i: p['level'] for i, p in R.p.items()}; full = (1 << n)-1; own = [i for i, _ in roster]
    reach = {1 << k: {roster[k][0]: [roster[k]]} for k in range(n)}; place = {i: 1 << k for k, i in enumerate(own)}; memo = {}; found = []; seen = set(); every = {}
    big = [s for s in R.special if len(s['ingredients']) > 2 and s['result'] not in R.unavailable and recipe_ok(s)]
    pair_bad = {frozenset(s['ingredients']) for s in R.special if len(s['ingredients']) == 2 and not recipe_ok(s)}
    def mix(a, b):
        A, B = pid(a), pid(b)
        if A == B: return None
        la = lv[A] if isinstance(a, Step) else a[1]; lb = lv[B] if isinstance(b, Step) else b[1]; key = (A, B, la, lb)
        if key not in memo: memo[key] = None if frozenset((A, B)) in pair_bad else R.fuse(A, B, la, lb)
        return memo[key]
    def note(plan):
        k = tuple(sorted((x.result, tuple(sorted(pid(p) for p in x.parts))) for x in plan.order()))
        if k in seen: return
        q = schedule(plan, roster)  # the same list of fusions can work with your own Clotho and fail with a newly made one
        if q: seen.add(k); plan.sequence = q; found.append(plan)
    def cover(need, mask):  # split mask into groups that make each needed ingredient
        if not need: return [[]] if not mask else []
        out = []; sub = mask
        while sub and len(out) < 12:
            for got in reach.get(sub, {}).get(need[0], ()): out += [[got]+rest for rest in cover(need[1:], mask ^ sub)]
            sub = (sub-1) & mask
        return out
    def add(here, mask, x):
        """keep this way, unless a known one does the same and makes no other held persona anew"""
        x.again = place.get(x.result, 0)
        for p in x.parts:
            if isinstance(p, Step): x.again |= p.again
        L = here.setdefault(x.result, [])
        if any(not y.again & ~x.again for y in L) or x.again & mask and schedule(x, [roster[k] for k in range(n) if mask >> k & 1]) is None: return
        L[:] = [y for y in L if x.again & ~y.again]+[x]
    for size in range(2, min(n, max_used)+1):
        for combo in itertools.combinations(range(n), size):
            if cancelled(): return []
            mask = sum(1 << k for k in combo); here = {}; low = mask & -mask; rest = mask ^ low; sub = rest
            while True:  # every split of the group in two; the lowest one always goes left
                left = low | (rest ^ sub); right = sub
                if right:
                    for a in (x for L in reach.get(left, {}).values() for x in L):
                        for b in (x for L in reach.get(right, {}).values() for x in L):
                            r = mix(a, b)
                            if r is None or lv[r] > max_level: continue  # r may still be in hand; schedule() finds a possible order
                            if r == target: note(Step(r, (a, b)))
                            if not here.get(r) or r in place or here[r][0].again: add(here, mask, Step(r, (a, b)))
                if not sub: break
                sub = (sub-1) & rest
            for s in big:
                r = s['result']
                if size >= len(s['ingredients']) and lv[r] <= max_level:
                    for c in cover(s['ingredients'], mask):
                        if r == target: note(Step(r, tuple(c), True))
                        add(here, mask, Step(r, tuple(c), True))
            reach[mask] = here
            if target is None:
                for r, L in here.items():
                    if r in own: continue
                    for x in L:
                        if r not in every or len(every[r].order()) > len(x.order()):
                            q = schedule(x, roster)
                            if q: x.sequence = q; every[r] = x
        if found: break
    if target is None: return every
    found.sort(key=lambda p: (len(p.order()), sum(fee(x.result) for x in p.order()), sum(l for _, l in p.used()))); return found[:limit]
def plan_triple(R, roster, target, max_level, max_used, recipe_ok, limit, cancelled, fee):
    """held personas only, for games with three-persona fusion"""
    from . import triple
    recipes = {frozenset(s['ingredients']) for s in R.special}; done = {}
    def step(x):
        if x.how == 'held': return (x.id, x.level)
        if id(x) not in done: done[id(x)] = Step(x.id, tuple(map(step, x.parts)), frozenset(p.id for p in x.parts) in recipes)
        return done[id(x)]
    def turn(p): q = step(p.goal); q.sequence = [step(x) for x in p.steps]; return q
    held = [(i, l, ()) for i, l in roster]; every = {}
    if target is None: triple.plan_held(R, held, None, (), max_level, max_used, 0, recipe_ok, fee, cancelled, every=every); return {i: turn(p) for i, p in every.items()}
    return [turn(p) for p in triple.plan_held(R, held, target, (), max_level, max_used, 0, recipe_ok, fee, cancelled, limit)]
def over(yen): return ' Special Treatment fee: %s yen.' % format(yen, ',') if yen else ''
class Todo:
    """one line of a compendium plan: parts are (id, how, level, yen), how = 'yours', 'made' or 'buy'"""
    __slots__ = ('result', 'parts', 'special')
    def __init__(s, result, parts, special): s.result, s.parts, s.special = result, parts, special
class BookPlan:
    def __init__(s, todo, room, fees): s.todo, s.room, s.fees = todo, room, fees; s.summons = sum(p[3] for t in todo for p in t.parts); s.yen = s.summons+fees
def plan_compendium(rules, held, book, target, max_level=99, recipe_ok=lambda s: True, cheapest=False, discount=0, fee=lambda i: 0, buy_level=99, free=()):
    """held: list of (id, level), each there once. book: id -> (level, yen), can be bought again and again.
    What you make counts as registered, so it is made once and bought after that. Goal: fewest fusions, or lowest cost.
    free: ids whose first summon costs nothing (DLC). Personas above buy_level are never summoned. target None: every persona that can be made -> its plan."""
    R = rules; lv = {i: p['level'] for i, p in R.p.items()}; hand0 = dict(held)
    bad = {frozenset(s['ingredients']) for s in R.special if len(s['ingredients']) == 2 and not recipe_ok(s)}
    big = [s for s in R.special if len(s['ingredients']) > 2 and s['result'] not in R.unavailable and recipe_ok(s)]
    key = (lambda f, y: (y, f)) if cheapest else (lambda f, y: (f, y)); F = None
    if R.TRIPLE:
        import numpy as np; from . import triple
        F = triple.Fuser(R); n = len(F.ids); second, first = np.tril_indices(n, -1); shift = 12 if cheapest else 40  # pairs of finished personas, oldest first
    def search(src, avoid, save):
        """save: personas kept back for special recipes"""
        best = {}; via = {}; heap = []; closed = []; shut = set()
        def offer(r, parts, special):
            if r in shut or r in avoid or r in src or lv[r] > max_level: return
            c = tuple(map(sum, zip(key(1, fee(r)), *(best[p] for p in parts))))
            if r not in best or c < best[r]: best[r] = c; via[r] = (parts, special); heapq.heappush(heap, (c, r))
        for i, (l, y) in src.items(): best[i] = key(0, y); heapq.heappush(heap, (best[i], i))
        if F: ci, cl, cc = (np.zeros(n+1, np.int64) for _ in range(3))
        while heap:
            c, x = heapq.heappop(heap)
            if x in shut: continue
            shut.add(x)
            if x == target: return via
            for y in closed if x not in save else ():
                if frozenset((x, y)) in bad: continue
                r = R.fuse(x, y, src[x][0] if x in src else None, src[y][0] if y in src else None)
                if r: offer(r, (x, y), False)
            if F and x not in save:
                m = len(closed); one = F.at[x]; level = src[x][0] if x in src else lv[x]; j, q = first[:m*(m-1)//2], second[:m*(m-1)//2]
                if m > 1:
                    a, b = ci[j], ci[q]; r = F.fuse3(np.full(len(a), one), a, b, np.full(len(a), level), cl[j], cl[q]); cost = cc[j]+cc[q]; o = np.nonzero(r != F.none)[0]; o = o[np.argsort(cost[o], kind='stable')]; ids, where = np.unique(r[o], return_index=True)
                    for i, w in zip(ids.tolist(), o[where].tolist()): offer(F.ids[i], (x, F.ids[a[w]], F.ids[b[w]]), False)
                ci[m], cl[m], cc[m] = one, level, (c[0] << shift)+c[1]
            if x not in save: closed.append(x)
            for s in big:
                if x in s['ingredients'] and all(p in shut for p in s['ingredients']): offer(s['result'], tuple(s['ingredients']), True)
        return via if target is None else None
    def carry_out(via, src, goal):
        """do it for real: use what is in hand, buy the rest, and check every fusion with the true levels"""
        hand = dict(hand0); mine = set(hand0); gift = set(free); made = set(); todo = []; room = 0
        def make(x):
            nonlocal room
            parts, special = via[x]
            for p in parts:
                if p not in src and p not in made: make(p)
            row = []
            for p in parts:
                if p not in hand and p in made and lv[p] > buy_level: make(p)  # cannot be summoned back: make it again
                if p in hand: row.append((p, 'yours' if p in mine else 'made', hand[p], 0))
                else:
                    l, y = book.get(p) or ((lv[p], R.fresh_price(p, discount)) if p in made else (None, 0))
                    if l is None: return fail()
                    if p in gift: y = 0; gift.discard(p)
                    row.append((p, 'buy', l, y)); hand[p] = l
                room = max(room, len(hand)-len(hand0))
            if not special and (R.fuse if len(parts) == 2 else R.fuse3)(*parts, *(q[2] for q in row)) != x: return fail()
            for p in parts: del hand[p]; mine.discard(p)
            if x in hand: return fail()
            hand[x] = lv[x]; made.add(x); todo.append(Todo(x, row, special))
        def fail(): raise ValueError
        try: make(goal)
        except (ValueError, RecursionError): return None
        return BookPlan(todo, room, sum(fee(t.result) for t in todo))
    src = {i: (v[0], 0 if i in free else v[1]) for i, v in book.items() if v[0] <= buy_level or i in hand0}; src.update({i: (l, 0) for i, l in hand0.items()})
    odd = {i for i, l in hand0.items() if i not in book or book[i][0] != l}  # one copy only, or bought at another level
    every = {}
    keep = [set(q['ingredients']) & odd for q in big if q['result'] not in hand0 and set(q['ingredients']) & odd]; tries = [(set(), set()), (odd, set())]
    for k in keep: tries += [t for t in ((set(), k), (odd-k, k)) if t not in tries]
    for turn, (drop, save) in enumerate(tries if odd else tries[:1]):
        only = {q['result'] for q in big if set(q['ingredients']) & odd == save} if turn > 1 else None  # the extra tries are for these recipes
        if only is not None and (target not in only if target is not None else all(every.get(r) or r in src for r in only)): continue
        s = {i: v for i, v in src.items() if i not in drop}; s.pop(target, None); via = search(s, set(hand0) | drop, save)
        if target is None:
            for r in via or ():
                if (only is None or r in only) and every.get(r) is None: every[r] = carry_out(via, s, r)
            continue
        p = carry_out(via, s, target) if via else None
        if p: return p
    every = {r: p for r, p in every.items() if p}
    return every if target is None else None
def explain_book(rules, plan, fee=lambda i: 0):
    L = []; made = {}
    say = {'yours': lambda p: ' (yours, level %d)' % p[2], 'made': lambda p: ' from step %d' % made[p[0]], 'buy': lambda p: ' (summon, level %d, %s)' % (p[2], ('about ' if p[0] in made else '') + format(p[3], ',') + ' yen' if p[3] else 'free the first time')}
    for k, t in enumerate(plan.todo, 1):
        w = [rules.name(p[0]) + say[p[1]](p) for p in t.parts]; made[t.result] = k
        L.append('%d. %s %s to make %s.' % (k, 'Special recipe: fuse' if t.special else 'Fuse', ', '.join(w[:-1]) + ' and ' + w[-1], rules.describe(t.result)) + over(fee(t.result)))
    return L
def explain(rules, plan, fee=lambda i: 0):
    """plain text steps for a screen reader"""
    L = []; made = {}
    for k, s in enumerate(plan.order(), 1):
        w = [rules.name(pid(p)) + (' from step %d' % made[id(p)] if isinstance(p, Step) else ' (yours, level %d)' % p[1]) for p in s.parts]
        L.append('%d. %s %s to make %s.' % (k, 'Special recipe: fuse' if s.special else 'Fuse', ', '.join(w[:-1]) + ' and ' + w[-1], rules.describe(s.result)) + over(fee(s.result))); made[id(s)] = k
    return L
