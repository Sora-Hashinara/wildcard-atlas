"""Compares our rules with the game's own fusion code for every pair. The game is only read: its code and tables are copied
into THIS process and run here. Needs P5R running."""
import sys, os, ctypes, struct, itertools, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p5r import Rules; from atlas.game_p5r import Game, ROSTER
g = Game(); R = Rules(); assert g.supported(R), 'table moved'; R.set_unavailable(g.unavailable(R)); B = g.base; SZ = 0x2BD7000
k = ctypes.WinDLL('kernel32'); k.VirtualAlloc.restype = ctypes.c_void_p; k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_uint]
assert k.VirtualAlloc(B, SZ, 0x3000, 0x40) == B, 'address in use'
def copy(a, n):
    for o in range(0, n, 0x100000): z = min(0x100000, n-o); ctypes.memmove(a+o, g.read(a+o, z), z)
for a, n in ((0x1000, 0x1762800), (0x1764000, 0x3f3000), (0x1b57000, 0x1080000)): copy(B+a, n)
keep = []
def table(ptr, n):  # game tables on its heap: copy and repoint our private copy
    b = ctypes.create_string_buffer(g.read(struct.unpack('<Q', g.read(B+ptr, 8))[0], n), n); keep.append(b); ctypes.memmove(B+ptr, struct.pack('<Q', ctypes.addressof(b)), 8)
table(0x28ffbd0, 900); table(0x28ffbe0, 900); table(0x28ffbb0, 8*struct.unpack('<I', g.read(B+0x28ffbb8, 4))[0])
print('unlock entries', struct.unpack('<I', g.read(B+0x28ffbb8, 4))[0], 'ours', len(R.unlocks), '| locked now:', [R.name(i) for i in sorted(R.unavailable)])
ctypes.memset(B+ROSTER, 0, 0x30*12)  # empty roster in the copy, so the levels we pass in are used
U = ctypes.c_uint16; normal = ctypes.CFUNCTYPE(U, ctypes.c_void_p, U, U)(B+0xEDED80); demon = ctypes.CFUNCTYPE(U, ctypes.c_void_p, U, U, U, U)(B+0xEDEE90)
t0 = time.time(); n = bad = none = 0; ex = []
def cmp(a, b, game, mine, *info):
    global n, bad, none
    n += 1; none += not game
    if (mine or 0) != game: bad += 1; ex.append((R.name(a), R.name(b), R.p[game]['name'] if game in R.p else game, mine and R.name(mine)) + info)
total = 0
for label in ('your current unlocks', 'everything unlocked'):
    if label != 'your current unlocks': R.set_unavailable(()); ctypes.memset(B+0x28ffbb8, 0, 4)  # no lock entries in the copy
    print('---', label); n = bad = none = 0; ex.clear()
    ids = sorted(R.p)
    for a, b in itertools.combinations(ids, 2):
        if R.is_treasure(a) == R.is_treasure(b): cmp(a, b, normal(None, a, b), R.normal(a, b))
    print('normal pairs', n, 'no result', none, 'differences', bad, ex[:8]); m = n; none = 0
    for a in ids:
        if R.is_treasure(a): continue
        for d in (i for i in ids if R.is_treasure(i)):
            bl = R.p[a]['level']
            for lv in {2, max(2, bl-5), max(2, bl), min(99, bl+1), min(99, bl+7), min(99, bl+20), 99}: cmp(a, d, demon(None, a, d, lv, 10), R.with_treasure(a, d, lv), lv); cmp(a, d, demon(None, d, a, 10, lv), R.with_treasure(a, d, lv), lv, 'swapped')
    print('treasure demon tests', n-m, 'no result', none, 'differences', bad, ex[:8], '%.1fs' % (time.time()-t0))
    total += bad
print('Roster:', [(R.name(i), l) for i, l in g.roster()], 'Joker', g.joker_level(), 'slots', g.slots())
print('locked recipes', [R.name(s['result']) for s in R.special if not g.recipe_ready(s)])
sys.stdout.flush(); os._exit(total > 0)
