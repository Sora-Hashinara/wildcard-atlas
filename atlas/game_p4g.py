"""Reads the protagonist's personas and unlocks from the running Persona 4 Golden (Steam, 64 bit). Opens the game for reading only; never writes."""
import struct
from . import game_p5r
from .game_p5r import NotRunning
SAVE = 0x51BCD70; ROSTER = SAVE+0xA34; LEVEL = 0x51BD9EA; BOOK = 0x51BF280; SLOT = 0x30; PERSONAS = 0x104DFA0; FLAGS = 0x51BDF0C; LINKS = 0x51BE660
class Game(game_p5r.Game):
    EXE, TITLE = 'P4G.exe', 'Persona 4 Golden'
    BOOK, ROSTER = BOOK, ROSTER
    def supported(self, rules):
        self.sale = rules.data['discounts']
        t = self.read(self.base+PERSONAS, 256*14); return all(t[i*14+2] == p['arcana'] and t[i*14+3] == p['level'] for i, p in rules.p.items())
    def flag(self, v): return bool(struct.unpack('<I', self.read(self.base+FLAGS+4*(v >> 5), 4))[0] >> (v & 31) & 1)
    def slots(self): return 12
    def registered(self, rules):
        out = super().registered(rules); b = self.read(self.base+BOOK, SLOT*256)
        return {i: (l, sk, tuple(max(0, x+p+q) for x, p, q in zip(st, struct.unpack_from('<5b', b, i*SLOT+0x21), struct.unpack_from('<5b', b, i*SLOT+0x26)))) for i, (l, sk, st) in out.items()}
    def free_dlc(self, rules): return set()
    def discount(self): return max([p for f, p in self.sale if self.flag(f)] or [0])
    def confidants(self):
        """social link id -> rank"""
        b = self.read(self.base+LINKS, 16*23); return {i: r for i, r in (struct.unpack_from('<HH', b, 16*k) for k in range(23)) if i}
    def money(self): return struct.unpack('<I', self.read(self.base+SAVE, 4))[0]
    def joker_level(self): return self.read(self.base+LEVEL, 1)[0]
