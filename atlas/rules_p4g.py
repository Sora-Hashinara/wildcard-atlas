"""Persona 4 Golden fusion rules, written from the game's own code (P4G.exe+240A90 two personas, +240E10 three, +2420C0 and +242260 picking, +245630 price)."""
from . import rules_p5r
class Rules(rules_p5r.Rules):
    FILE, PASSIVE, ELEMENTS, TRIPLE = 'p4g.json', 18, ['Physical', 'Fire', 'Ice', 'Electric', 'Wind', 'Light', 'Dark'], True
    ROYAL = False
    def set_unavailable(self, ids):
        super().set_unavailable(ids); self.triples = {frozenset(s['ingredients']): s for s in self.special if len(s['ingredients']) == 3}
    def is_treasure(self, i): return False
    def is_dlc(self, i): return False
    def trait(self, i): return 'none'
    def over_level_fee(self, *a): return 0
    def price(self, skills, stats, discount=0):
        """yen to summon from the compendium. discount: percent off, counted per full 100 yen"""
        full = 2000+sum(min(99, x) for x in stats)**2; return full-full//100*discount
    def three_arcana(self, a, b, c, la, lb, lc):
        """the highest CURRENT level (then the lower arcana number) is set aside, the other two are joined first"""
        P = self.p; q = [(la, P[a]['arcana']), (lb, P[b]['arcana']), (lc, P[c]['arcana'])]
        for x, y in ((0, 2), (0, 1), (1, 2)):  # the same three swaps as the game
            if q[x][0] < q[y][0] or q[x][0] == q[y][0] and q[x][1] > q[y][1]: q[x], q[y] = q[y], q[x]
        m = self.cell(self.data['grid_low'], q[1][1], q[2][1]); return self.cell(self.data['grid_top'], q[0][1], m) if m else 0
    def fuse3(self, a, b, c, level_a=None, level_b=None, level_c=None):
        """three-persona fusion: result id or None. The levels are the current ones; the target level uses base levels."""
        P = self.p; k = (a, b, c)
        if len(set(k)) < 3: return None
        s = self.triples.get(frozenset(k))
        if s and s['result'] not in self.unavailable: return s['result']
        g = self.three_arcana(a, b, c, *(l or P[i]['level'] for i, l in zip(k, (level_a, level_b, level_c))))
        r = self._up(g, sum(P[i]['level'] for i in k)//3+5, k) if g else None; return r[1] if r and r[1] not in k else None
