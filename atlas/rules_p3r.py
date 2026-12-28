"""Persona 3 Reload fusion rules. From the game's own code (P3R.exe+15632E0 result, +15638F0 recipes, +1563840 locked, +15668E0 skills)
and its Blueprint BP_CombineCalc (level and price)."""
import struct
from . import rules_p5r
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
class Rules(rules_p5r.Rules):
    FILE, PASSIVE, ELEMENTS = 'p3r.json', 18, ['Slash', 'Strike', 'Pierce', 'Fire', 'Ice', 'Electric', 'Wind', 'Light', 'Dark']
    ROYAL = False
    def set_unavailable(self, ids):
        super().set_unavailable(ids); self.pairs = {k: s for k, s in self.pairs.items() if s['result'] not in self.unavailable}  # a locked recipe falls back to the normal result
    def is_treasure(self, i): return False
    def trait(self, i): return 'none'
    def over_level_fee(self, *a): return 0
    def can_inherit(self, child, skill):
        e = self.data['skill_element'][skill]; return bool(self.data['skill_rank'][skill] and self.data['inherit_bits'][self.p[child]['inherit']] >> (self.PASSIVE if e == -1 else e) & 1)
    def price(self, skills, stats, discount=0):
        """yen to summon from the compendium"""
        full = 2000+(sum(min(99, x) for x in stats)+max([self.data['skill_rank'][s] for s in skills if s < len(self.data['skill_rank'])] or [0]))**2; return int(f32(f32(full)*f32(1-discount/100)))
