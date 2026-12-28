"""Reads the protagonist's personas and unlocks from the running Persona 3 Reload (Steam). Opens the game for reading only; never writes."""
import struct
from . import game_p5r
from .game_p5r import NotRunning
ROOT, STEPS = 0x57B4EF0, (0x68, 0x28, 0x2C0); TABLES = 0x568A8D8  # pointers to the save data and to the persona table; a game patch moves them
SLOT = 0x30; LINKS = 0xC518; FLAGS = {0: 0x4184, 1: 0x4304, 2: 0x4484, 3: 0x4704, 4: 0x4744, 5: 0x4784}
class Game(game_p5r.Game):
    EXE, TITLE = 'P3R.exe', 'Persona 3 Reload'
    def __init__(self): super().__init__(); self.save = None
    def far(self, a, steps):
        for s in steps:
            a = struct.unpack('<Q', self.read(a, 8))[0]+s
            if a < 0x10000: raise NotRunning('Persona 3 Reload is running, but no save is loaded.')
        return a
    def supported(self, rules):
        try:
            t = self.read(self.far(self.base+TABLES, (0x30, 0x30, 0)), 464*14)
            if any(t[i*14+2] != p['arcana'] or t[i*14+3] != p['level'] for i, p in rules.p.items()): return False
            self.gifts = rules.data['gifts']; d = self.far(self.base+ROOT, STEPS+(0,)); self.save = d; self.BOOK = d+0x4DC4-self.base; self.ROSTER = d+0x3D0-self.base; return True
        except NotRunning: return False
    def flag(self, v): return v >> 28 in FLAGS and bool(struct.unpack('<I', self.read(self.save+FLAGS[v >> 28]+4*((v & 0xfffffff) >> 5), 4))[0] >> (v & 31) & 1)
    def slots(self): return 12
    def unavailable(self, rules):
        """still locked, or DLC not owned (same test as P3R.exe+1563840)"""
        out = set()
        for i in rules.p:
            ok = True
            for u in rules.unlocks:
                if u['persona'] != i: continue
                if u['all'] and not self.flag(u['all']): ok = False; break
                if u['any']:
                    ok = self.flag(u['any'])
                    if ok: break
            if not ok: out.add(i)
        return out
    def registered(self, rules):
        out = super().registered(rules); b = self.read(self.base+self.BOOK, SLOT*(max(rules.p)+1))
        return {i: (l, sk, tuple(min(99, x+p+q) for x, p, q in zip(st, b[i*SLOT+0x21:], b[i*SLOT+0x26:]))) for i, (l, sk, st) in out.items()}
    def free_dlc(self, rules): lock = self.unavailable(rules); return {int(i) for i, f in self.gifts.items() if int(i) in rules.p and int(i) not in lock and not self.flag(f)}
    def discount(self): return next((p for f, p in ((0x400000a3, 50), (0x400000a2, 25), (0x400000a1, 15), (0x400000a0, 10)) if self.flag(f)), 0)
    def confidants(self): return {}
    def money(self): return struct.unpack('<I', self.read(self.save+0x4180, 4))[0]
    def joker_level(self): return struct.unpack('<I', self.read(self.save+0x3A0, 4))[0]
    def recipe_ready(self, s): return True
