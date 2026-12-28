"""Compares our summon prices with the game's own price function (P5R.exe+EE7060), run in a private copy. Needs P5R running."""
import sys, os, ctypes, struct, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p5r import Rules; from atlas.game_p5r import Game
g = Game(); R = Rules(); assert g.supported(R); B = g.base; rows = g.registered(R); disc = g.discount(); print('registered', len(rows), 'discount', disc, 'yen', g.money())
k = ctypes.WinDLL('kernel32'); k.VirtualAlloc.restype = ctypes.c_void_p; k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_uint]; assert k.VirtualAlloc(B, 0x2BD7000, 0x3000, 0x40) == B
for a, n in ((0x1000, 0x1762800), (0x1764000, 0x3f3000), (0x1b57000, 0x1080000)):
    for o in range(0, n, 0x100000): z = min(0x100000, n-o); ctypes.memmove(B+a+o, g.read(B+a+o, z), z)
p = struct.unpack('<Q', g.read(B+0x28FFE80, 8))[0]; t = ctypes.create_string_buffer(g.read(p, 0x70), 0x70); ctypes.memmove(B+0x28FFE80, struct.pack('<Q', ctypes.addressof(t)), 8)
f = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p)(B+0xEE7060); bad = 0
def one(rec, d):
    global bad
    b = ctypes.create_string_buffer(rec, 48); sk = struct.unpack_from('<8H', rec, 12); st = rec[28:33]; mine = R.price(sk, st, d); game = f(b); bad += mine != game; return mine, game
for i, (lv, sk, st) in rows.items(): one(g.record(i), disc)
print('your compendium: differences', bad, [(R.name(i), R.price(r[1], r[2], disc)) for i, r in list(rows.items())[:6]])
sec = struct.unpack('<Q', ctypes.string_at(B+0x2511310+16*4, 8))[0]; random.seed(2)
for n, d in enumerate((0, 10, 15, 25, 50)):  # switch the discounts on in the copy only
    if n: a = sec+4*(0xef+n >> 5); ctypes.memmove(a, struct.pack('<I', struct.unpack('<I', ctypes.string_at(a, 4))[0] | 1 << (0xef+n & 31)), 4)
    for _ in range(3000): one(struct.pack('<HHBBHI8H5B', 1, 5, 9, 0, 0, 0, *[random.choice((0, random.randrange(1, 1056))) for _ in range(8)], *[random.randrange(1, 100) for _ in range(5)]).ljust(48, b'\0'), d)
print('15000 random personas at every discount: differences', bad); sys.stdout.flush(); os._exit(bad > 0)
