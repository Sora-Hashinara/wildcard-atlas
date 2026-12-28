"""Compares our skill inheritance rules with the game's own skill screen function (P5R.exe+EE6BB0), run in a private copy. Needs P5R running."""
import sys, os, ctypes, struct, random, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p5r import Rules; from atlas.game_p5r import Game
g = Game(); R = Rules(); assert g.supported(R); B = g.base; D = R.data
k = ctypes.WinDLL('kernel32'); k.VirtualAlloc.restype = ctypes.c_void_p; k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_uint]; assert k.VirtualAlloc(B, 0x2BD7000, 0x3000, 0x40) == B
for a, n in ((0x1000, 0x1762800), (0x1764000, 0x3f3000), (0x1b57000, 0x1080000)):
    for o in range(0, n, 0x100000): z = min(0x100000, n-o); ctypes.memmove(B+a+o, g.read(B+a+o, z), z)
keep = []
def table(ptr, n): b = ctypes.create_string_buffer(g.read(struct.unpack('<Q', g.read(B+ptr, 8))[0], n), n); keep.append(b); ctypes.memmove(B+ptr, struct.pack('<Q', ctypes.addressof(b)), 8); return b.raw
assert struct.unpack('<%dh' % (16*23), table(0x28FFC40, 16*46)) == tuple(x for r in D['inherit_weight'] for x in r), 'weights differ'
assert list(table(0x28FFC30, 18)) == [x for r in D['inherit_slots'] for x in r], 'slot table differs'
el = g.read(B+0x234AB90, 8*1056); print('tables: differences', sum(el[8*i+2] != D['skill_rank'][i] or struct.unpack_from('b', el, 8*i)[0] != D['skill_element'][i] for i in range(1056)), 'skills', sum(struct.unpack('<H', g.read(B+0x2361AB0+14*i+10, 2))[0] != p['inherit'] for i, p in R.p.items()), 'personas')
# our own memory and list helpers in the copy; the game's list helpers sit in protected code
pool = ctypes.create_string_buffer(0x40000); top = [0]; Q = lambda a: ctypes.c_uint64.from_address(a)
def malloc(n):
    a = ctypes.addressof(pool)+top[0]; top[0] += (n+31) & ~15; assert top[0] < 0x40000; ctypes.memset(a, 0, n); return a
def push(lst, front):  # list: count, +8 first, +10 last; node: +0 list, +8 previous, +10 next, +18 data
    n = malloc(0x20); last = Q(lst+0x10).value; Q(n).value = lst; Q(n+8).value = last
    if last: Q(last+0x10).value = n
    else: Q(lst+8).value = n
    Q(lst+0x10).value = n; ctypes.c_uint32.from_address(lst).value += 1; return n
P = ctypes.c_void_p; F1 = ctypes.CFUNCTYPE(P, ctypes.c_uint64); F2 = ctypes.CFUNCTYPE(P, ctypes.c_uint64, ctypes.c_uint64)
for off, fn in ((0x193940, F1(malloc)), (0x193960, F1(lambda a: 0)), (0x16BC690, F1(lambda a: 0)), (0x16BC700, F2(push))):
    keep.append(fn); ctypes.memmove(B+off, b'\x48\xb8'+struct.pack('<Q', ctypes.cast(fn, P).value)+b'\xff\xe0', 12)
screen = ctypes.CFUNCTYPE(P, P, P, P, ctypes.c_uint32)(B+0xEE6BB0); out = ctypes.create_string_buffer(0x188)
rec = lambda i, sk: ctypes.create_string_buffer(struct.pack('<HHBBHI8H5B', 1, i, 9, 0, 0, 0, *(list(sk)+[0]*8)[:8], 1, 1, 1, 1, 1).ljust(48, b'\0'), 48)
def game(child, own, parents):
    top[0] = 0; ctypes.memset(out, 0, 0x188); c = rec(child, own); L = [rec(1, s) for s in parents]; arr = (P*len(L))(*[ctypes.addressof(x) for x in L]); screen(out, c, arr, len(L)); n, slots = struct.unpack_from('<hh', out, 0x180); return sorted(struct.unpack_from('<H', out, 4*j)[0] for j in range(n)), slots
random.seed(3); ids = sorted(R.p); ranked = [s for s in range(1, 1056) if D['skill_rank'][s]]; t = time.time(); full = 0
def run(name, cases, open_all=False):
    bad = n = 0; seen = {}
    for c, own, ps in cases:
        a = game(c, own, ps); m = R.inheritance(c, own, ps, open_all); m = (sorted(m[0]), m[1]); n += 1; seen[a[1]] = seen.get(a[1], 0)+1
        if a != m: bad += 1; bad < 4 and print('  DIFF', R.name(c), own, ps, a, m)
    print('%s: %d cases, differences %d, slots seen %s, %.1fs' % (name, n, bad, dict(sorted(seen.items())), time.time()-t), flush=True); return bad
bad = run('every persona with every skill', ((c, [], [[s for s in ranked[j:j+8]], [s for s in ranked[j+8:j+16]]]) for c in ids for j in range(0, len(ranked), 16)))
real = []
while len(real) < 8000:
    a, b = random.sample(ids, 2); r = R.fuse(a, b)
    if r: real.append((r, R.p[r]['skills'], [(R.p[x]['skills']+random.sample(ranked, 8))[:random.randrange(len(R.p[x]['skills']), 9)] for x in (a, b)]))
bad += run('real two-persona fusions', real)
mix = lambda: [(random.choice(ids), random.sample(ranked, random.randrange(0, 9)), [[random.choice((0, random.randrange(1, 1056), random.choice(ranked))) for _ in range(8)] for _ in range(random.randrange(2, 7))]) for _ in range(6000)]
bad += run('two to six ingredients, any skills, empty slots and doubles', mix())
sec = struct.unpack('<Q', ctypes.string_at(B+0x2511310+16*5, 8))[0]; ctypes.memmove(sec+4*(0x4b >> 5), struct.pack('<I', 1 << (0x4b & 31)), 4)
bad += run('the same with flag 5000004B on', mix(), True); sys.stdout.flush(); os._exit(bad > 0)
