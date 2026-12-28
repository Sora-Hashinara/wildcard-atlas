"""Persona 5 Royal fusion rules, written from the game's own fusion code (P5R.exe+EDE9A0, EDEE90, EDF2C0, EDF450)."""
import json, os, struct
ELEMENTS = ['Physical', 'Gun', 'Fire', 'Ice', 'Electric', 'Wind', 'Psy', 'Nuke', 'Bless', 'Curse']
TREASURE, NO_NORMAL, DLC = 0x100, 2, 0x200
class Rules:
    FILE, PASSIVE, ELEMENTS, TRIPLE = 'p5r.json', 22, ELEMENTS, False  # data file, table column of passive skills, elements shown, three-persona fusion
    ROYAL = True  # traits, Treasure Demons, Special Treatment, Fusion Alarm
    def __init__(self, unavailable=()):
        """unavailable: ids of personas that are still locked or DLC you do not own"""
        d = json.load(open(os.path.join(os.path.dirname(__file__), 'data', self.FILE), encoding='utf-8'))
        self.data, self.game, self.arcana = d, d['game'], d['arcana']
        self.p = {x['id']: x for x in d['personas']}; self.grid, self.shift, self.special, self.unlocks = d['grid'], d['treasure'], d['special'], d['unlocks']
        self.set_unavailable(unavailable)
    def set_unavailable(self, ids):
        self.unavailable = set(ids); self.by = {}
        for x in self.p.values():  # the game walks the personas in id order; the first one wins a tie
            if not x['flags'] & 0x1f and x['id'] not in self.unavailable: self.by.setdefault(x['arcana'], []).append((x['level'], x['id']))
        self.pairs = {frozenset(s['ingredients']): s for s in self.special if len(s['ingredients']) == 2}
    def price(self, skills, stats, discount=0):
        """yen to summon from the compendium (P5R.exe+EE7060)"""
        n = max([self.data['skill_rank'][s] for s in skills if s < len(self.data['skill_rank'])] or [0]) + sum(stats); full = 2000 + n*n
        return full - int(struct.unpack('<f', struct.pack('<f', struct.unpack('<f', struct.pack('<f', float(discount)*full))[0]*struct.unpack('<f', struct.pack('<f', .01))[0]))[0]) if discount else full
    def over_level_fee(self, level, joker, rank, vip=False):
        """yen for fusing a persona above Joker's level with Special Treatment (P5R.exe+EC2BCB). rank: confidant rank of its arcana"""
        d = level-joker; f = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
        if d <= 0: return 0
        a, b, c, e = (f(3.2), 32.0, 80.0, 800.0) if vip else (4.0, 40.0, 100.0, 1000.0)
        return -int(f(f(f(f(f(d*rank)*a)+f(rank*b))-f(f(d*c)+e))*level))
    def can_inherit(self, child, skill):
        """may this persona be given the skill by fusion? (P5R.exe+EDE7F0)"""
        rank = self.data['skill_rank'][skill]; e = self.data['skill_element'][skill]
        return bool(rank) and self.data['inherit_weight'][self.p[child]['inherit']][self.PASSIVE if e == -1 else e]*10//rank > 0
    def slots_for(self, total): return next((min(n, 8) for t, n in reversed(self.data['inherit_slots']) if t <= total), 0)
    def inheritance(self, child, own, parents, open_all=False):
        """(skills to choose from, how many to choose), like the game's skill screen (P5R.exe+EE6BB0).
        own: skills the child starts with. parents: one skill list per ingredient, as they are now. open_all: flag 0x5000004B, all slots open"""
        total = 0; pick = []
        for sk in parents:
            for s in sk:
                if not s: continue
                total += 1  # every skill counts, also doubles and ones that cannot be passed on
                if s not in own and s not in pick and self.can_inherit(child, s): pick.append(s)
        return pick, min(8-sum(1 for s in own if s), 8 if open_all else self.slots_for(total), len(pick))
    def fresh_price(self, i, discount=0): p = self.p[i]; return self.price(p['skills'], p['stats'], discount)
    def name(self, i): return self.p[i]['name']
    def skill(self, s): return self.data['skill_names'][str(s)]
    def trait(self, i): return self.data['trait_names'].get(str(self.p[i]['trait']), 'none')
    def affinity(self, i, k):
        """'weak', 'resist', 'null', 'repel', 'drain' or 'normal' for element number k (see ELEMENTS)"""
        f = self.p[i]['affinity'][k][0]; return 'null' if f & 1 else 'repel' if f & 2 else 'drain' if f & 4 else 'weak' if f & 8 else 'resist' if f & 16 else 'normal'
    def is_dlc(self, i): return bool(self.p[i]['flags'] & DLC)
    def describe(self, i): x = self.p[i]; return '%s (%s, level %d)' % (x['name'], self.arcana[x['arcana']], x['level'])
    def is_treasure(self, i): return bool(self.p[i]['flags'] & TREASURE)
    def _up(self, arcana, level, skip):
        """lowest persona at or above the level; if there is none, the highest one of that arcana"""
        best = top = None
        for lv, i in self.by.get(arcana, ()):
            if top is None or lv > top[0]: top = (lv, i)
            if lv >= level and i not in skip and (best is None or lv < best[0]): best = (lv, i)
        if best is None and top and top[0] < level: best = top
        return best
    def _down(self, arcana, level, skip):
        best = top = None
        for lv, i in self.by.get(arcana, ()):
            if top is None or lv > top[0]: top = (lv, i)
            if lv <= level and i not in skip and (best is None or lv > best[0]): best = (lv, i)
        if best is None and top and top[0] < level: best = top
        return best
    def cell(self, table, a, b): return table[min(a, b)-1][max(a, b)-1]
    def normal(self, a, b):
        A, B = self.p[a], self.p[b]; g = self.cell(self.grid, A['arcana'], B['arcana'])
        if not g: return None
        t = (A['level'] + B['level'])//2 + 1; pick = self._down if g == A['arcana'] == B['arcana'] else self._up
        r = pick(g, t, (a, b)); return r[1] if r and r[1] not in (a, b) else None
    def with_treasure(self, main, demon, level):
        """level: the main persona's CURRENT level. The demon moves it up or down inside its own arcana."""
        n = self.cell(self.shift, self.p[main]['arcana'], self.p[demon]['arcana']); ar = self.p[main]['arcana']; last = step = level
        while True:
            r = (self._up if n >= 0 else self._down)(ar, step, (main, demon))
            if not r: return None
            lv = r[0]
            if n >= 0:
                if lv > last: n -= 1; last = lv
                done, edge = n <= 0, step >= 99; step += 1
            else:
                if lv < last: n += 1; last = lv
                done, edge = n >= 0, step <= 1; step -= 1
            if edge: return None
            if done: return r[1]
    def fuse(self, a, b, level_a=None, level_b=None):
        """result id or None. Levels are only needed for treasure demon fusions (default: base level)."""
        if a == b: return None
        s = self.pairs.get(frozenset((a, b)))
        if s: return s['result'] if s['result'] not in self.unavailable else None
        ta, tb = self.is_treasure(a), self.is_treasure(b)
        if ta == tb: return self.normal(a, b)
        return self.with_treasure(b, a, level_b or self.p[b]['level']) if ta else self.with_treasure(a, b, level_a or self.p[a]['level'])
