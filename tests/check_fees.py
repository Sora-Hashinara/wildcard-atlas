"""Special Treatment fee and confidant rank against the game's own code, run in a private copy. Needs P5R running."""
import sys, os, ctypes, struct; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from atlas.rules_p5r import Rules; from atlas.game_p5r import Game, STRENGTH
g = Game(); R = Rules(); assert g.supported(R); B = g.base; k = ctypes.WinDLL('kernel32'); k.VirtualAlloc.restype = ctypes.c_void_p; k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_uint]
assert k.VirtualAlloc(B, 0x2BD7000, 0x3000, 0x40) == B
for a, n in ((0x1000, 0x1762800), (0x1764000, 0x3f3000), (0x1b57000, 0x1080000)):
    for o in range(0, n, 0x100000): z = min(0x100000, n-o); ctypes.memmove(B+a+o, g.read(B+a+o, z), z)
t = ctypes.create_string_buffer(g.read(struct.unpack('<Q', g.read(B+0x28C4330, 8))[0], 0x1C20), 0x1C20); ctypes.memmove(B+0x28C4330, struct.pack('<Q', ctypes.addressof(t)), 8)
U = ctypes.c_uint16; who = ctypes.CFUNCTYPE(U, U)(B+0xD3A000); rank = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_int)(B+0xEE4770); C = g.confidants(); bad = 0
for a in sorted({p['arcana'] for p in R.p.values()}):
    game = rank(who(a), 1); mine = max([C.get(i, 0) for i in R.data['confidants'].get(str(a), [])] or [0]); bad += game != mine
    if game != mine: print('rank differs', R.arcana[a], 'game', game, 'ours', mine, 'confidant', who(a))
print('confidant ranks: differences', bad, '| Twin Wardens rank', C.get(STRENGTH), flush=True)
w = lambda o, b: ctypes.memmove(B+o, b, len(b)); w(0xEC2C77, bytes.fromhex('418bc1c3'))  # in the copy: return the fee as soon as it is worked out
# f(rank, joker, level): keep registers, fill in what the code expects, call it
sh = bytes.fromhex('5355565741564157'+'4881ecc0000000'+'0f29742468'+'89c8'+'89d5'+'4489c7'+'31db'+'31f6') + b'\x49\xba' + struct.pack('<Q', B+0xEC2BCB) + bytes.fromhex('41ffd2'+'0f28742468'+'4881c4c0000000'+'415f415e5f5e5d5bc3')
m = k.VirtualAlloc(None, 4096, 0x3000, 0x40); ctypes.memmove(m, sh, len(sh)); f = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int)(m); n = off = 0
for vip in (0, 1):
    w(0xD21760, b'\xb8'+struct.pack('<I', vip)+b'\xc3')
    for r in range(11):
        for J in range(1, 99, 3):
            for L in range(J+1, 100): n += 1; a = f(r, J, L); b = R.over_level_fee(L, J, r, bool(vip)); off += a != b; (a != b and off < 4) and print(vip, r, J, L, a, b)
print('fees:', n, 'cases, differences', off, '| level 47 at Joker 31, rank 0:', R.over_level_fee(47, 31, 0)); sys.stdout.flush(); os._exit(bool(bad or off))
