"""Compares our Persona 4 Golden rules with the game's own functions, run in a private copy in THIS process. The game is only read. Needs P4G running.
check_p4g.py PART (pairs, triples SEED, skills, prices)"""
import sys, os, ctypes, struct, random, time, itertools; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p4g import Rules; from atlas.game_p4g import Game
part = sys.argv[1] if len(sys.argv) > 1 else 'pairs'; random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1); g = Game(); R = Rules(); assert g.supported(R); B = g.base; R.set_unavailable(g.unavailable(R)); P = ctypes.c_void_p
k = ctypes.WinDLL('kernel32'); k.VirtualAlloc.restype = P; k.VirtualAlloc.argtypes = [P, ctypes.c_size_t, ctypes.c_uint, ctypes.c_uint]; SZ = 0x1E4B5000
assert k.VirtualAlloc(B, SZ, 0x2000, 0x40) == B, 'address in use'
def bring(lo, hi):
    assert k.VirtualAlloc(B+lo, hi-lo, 0x1000, 0x40)
    for a in range(lo, hi, 0x10000):
        z = min(0x10000, hi-a)
        try: ctypes.memmove(B+a, g.read(B+a, z), z)
        except Exception: pass
bring(0x1000, 0x11B0000); bring(0x51B0000, 0x5210000); bring(0x1E4A8000, 0x1E4B2000)
keep = []; U64 = lambda a: ctypes.c_uint64.from_address(a)
def table(ptr, n): b = ctypes.create_string_buffer(g.read(struct.unpack('<Q', g.read(B+ptr, 8))[0], n), n); keep.append(b); U64(B+ptr).value = ctypes.addressof(b)
for ptr, n in ((0x11A7790, 784), (0x11A7848, 784), (0x11A77C0, 784), (0x11A77E0, 132), (0x11A77F0, 44), (0x11A7800, 176), (0x11A7810, 176), (0x11A7820, 176), (0x11A7830, 44), (0x11A7858, 208), (0x11A77A0, 18), (0x11A7888, 624), (0x11A7898, 532)): table(ptr, n)
def patch(off, ret, args, fn): f = ctypes.CFUNCTYPE(ret, *args)(fn); keep.append(f); ctypes.memmove(B+off, b'\x48\xb8'+struct.pack('<Q', ctypes.cast(f, P).value)+b'\xff\xe0', 12); return f
u = ctypes.c_uint64; U16 = ctypes.c_uint16
def create(rec, pid): U16.from_address(rec+2).value = pid & 0xffff; return 0  # the real maker is in protected code; only the id matters here
patch(0xD8230, u, (u, u), create); patch(0x881A04, u, (u,), lambda a: 0)
rec = lambda i, l, sk=(), st=(1,)*5, bonus=(0,)*10: ctypes.create_string_buffer(struct.pack('<HHBBHI8H5B10b', 1, i, l, 0, 0, 0, *(list(sk)+[0]*8)[:8], *st, *bonus).ljust(48, b'\0'), 48)
out = ctypes.create_string_buffer(0x200); got = lambda: struct.unpack_from('<H', out, 2)[0]; lv = {i: p['level'] for i, p in R.p.items()}; ids = sorted(R.p); t = time.time(); bad = n = none = 0; ex = []
def cmp(game, mine, *info):
    global bad, n, none
    n += 1; none += not game
    if game != (mine or 0): bad += 1; ex.append((game, mine)+info)
def lock(on): R.set_unavailable(g.unavailable(R) if on else ()); ctypes.c_uint32.from_address(B+0x11A7860).value = 26 if on else 0
if part == 'pairs':
    f = ctypes.CFUNCTYPE(ctypes.c_uint8, P, U16, U16)(B+0x240A90)
    for on in (True, False):
        lock(on)
        for a, b in itertools.combinations(ids, 2):
            for x, y in ((a, b), (b, a)): ctypes.memset(out, 0, 48); cmp(got() if f(out, x, y) else 0, R.fuse(x, y), R.name(x), R.name(y))
elif part == 'triples':
    f = ctypes.CFUNCTYPE(ctypes.c_uint8, P, P, P, P)(B+0x240E10); recs = {}
    for on in (True, False):
        lock(on)
        for _ in range(60000):
            c = random.sample(ids, 3); l = [min(99, lv[i]+random.choice((0, 0, 0, 1, 4, 15))) if random.random() < .8 else 50 for i in c]; L = [recs.setdefault((i, q), rec(i, q)) for i, q in zip(c, l)]; ctypes.memset(out, 0, 48); cmp(got() if f(out, *L) else 0, R.fuse3(*c, *l), [R.name(i) for i in c], l)
elif part == 'skills':
    pool = ctypes.create_string_buffer(0x40000); top = [0]
    def malloc(z): a = (ctypes.addressof(pool)+15 & ~15)+top[0]; top[0] += (z+31) & ~15; ctypes.memset(a, 0, z); return a
    def insert(lst, where, z):  # list: +10 first, +18 last; node: +18 next, +28 data; returns the place
        q = malloc(0x40); i = 0; c = U64(lst+0x10).value
        if not c: U64(lst+0x10).value = q; return 0
        i = 1
        while U64(c+0x18).value: c = U64(c+0x18).value; i += 1
        U64(c+0x18).value = q; return i
    patch(0x503640, u, (u,), malloc); patch(0x471A20, u, (u, u, u), insert); patch(0x4718A0, u, (u,), lambda a: 0); q = ctypes.CFUNCTYPE(u, u, u, u, u)(lambda *a: 0); keep.append(q); U64(B+0x245018+0x6430A0).value = ctypes.cast(q, P).value
    f = ctypes.CFUNCTYPE(u, P, P, P, ctypes.c_uint32)(B+0x244F70); ranked = [s for s in range(1, 602) if R.data['skill_rank'][s]]
    def case(c, own, ps):
        top[0] = 0; ctypes.memset(out, 0, 0x188); L = [rec(1, 9, s) for s in ps]; arr = (P*len(L))(*[ctypes.addressof(x) for x in L]); f(out, rec(c, 9, own), arr, len(L)); z, slots = struct.unpack_from('<hh', out, 0x180); a = (sorted(struct.unpack_from('<H', out, 4*j)[0] for j in range(z)), slots); m = R.inheritance(c, own, ps); cmp(a, (sorted(m[0]), m[1]), R.name(c), own, ps)
    for c in ids:
        for j in range(0, len(ranked), 16): case(c, [], [ranked[j:j+8], ranked[j+8:j+16]])
    print('every persona with every skill:', n, 'cases, differences', bad); 
    for _ in range(9000): case(random.choice(ids), random.sample(ranked, random.randrange(0, 9)), [[random.choice((0, random.randrange(1, 602), random.choice(ranked))) for _ in range(8)] for _ in range(random.randrange(2, 7))])
elif part == 'prices':
    f = ctypes.CFUNCTYPE(ctypes.c_uint32, P)(B+0x245630); same = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p)(lambda a, b: a != b); keep.append(same); ctypes.memmove(B+0x825206, b'\x48\xb8'+struct.pack('<Q', ctypes.cast(same, P).value)+b'\xff\xe0', 12)
    a = struct.unpack('<Q', g.read(B+0x11A78D8, 8))[0]; blob = ctypes.create_string_buffer(g.read(a, 0x20000), 0x20000); U64(B+0x11A78D8).value = ctypes.addressof(blob); sale = R.data['discounts']; words = U64(B+0x51FF7A0).value
    book = g.registered(R)
    for i, (l, sk, st) in book.items(): cmp(f(ctypes.create_string_buffer(g.read(B+0x51BF280+48*i, 48), 48)), R.price(sk, st, g.discount()), R.name(i))
    print('your compendium:', n, 'differences', bad, 'discount now', g.discount())
    for d in [None]+sale:
        for fl, _ in sale: w = ctypes.c_uint32.from_address(words+4*(fl >> 5)); w.value &= ~(1 << (fl & 31))
        if d: ctypes.c_uint32.from_address(words+4*(d[0] >> 5)).value |= 1 << (d[0] & 31)
        for _ in range(3000): st = [random.randrange(5, 100) for _ in range(5)]; bo = [random.choice((0, 0, 1, 3, -2)) for _ in range(10)]; tot = [max(0, a+b+c) for a, b, c in zip(st, bo[:5], bo[5:])]; cmp(f(rec(5, 9, (), st, bo)), R.price((), tot, d[1] if d else 0), st, bo, d)
print('%s: %d cases, no result %d, differences %d %s, %.1fs' % (part, n, none, bad, ex[:4], time.time()-t)); sys.stdout.flush(); os._exit(bad > 0)
