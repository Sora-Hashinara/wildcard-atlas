"""Compares our Persona 3 Reload rules with the game's own functions, run in a private copy in THIS process. The game is only read. Needs P3R running.
check_p3r.py PART (pairs, recipes, skills, prices). The two Blueprint formulas (level, price) are taken from BP_CombineCalc and supplied here."""
import sys, os, ctypes, struct, random, time, itertools; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p3r import Rules; from atlas.game_p3r import Game
part = sys.argv[1] if len(sys.argv) > 1 else 'pairs'; random.seed(4); g = Game(); R = Rules(); assert g.supported(R); B = g.base; D = R.data; P = ctypes.c_void_p; u = ctypes.c_uint64
k = ctypes.WinDLL('kernel32'); k.VirtualAlloc.restype = P; k.VirtualAlloc.argtypes = [P, ctypes.c_size_t, ctypes.c_uint, ctypes.c_uint]; assert k.VirtualAlloc(B, 0x5C66000, 0x2000, 0x40) == B, 'address in use'
for lo, hi in ((0x1000, 0x4043000), (0x4043000, 0x5C66000)):
    assert k.VirtualAlloc(B+lo, hi-lo, 0x1000, 0x40)
    for a in range(lo, hi, 0x100000): z = min(0x100000, hi-a); ctypes.memmove(B+a, g.read(B+a, z), z)
keep = []
def buf(b): x = ctypes.create_string_buffer(bytes(b), max(1, len(b))); keep.append(x); return ctypes.addressof(x)
def patch(off, args, fn, ret=u): f = ctypes.CFUNCTYPE(ret, *args)(fn); keep.append(f); ctypes.memmove(B+off, b'\x48\xb8'+struct.pack('<Q', ctypes.cast(f, P).value)+b'\xff\xe0', 12)
rows = buf(g.read(g.far(B+0x568A8D8, (0x30, 0x30, 0)), 464*14)); attr = buf(g.read(g.far(B+0x568A8E8, (0x38, 0x30, 0)), 1025*3)); at = ctypes.string_at(attr, 1025*3); print('skill table in memory: differences', sum(at[3*i+2] != D['skill_rank'][i] or struct.unpack_from('b', at, 3*i)[0] != D['skill_element'][i] for i in range(1025)), '| personas', sum(struct.unpack_from('<H', ctypes.string_at(rows, 464*14), 14*i+10)[0] != p['inherit'] for i, p in R.p.items()))
patch(0x1203F10, (u,), lambda i: ctypes.c_ubyte.from_address(rows+14*(i & 0xffff)+2).value); patch(0x120C390, (u,), lambda i: rows+14*(i & 0xffff)); patch(0x120C3F0, (u,), lambda i: attr+3*(i & 0xffff)); patch(0x120C2E0, (u,), lambda i: ctypes.c_ubyte.from_address(attr+3*(i & 0xffff)+2).value)
save = buf(g.read(g.save-0xE0, 0x4A00)); patch(0x122AC90, (), lambda: save); patch(0x16C2640, (u, u, u), lambda o, a, b: ((a & 0xff)+(b & 0xff))//2+1); seen = []; patch(0x15689D0, (u,), lambda r: 7)
patch(0x16C2570, (u,)+(ctypes.c_int32,)*7, lambda o, a, b, c, d, e, com, rank: seen.append((a, b, c, d, e, rank)) or 2000+(a+b+c+d+e+rank)**2)
arr = lambda data, n: buf(bytes(0x30)+struct.pack('<Qii', buf(data), n, n)); lines = [buf(bytes(r)) for r in D['grid']]
spread = arr(b''.join(struct.pack('<Qii', x, 22, 22) for x in lines), 22); one = struct.unpack_from('<Q', ctypes.string_at(spread+0x30, 8))[0]
recipe = arr(b''.join(struct.pack('<8H', s['result'], *(s['ingredients']+[0]*6)[:6], n+1) for n, s in enumerate(D['special'])), len(D['special'])); lift = arr(b''.join(struct.pack('<III', x['persona'], x['any'], x['all']) for x in D['unlocks']), len(D['unlocks'])); nolift = arr(b'\0'*12, 0)
bits = arr(struct.pack('<%dI' % len(D['inherit_bits']), *D['inherit_bits']), len(D['inherit_bits'])); limit = arr(bytes(x for r in D['inherit_slots'] for x in r), len(D['inherit_slots']))
item = buf(bytes(24)); chunk = buf(struct.pack('<Q', item)); ctypes.c_uint64.from_address(B+0x57B4D20).value = chunk; ctypes.c_int32.from_address(B+0x57B4D34).value = 1; bp = buf(bytes(0x40))
def me(l): return buf(bytes(0x30)+struct.pack('<5Q', spread, recipe, l, bits, limit)+bytes(0x48)+struct.pack('<Q', bp)+bytes(0x40))
sys_ = me(lift); assert struct.unpack_from('<Q', ctypes.string_at(sys_+0xa0, 8))[0] == bp; free = me(nolift); ids = sorted(R.p); lock = g.unavailable(R); n = bad = none = 0; ex = []; t = time.time()
def cmp(a, b, *info):
    global n, bad
    n += 1
    if a != b: bad += 1; ex.append((a, b)+info)
rec = lambda i, sk=(), st=(1,)*5, bonus=(0,)*10: buf(struct.pack('<HHBBHI8H5B10B', 1, i, 9, 0, 0, 0, *(list(sk)+[0]*8)[:8], *st, *bonus).ljust(48, b'\0'))
if part == 'pairs':
    f = ctypes.CFUNCTYPE(ctypes.c_uint16, P, u, u, u)(B+0x15632E0); avail = ctypes.CFUNCTYPE(ctypes.c_ubyte, P, u)(B+0x1563840)
    for i in ids: cmp(bool(avail(sys_, i)), i not in lock, 'locked?', R.name(i))
    print('locked personas:', n, 'checked, differences', bad); pairs = list(itertools.combinations(ids, 2))
    for m, L in ((sys_, lock), (free, ())):
        R.set_unavailable(L)
        for a, b in random.sample(pairs, 9000): q = f(m, 0, a, b); none += not q; cmp(q, R.normal(a, b) or 0, R.name(a), R.name(b)); cmp(f(m, 0, b, a), q, 'order')
elif part == 'recipes':
    f = ctypes.CFUNCTYPE(ctypes.c_ubyte, P, P, u, P, ctypes.c_int32)(B+0x15638F0); base = struct.unpack_from('<Q', ctypes.string_at(recipe+0x30, 8))[0]
    for r, s in enumerate(D['special']):
        for _ in range(60):
            c = list(s['ingredients']); random.shuffle(c)
            if _ > 9: c[random.randrange(len(c))] = random.choice(ids)
            if _ > 40: c = c[:-1]
            cmp(bool(f(sys_, base+16*r, len(c), buf(struct.pack('<%dH' % len(c), *c)), len(c))), sorted(c) == sorted(s['ingredients']), r, c)
elif part == 'skills':
    f = ctypes.CFUNCTYPE(u, P, P, P, P, ctypes.c_int32, P, P)(B+0x15668E0); ranked = [s for s in range(1, 1025) if D['skill_rank'][s]]; lookup = ctypes.CFUNCTYPE(ctypes.c_uint32, P, ctypes.c_int32)(B+0x1569FA0)
    for q in range(60): cmp(lookup(sys_, q), R.slots_for(q), 'slots', q)
    def case(c, own, ps):
        mark = len(keep); L = [rec(1, s) for s in ps]; room = buf(bytes(400)); a = buf(struct.pack('<Qii', room, 0, 200)); m, tot = buf(b'\0'), buf(bytes(4)); f(sys_, a, rec(c, own), buf(struct.pack('<%dQ' % len(L), *L)), len(L), m, tot); z = ctypes.c_int32.from_address(a+8).value; got = sorted(ctypes.c_uint16.from_address(room+2*j).value for j in range(z)); count = ctypes.c_int32.from_address(tot).value; slot = min(lookup(sys_, count), z, 8-sum(1 for s in own if s)); w = R.inheritance(c, own, ps); cmp((got, max(0, slot)), (sorted(w[0]), w[1]), R.name(c), own, ps); del keep[mark:]
    for c in ids:
        for j in range(0, len(ranked), 16): case(c, [], [ranked[j:j+8], ranked[j+8:j+16]])
    print('every persona with every skill:', n, 'differences', bad)
    for _ in range(6000): case(random.choice(ids), random.sample(ranked, random.randrange(0, 9)), [[random.choice((0, random.randrange(1, 1025), random.choice(ranked))) for _ in range(8)] for _ in range(random.randrange(2, 7))])
elif part == 'prices':
    f = ctypes.CFUNCTYPE(ctypes.c_uint32, P, P)(B+0x1568800); book = g.registered(R)
    for i, (l, sk, st) in book.items(): cmp(f(sys_, buf(g.record(i))), R.price(sk, st, 0), R.name(i))
    print('your compendium:', n, 'differences', bad)
    for _ in range(8000): sk = [random.randrange(0, 1025) for _ in range(8)]; st = [random.randrange(1, 100) for _ in range(5)]; bo = [random.choice((0, 0, 0, 2, 6)) for _ in range(10)]; mark = len(keep); cmp(f(sys_, rec(5, sk, st, bo)), R.price(sk, [a+b+c for a, b, c in zip(st, bo, bo[5:])], 0), sk, st, bo); del keep[mark:]
print('%s: %d cases, no result %d, differences %d %s, %.1fs' % (part, n, none, bad, ex[:3], time.time()-t)); sys.stdout.flush(); os._exit(bad > 0)
