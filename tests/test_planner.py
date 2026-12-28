"""Planner against brute force on small random rosters, plus known recipes. No game needed."""
import sys, os, random, time, itertools; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p5r import Rules; from atlas import planner as P
R = Rules(); N = {R.name(i): i for i in R.p}; lv = lambda i: R.p[i]['level']
def replay(roster, plan):
    """do the steps in order the way the game would; fails on anything impossible"""
    hand = [x for x in roster]; made = {}
    for s in plan.order():
        for p in s.parts: x = made[id(p)] if isinstance(p, P.Step) else p; hand.remove(x)
        got = P.pid(s); ids = [P.pid(p) for p in s.parts]
        if s.special: assert any(set(ids) == set(q['ingredients']) and q['result'] == got for q in R.special)
        else: l = [lv(P.pid(p)) if isinstance(p, P.Step) else p[1] for p in s.parts]; assert R.fuse(ids[0], ids[1], *l) == got
        assert got not in [h[0] for h in hand], 'already holding it'; made[id(s)] = (got, lv(got)); hand.append(made[id(s)])
def brute(roster):
    """every order of fusions: persona -> fewest personas used"""
    best = {}; seen = set(); big = [s for s in R.special if len(s['ingredients']) > 2]
    def go(h):
        k = tuple(sorted(h))
        if k in seen: return
        seen.add(k); held = {x[0] for x in h}; nxt = []
        for a, b in itertools.combinations(h, 2):
            r = R.fuse(a[0], b[0], a[1], b[1])
            if r: nxt.append((r, (a, b)))
        for s in big:
            if set(s['ingredients']) <= held: nxt.append((s['result'], tuple(x for x in h if x[0] in s['ingredients'])))
        for r, use in nxt:
            rest = [x for x in h if x not in use]
            if r in [x[0] for x in rest]: continue
            u = sum(x[2] for x in use); best[r] = min(best.get(r, 99), u); go(tuple(rest+[(r, lv(r), u)]))
    go(tuple((i, l, 1) for i, l in roster)); return best
random.seed(5); t = time.time(); n = miss = longer = 0; pool = list(R.p)
special = [s['ingredients'] for s in R.special if 3 <= len(s['ingredients']) <= 4]
for k in range(60):
    ids = random.sample(pool, 5) if k % 3 else list(dict.fromkeys(random.choice(special) + random.sample(pool, 1)))[:5]
    ro = [(i, min(99, lv(i)+random.choice((0, 0, 3, 12)))) for i in ids]; b = brute(ro); own = set(ids)
    for tgt in random.sample(sorted(b), min(12, len(b))) + random.sample(pool, 3):
        if tgt in own: continue
        got = P.plan_roster(R, ro, tgt); n += 1
        for g in got: replay(ro, g); assert g.result == tgt
        if bool(got) != (tgt in b): miss += 1; print('MISS', [R.name(i) for i in ids], R.name(tgt), b.get(tgt), bool(got))
        elif got and len(got[0].used()) > b[tgt]: longer += 1
print('planner vs brute force:', n, 'targets, wrong', miss, 'longer than needed', longer, '%.1fs' % (time.time()-t))
ro = [(N[x], lv(N[x])) for x in ("Anubis", "Isis", "Thoth", "Horus", "Pixie")]; p = P.plan_roster(R, ro, N['Seth']); print(P.explain(R, p[0])); assert p[0].special
def distinct(own, deep, cap):
    """fewest fusions to reach things when everything made can be used again: persona -> count (exhaustive up to deep)"""
    best = {}; seen = set(); lev = dict(own)
    def go(have, d):
        if have in seen or d == deep: return
        seen.add(have); new = {R.fuse(a, b, lev.get(a), lev.get(b)) for a, b in itertools.combinations(have, 2)} - {None} - have
        for r in new:
            if d+1 < best.get(r, 99): best[r] = d+1
        for r in new: go(have | {r}, d+1)
    for d in range(1, deep+1): seen.clear(); deep_, deep = deep, d; go(frozenset(i for i, _ in own), 0); deep = deep_
    return best
t = time.time(); n = wrong = longer = 0
for k in range(40):
    ids = random.sample(pool, 5); own = [(i, lv(i)) for i in ids]; b = distinct(own, 3, 99); book = {i: (l, 1000) for i, l in own}
    for tgt in random.sample(sorted(b), min(25, len(b))):
        q = P.plan_compendium(R, own if k % 2 else [], book, tgt); n += 1
        if not q: wrong += 1; print('no plan', [R.name(i) for i in ids], R.name(tgt), b[tgt])
        elif len(q.todo) > b[tgt]: longer += 1
print('compendium planner:', n, 'targets, wrong', wrong, 'one or more fusions longer than the best', longer, '%.1fs' % (time.time()-t))
book = {N[x]: (lv(N[x]), R.fresh_price(N[x])) for x in ("Pixie", "Jack-o'-Lantern", "Jack Frost", "Slime", "Bicorn")}
for cheap in (False, True): q = P.plan_compendium(R, [], book, N['Alice'], cheapest=cheap); print('Alice from 5 starters,', 'cheapest' if cheap else 'shortest', len(q.todo), 'fusions', q.yen, 'yen, room', q.room)
print('\n'.join(P.explain_book(R, P.plan_compendium(R, [], book, N['Alice'])))); 
gap = many = 0
for k in range(10):  # the "what can I make" lists must agree with asking one by one
    ids = random.sample(pool, 6); ro = [(i, lv(i)) for i in ids]; J = random.choice((99, 45)); a = P.plan_roster(R, ro, None, J); book = {i: (lv(i), 100) for i in ids[:4]}; b = P.plan_compendium(R, ro, book, None, J)
    for i in random.sample(pool, 30):
        if i in ids: continue
        q = P.plan_roster(R, ro, i, J); w = P.plan_compendium(R, ro, book, i, J); many += 1
        if bool(q) != (i in a) or q and len(q[0].order()) != len(a[i].order()) or bool(w) != (i in b): gap += 1
print('possible-now lists vs one by one:', many, 'checks, differences', gap); sys.exit(miss > 0 or wrong > 0 or gap > 0)

