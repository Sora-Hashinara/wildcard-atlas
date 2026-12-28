"""Wildcard Atlas window. Plain Windows controls in reading order, each with a label in front of it, so screen readers can name them."""
import threading, time, wx
from . import planner
from . import rules_p5r, rules_p4g, rules_p3r, game_p5r, game_p4g, game_p3r
from .game_p5r import NotRunning, STRENGTH
from .settings import Settings, place, number, yes, words

GAMES = [('Persona 5 Royal', rules_p5r.Rules, game_p5r.Game, 'Joker'), ('Persona 4 Golden', rules_p4g.Rules, game_p4g.Game, 'the protagonist'), ('Persona 3 Reload', rules_p3r.Rules, game_p3r.Game, 'the protagonist')]
MONTHS = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

SHOW = ['Every persona', 'Can be made now', 'Not in my compendium', 'Can be made now and not in my compendium', 'In my compendium']
SORT = ['Name', 'Arcana, then level', 'Level, lowest first', 'Level, highest first', 'Fewest fusions first', 'Lowest cost first']
AFF = ['Anything', 'Nulls, repels or drains it', 'Resists it or better', 'Not weak to it', 'Weak to it', 'Nulls it', 'Repels it', 'Drains it', 'Resists it']
BLOCK = {'null', 'repel', 'drain'}
AFF_TEST = [lambda a: True, lambda a: a in BLOCK, lambda a: a in BLOCK or a == 'resist', lambda a: a != 'weak', lambda a: a == 'weak', lambda a: a == 'null', lambda a: a == 'repel', lambda a: a == 'drain', lambda a: a == 'resist']
DLC_SHOW = ['Show and use DLC personas', 'Leave DLC personas out', 'Show only DLC personas']
NEEDS = ' You do not have that yet; it comes with rank 5 of the Strength confidant.'
MAYBE = ' It comes with rank 5 of the Strength confidant.'  # personas typed in by hand: we cannot know


def yen(n): return format(n, ',')
def count(n, word): return '%d %s%s' % (n, word, '' if n == 1 else 's')


class Filters(wx.Dialog):
    """the less common filters, kept out of the main window so it stays short"""
    def __init__(self, parent, now, dlc):
        E = parent.rules.ELEMENTS; self.royal = parent.rules.ROYAL; self.has_dlc = any(parent.rules.is_dlc(i) for i in parent.rules.p); self.now = now
        super().__init__(parent, title='More filters', style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER); S = wx.BoxSizer(wx.VERTICAL)
        def put(text, make): S.Add(wx.StaticText(self, label=text), 0, wx.LEFT | wx.TOP, 8); c = make(); c.SetName(text.replace('&', '').rstrip(':')); S.Add(c, 0, wx.EXPAND | wx.ALL, 6); return c
        def pick(text, items, k): c = put(text, lambda: wx.Choice(self, choices=items)); c.SetSelection(k); return c
        self.skill = put('Learns a &skill with this in its name:', lambda: wx.TextCtrl(self, value=now['skill']))
        self.trait = put('Has a &trait with this in its name:', lambda: wx.TextCtrl(self, value=now['trait'])) if self.royal else None
        self.pairs = [(pick('%s &element:' % n if k == 0 else '%s e&lement:' % n, E, now['aff'][k][0]), pick('%s element: the persona &does this' % n if k == 0 else '%s element: the persona d&oes this' % n, AFF, now['aff'][k][1])) for k, n in enumerate(('First', 'Second'))]
        self.dlc = pick('DL&C personas:', DLC_SHOW, dlc) if self.has_dlc else None; S.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 8); self.SetSizerAndFit(S); self.SetSize((460, -1)); self.skill.SetFocus()
    def values(self): return dict(skill=self.skill.GetValue().strip(), trait=self.trait.GetValue().strip() if self.trait else '', aff=[(a.GetSelection(), b.GetSelection()) for a, b in self.pairs]), self.dlc.GetSelection() if self.dlc else 0


def and_list(w): return w[0] if len(w) == 1 else ', '.join(w[:-1])+' and '+w[-1]


class SkillChoice(wx.Dialog):
    """pick the skills a persona should end up with"""
    TRAIN = [('No, use personas as they are', 0), ('Yes, up to 5 levels each', 5), ('Yes, up to 10 levels each', 10)]
    def __init__(self, parent, target, carriers, now=(), train=0, most=4):
        R = self.rules = parent.rules; self.target, self.carriers, self.most = target, carriers, most; p = R.p[target]; self.own = set(p['skills']); self.late = {s: p['level']+w for w, s in p['learns'] if w}; self.wanted = [s for s in now if s not in self.own]
        super().__init__(parent, title='Skills for '+R.name(target), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER); S = wx.BoxSizer(wx.VERTICAL)
        def put(text, make, grow=0): t = wx.StaticText(self, label=text); S.Add(t, 0, wx.LEFT | wx.TOP, 8); c = make(); c.SetName(text.replace('&', '').rstrip(':')); S.Add(c, grow, wx.EXPAND | wx.ALL, 6); c.head = t; return c
        S.Add(wx.StaticText(self, label='%s starts with: %s. You can ask for up to %d more.' % (R.name(target), ', '.join(R.skill(s) for s in p['skills']) or 'no skills', most)), 0, wx.ALL, 8)
        self.find = put('&Search for a skill:', lambda: wx.TextCtrl(self)); self.which = put('S&how:', lambda: wx.Choice(self, choices=['Skills my personas or compendium have', 'Every skill it can take'])); self.which.SetSelection(0 if carriers else 1)
        self.list = put('S&kill list:', lambda: wx.ListBox(self, size=(-1, 170)), 3); self.add = wx.Button(self, label='&Add to wanted skills'); S.Add(self.add, 0, wx.ALL, 6)
        self.mine = put('&Wanted skills:', lambda: wx.ListBox(self, size=(-1, 80)), 1); self.drop = wx.Button(self, label='&Remove from wanted skills'); S.Add(self.drop, 0, wx.ALL, 6)
        self.train = put('Raise personas in &level so they learn a wanted skill:', lambda: wx.Choice(self, choices=[t for t, _ in self.TRAIN])); self.train.SetSelection([n for _, n in self.TRAIN].index(train))
        b = wx.StdDialogButtonSizer(); self.go = wx.Button(self, wx.ID_OK, '&Find a plan'); b.AddButton(self.go); b.AddButton(wx.Button(self, wx.ID_CANCEL)); b.Realize(); S.Add(b, 0, wx.ALL, 8)
        self.all = sorted((s for s in (int(k) for k in R.data['skill_names']) if s not in self.own and (s in self.late or R.can_inherit(target, s))), key=lambda s: R.skill(s).lower())
        self.find.Bind(wx.EVT_TEXT, lambda e: self.fill()); self.which.Bind(wx.EVT_CHOICE, lambda e: self.fill()); self.add.Bind(wx.EVT_BUTTON, self.on_add); self.drop.Bind(wx.EVT_BUTTON, self.on_drop); self.go.Bind(wx.EVT_BUTTON, self.on_ok)
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, self.on_add); self.list.Bind(wx.EVT_CHAR_HOOK, lambda e: self.on_add(None) if e.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) else e.Skip()); self.mine.Bind(wx.EVT_KEY_DOWN, lambda e: self.on_drop(None) if e.GetKeyCode() == wx.WXK_DELETE else e.Skip())
        self.fill(); self.show_wanted(); self.SetSizerAndFit(S); self.SetSize((560, 640)); self.find.SetFocus()
    def line(self, s):
        R = self.rules; c = self.carriers.get(s, []); t = ('Wanted: ' if s in self.wanted else '')+R.skill(s)
        if c: t += ', from '+and_list(c if len(c) < 4 else c[:2]+['%d others' % (len(c)-2)])
        if s in self.late: t += ', learns it itself at level %d' % self.late[s] + ('' if R.can_inherit(self.target, s) else ' and cannot be given it')
        return t if c or s in self.late else t+', nobody you have knows it'
    def fill(self):
        q = self.find.GetValue().strip().lower(); keep = self.current(); self.shown = [s for s in self.all if q in self.rules.skill(s).lower() and (self.which.GetSelection() == 1 or s in self.carriers)]
        if q: self.shown.sort(key=lambda s: not self.rules.skill(s).lower().startswith(q))
        self.list.Set([self.line(s) for s in self.shown] or ['Nothing matches']); self.list.SetSelection(self.shown.index(keep) if keep in self.shown and not q else 0); t = 'S&kill list, %d shown:' % len(self.shown); self.list.head.SetLabel(t); self.list.SetName(t.replace('&', '').rstrip(':'))
    def current(self): k = self.list.GetSelection() if getattr(self, 'shown', None) else -1; return self.shown[k] if 0 <= k < len(self.shown) else None
    def show_wanted(self, k=0): self.mine.Set([self.rules.skill(s) for s in self.wanted] or ['None yet']); self.mine.SetSelection(min(max(k, 0), self.mine.GetCount()-1)); t = '&Wanted skills, %d of %d:' % (len(self.wanted), self.most); self.mine.head.SetLabel(t); self.mine.SetName(t.replace('&', '').rstrip(':'))
    def toggle(self):
        """adds the selected skill, or takes it off again; returns a message if that is not possible"""
        s = self.current()
        if s is None: return 'Pick a skill in the skill list first.'
        if s in self.wanted: self.wanted.remove(s)
        elif len(self.wanted) >= self.most: return '%s can be given %d skills at most. Remove one first.' % (self.rules.name(self.target), self.most)
        else: self.wanted.append(s)
        k = self.list.GetSelection(); self.list.SetString(k, self.line(s)); self.list.SetSelection(k); self.show_wanted(len(self.wanted)-1)
    def tell(self, text): text and wx.MessageBox(text, 'Skills', wx.OK | wx.ICON_INFORMATION, self)
    def on_add(self, e): self.tell(self.toggle())
    def on_drop(self, e):
        k = self.mine.GetSelection()
        if self.wanted and k >= 0: self.wanted.pop(k); self.show_wanted(k); self.fill()
    def on_ok(self, e): e.Skip() if self.wanted else self.tell('Add at least one skill first.')
    def values(self): return list(self.wanted), self.TRAIN[self.train.GetSelection()][1]


class ByHand(wx.Dialog):
    """one persona typed in by the user: which, its level and, if wanted, its skills. place: number in the list when changing one"""
    def __init__(self, parent, who=None, level=None, skills=None, place=None):
        super().__init__(parent, title='Change a persona' if place is not None else 'Add a persona by hand', style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER); S = wx.BoxSizer(wx.VERTICAL); R = self.rules = parent.rules; self.guess = parent.guess; self.found_by = parent.found_by; self.secret = parent.hidden_ids() | {i for i in parent.gated() if not parent.names_shown()}; self.place = place; self.taken = {i for n, (i, _) in enumerate(parent.roster) if n != place}
        def put(text, make, grow=0): t = wx.StaticText(self, label=text); S.Add(t, 0, wx.LEFT | wx.TOP, 8); c = make(); c.SetName(text.replace('&', '').rstrip(':')); S.Add(c, grow, wx.EXPAND | wx.ALL, 5); c.head = t; return c
        self.all = sorted((i for i in R.p if i not in self.taken), key=lambda i: R.name(i).lower()); self.shown = []
        self.find = put('&Search for a persona:', lambda: wx.TextCtrl(self)); self.list = put('&Persona list:', lambda: wx.ListBox(self, size=(-1, 110)), 2)
        if self.secret: S.Add(wx.StaticText(self, label='Personas that have to be unlocked are not listed. Type at least 3 letters of the name to find one.'), 0, wx.LEFT, 8)
        self.level = put('Its &level now:', lambda: wx.TextCtrl(self))
        b = wx.StdDialogButtonSizer(); self.go = wx.Button(self, wx.ID_OK, '&OK, save this persona'); self.go.SetDefault(); b.AddButton(self.go); b.AddButton(wx.Button(self, wx.ID_CANCEL)); b.Realize(); S.Add(b, 0, wx.ALL, 8)
        S.Add(wx.StaticText(self, label='Skills are optional. If you change nothing below, it gets the skills it learns by that level.'), 0, wx.LEFT, 8)
        self.has = put('Skills it &has:', lambda: wx.ListBox(self, size=(-1, 90)), 1); self.drop = wx.Button(self, label='&Remove this skill'); S.Add(self.drop, 0, wx.ALL, 5)
        self.word = put('&Find a skill to add:', lambda: wx.TextCtrl(self)); self.pool = put('S&kill list:', lambda: wx.ListBox(self, size=(-1, 90)), 1); self.plus = wx.Button(self, label='&Add this skill'); S.Add(self.plus, 0, wx.ALL, 5)
        learned = {s for x in R.p.values() for _, s in x['learns']}; self.names = sorted((s for s in map(int, R.data['skill_names']) if R.data['skill_rank'][s] or s in learned or s in (skills or ())), key=lambda s: R.skill(s).lower()); self.own = skills is not None; self.skills = list(skills or ()); self.who = who
        self.find.Bind(wx.EVT_TEXT, lambda e: self.fill()); self.list.Bind(wx.EVT_LISTBOX, lambda e: self.pick()); self.level.Bind(wx.EVT_TEXT, lambda e: self.fresh()); self.word.Bind(wx.EVT_TEXT, lambda e: self.words()); self.plus.Bind(wx.EVT_BUTTON, lambda e: self.tell(self.add())); self.drop.Bind(wx.EVT_BUTTON, lambda e: self.remove()); self.go.Bind(wx.EVT_BUTTON, self.on_ok)
        self.pool.Bind(wx.EVT_CHAR_HOOK, lambda e: self.tell(self.add()) if e.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) else e.Skip()); self.has.Bind(wx.EVT_KEY_DOWN, lambda e: self.remove() if e.GetKeyCode() == wx.WXK_DELETE else e.Skip())
        self.fill(); self.words(); self.level.ChangeValue(str(level or (R.p[self.who]['level'] if self.who else ''))); self.fresh(); self.SetSizerAndFit(S); self.SetSize((520, 700)); (self.level if who else self.find).SetFocus()
    def fill(self):
        R = self.rules; q = self.find.GetValue().strip().lower(); self.shown = [i for i in self.all if (self.found_by(i, q) or i == self.who if i in self.secret else q in R.describe(i).lower())]
        if q: self.shown.sort(key=lambda i: not R.name(i).lower().startswith(q))
        self.list.Set([R.describe(i) for i in self.shown] or ['Nothing matches']); self.list.SetSelection(self.shown.index(self.who) if not q and self.who in self.shown else 0); t = '&Persona list, %d shown:' % len(self.shown); self.list.head.SetLabel(t); self.list.SetName(t.replace('&', '').rstrip(':')); self.pick()
    def pick(self):
        k = self.list.GetSelection(); i = self.shown[k] if 0 <= k < len(self.shown) else None
        if i != self.who: self.who = i; self.own = False; self.level.ChangeValue(str(self.rules.p[i]['level']) if i else ''); self.fresh()
    def number(self): v = self.level.GetValue().strip(); return int(v) if v.isdigit() and 1 <= int(v) <= 99 else None
    def fresh(self):
        """the skills it learns by its level, until the user changes them"""
        if not self.own: self.skills = list(self.guess(self.who, self.number() or 0)) if self.who else []
        self.show()
    def show(self, k=0): self.has.Set([self.rules.skill(s) for s in self.skills] or ['None']); self.has.SetSelection(min(max(k, 0), self.has.GetCount()-1)); t = 'Skills it &has, %d of 8:' % len(self.skills); self.has.head.SetLabel(t); self.has.SetName(t.replace('&', '').rstrip(':'))
    def words(self):
        q = self.word.GetValue().strip().lower(); self.found = [s for s in self.names if q in self.rules.skill(s).lower()]
        if q: self.found.sort(key=lambda s: not self.rules.skill(s).lower().startswith(q))
        self.pool.Set([self.rules.skill(s) for s in self.found] or ['Nothing matches']); self.pool.SetSelection(0)
    def add(self):
        """returns a message if it is not possible"""
        k = self.pool.GetSelection()
        if not 0 <= k < len(self.found): return 'Pick a skill in the skill list first.'
        s = self.found[k]
        if s in self.skills: return 'It already has %s.' % self.rules.skill(s)
        if len(self.skills) >= 8: return 'A persona can have 8 skills at most. Remove one first.'
        self.own = True; self.skills.append(s); self.show(len(self.skills)-1); return None
    def remove(self):
        k = self.has.GetSelection()
        if 0 <= k < len(self.skills): self.own = True; self.skills.pop(k); self.show(k)
    def tell(self, text): text and wx.MessageBox(text, 'Persona', wx.OK | wx.ICON_INFORMATION, self)
    def problem(self): return 'Pick a persona in the persona list first.' if not self.who else 'The level has to be a number from 1 to 99.' if self.number() is None else None
    def on_ok(self, e): self.tell(self.problem()) if self.problem() else e.Skip()
    def values(self): return self.who, self.number(), tuple(self.skills) if self.own else None


class Errands(wx.Dialog):
    """Elizabeth's requests about personas (Persona 3 Reload)"""
    def __init__(self, parent):
        E = parent.rules.data['errands']; self.list = E['list']; super().__init__(parent, title='%s: requests about personas' % E['who'], style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER); S = wx.BoxSizer(wx.VERTICAL); done = parent.errands_done
        S.Add(wx.StaticText(self, label='%d of %d done.' % (len(done), len(self.list)) if parent.was_read else 'Read your personas from the game to see which ones are done.'), 0, wx.ALL, 8)
        S.Add(wx.StaticText(self, label='&Requests:'), 0, wx.LEFT, 8); self.box = wx.ListBox(self, choices=[parent.errand_line(q) for q in self.list], size=(-1, 300)); self.box.SetName('Requests'); S.Add(self.box, 1, wx.EXPAND | wx.ALL, 6)
        self.box.SetSelection(next((k for k, q in enumerate(self.list) if q['id'] not in done and set(q['after']) <= done | {0} and not (q['persona'] and parent.hidden(q['persona']))), 0))
        b = wx.StdDialogButtonSizer(); go = wx.Button(self, wx.ID_OK, '&Find a plan'); go.SetDefault(); b.AddButton(go); b.AddButton(wx.Button(self, wx.ID_CANCEL)); b.Realize(); S.Add(b, 0, wx.ALL, 8); self.SetSizerAndFit(S); self.SetSize((680, 520)); self.box.SetFocus()
    def values(self): return self.list[self.box.GetSelection()]


class Options(wx.Dialog):
    """the settings window"""
    def __init__(self, parent):
        super().__init__(parent, title='Settings'); S = wx.BoxSizer(wx.VERTICAL); self.back = False
        self.names = wx.CheckBox(self, label='&Show the names of locked personas and later requests (may spoil the story)'); self.names.SetValue(parent.names_shown()); S.Add(self.names, 0, wx.ALL, 8)
        self.hand = wx.CheckBox(self, label='&Remember my own level and the personas I add by hand'); self.hand.SetValue(parent.store.flag('remember_personas', True)); S.Add(self.hand, 0, wx.ALL, 8)
        S.Add(wx.StaticText(self, label='Sorting, filters and your other choices are always remembered, separately for each game.'), 0, wx.ALL, 8)
        self.reset = wx.Button(self, label='Reset to &default settings'); S.Add(self.reset, 0, wx.ALL, 8); self.reset.Bind(wx.EVT_BUTTON, self.on_reset); S.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 8); self.SetSizerAndFit(S); self.names.SetFocus()
    def on_reset(self, e):
        if wx.MessageBox('Go back to the normal settings for all games? Personas you added by hand stay.', 'Settings', wx.YES_NO | wx.ICON_QUESTION, self) == wx.YES: self.back = True; self.EndModal(wx.ID_OK)


class Requests(wx.Dialog):
    """what the Velvet Room attendant wants, one line per rank"""
    def __init__(self, parent):
        Q = parent.rules.data['requests']; super().__init__(parent, title='%s: requests (%s)' % (Q['who'], Q['arcana']), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER); S = wx.BoxSizer(wx.VERTICAL); self.list = Q['list']; r = parent.request_rank()
        S.Add(wx.StaticText(self, label='You are at rank %d.' % r if r is not None else 'Your rank is not known. Read your personas from the game to see which request is next.'), 0, wx.ALL, 8)
        S.Add(wx.StaticText(self, label='&Requests:'), 0, wx.LEFT, 8); self.box = wx.ListBox(self, choices=[parent.request_line(q) for q in self.list], size=(-1, 230)); self.box.SetName('Requests'); S.Add(self.box, 1, wx.EXPAND | wx.ALL, 6)
        self.box.SetSelection(next((k for k, q in enumerate(self.list) if r is None or q['rank'] >= r), len(self.list)-1))
        S.Add(wx.StaticText(self, label='Raise personas in &level so they learn a wanted skill:'), 0, wx.LEFT, 8); self.train = wx.Choice(self, choices=[t for t, _ in SkillChoice.TRAIN]); self.train.SetName('Raise personas in level so they learn a wanted skill'); self.train.SetSelection([n for _, n in SkillChoice.TRAIN].index(parent.train)); S.Add(self.train, 0, wx.EXPAND | wx.ALL, 6)
        b = wx.StdDialogButtonSizer(); go = wx.Button(self, wx.ID_OK, '&Find a plan'); go.SetDefault(); b.AddButton(go); b.AddButton(wx.Button(self, wx.ID_CANCEL)); b.Realize(); S.Add(b, 0, wx.ALL, 8); self.SetSizerAndFit(S); self.SetSize((620, 460)); self.box.SetFocus()
    def values(self): return self.list[self.box.GetSelection()], SkillChoice.TRAIN[self.train.GetSelection()][1]


class Frame(wx.Frame):
    def __init__(self, path=None):
        """path: the settings file; None = remember nothing"""
        self.store = Settings(path); d = self.store.data; area = wx.Display(0).GetClientArea(); size = d.get('window'); size = size if type(size) is list and len(size) == 2 else [820, 900]
        super().__init__(None, title='Wildcard Atlas', size=(min(area.width, number(size[0], 780, 9999, 820)), min(area.height, number(size[1], 700, 9999, 900)))); self.ready = False; self.timer = None; self.first_size = tuple(self.GetSize())
        self.which = next((k for k, g in enumerate(GAMES) if g[2].running()), next((k for k, g in enumerate(GAMES) if g[0] == d.get('last_game')), 0)); self.start_game()
        self.build(); self.game.SetSelection(self.which); self.cap.Show(self.rules.ROYAL); self.recall(); self.ready = True; self.show_mine(); self.say(' '.join(x for x in (self.store.news, self.WELCOME, self.recalled()) if x)); self.read.SetFocus()
        if yes(d.get('maximized'), False): self.Maximize()
        self.Bind(wx.EVT_CLOSE, self.on_close); self.SetAcceleratorTable(wx.AcceleratorTable([(wx.ACCEL_NORMAL, wx.WXK_F2, self.options_button.GetId())]))

    # ---------------------------------------------------------------- settings
    def recall(self):
        """put the remembered choices of this game back"""
        g = self.store.game(GAMES[self.which][0]); R = self.rules; pick = lambda name, top: number(g.get(name), 0, top, 0)
        self.show.SetSelection(pick('show', len(SHOW)-1)); self.sort.SetSelection(pick('sort', len(SORT)-1)); a = g.get('arcana'); self.by_arcana.SetSelection(self.arcana_ids.index(a)+1 if type(a) is int and a in self.arcana_ids else 0)
        self.afford.SetValue(yes(g.get('hide_too_expensive'), False)); self.use.SetSelection(pick('use', 1)); self.goal.SetSelection(pick('goal', 1)); self.keep_level = g.get('stay_in_level') if type(g.get('stay_in_level')) is bool else None; self.cap.SetValue(self.keep_level is not False)
        t = g.get('train'); self.train = t if type(t) is int and t in [n for _, n in SkillChoice.TRAIN] else 0; f = g.get('filters'); f = f if type(f) is dict else {}; aff = f.get('elements'); more = self.no_filters(); more['skill'] = words(f.get('skill')); more['trait'] = words(f.get('trait')) if R.ROYAL else ''
        if type(aff) is list and len(aff) == 2 and all(type(x) is list and len(x) == 2 for x in aff): more['aff'] = [(number(x[0], 0, len(R.ELEMENTS)-1, k), number(x[1], 0, len(AFF)-1, 0)) for k, x in enumerate(aff)]
        self.more, self.dlc = more, number(f.get('dlc'), 0, len(DLC_SHOW)-1, 0) if any(R.is_dlc(i) for i in R.p) else 0; self.filter_label()
        if self.store.flag('remember_personas', True):
            for x in g.get('personas') if type(g.get('personas')) is list else ():
                i = x.get('id') if type(x) is dict else None
                if type(i) is not int or i not in R.p or i in [r[0] for r in self.roster] or len(self.roster) >= 12: continue
                self.roster.append((i, number(x.get('level'), 1, 99, R.p[i]['level']))); k = x.get('skills')
                if type(k) is list: self.held_skills[i] = tuple(dict.fromkeys(q for q in k if type(q) is int and str(q) in R.data['skill_names']))[:8]
            self.joker = number(g.get('level'), 1, 99, None); self.level.ChangeValue(str(self.joker or ''))
        self.lock_by_hand()
    def recalled(self):
        n = self.filters_on()+(self.show.GetSelection() > 0)+(self.by_arcana.GetSelection() > 0)+self.afford.GetValue(); L = []
        if self.roster: L.append('%s you added by hand last time %s here.' % (count(len(self.roster), 'persona').capitalize(), 'is' if len(self.roster) == 1 else 'are'))
        if n: L.append('%s from last time %s on.' % (count(n, 'filter').capitalize(), 'is' if n == 1 else 'are'))
        return ' '.join(L)
    def note(self):
        """copy the present choices into the settings"""
        if not self.ready: return
        d = self.store.data; d['last_game'] = GAMES[self.which][0]; g = self.store.game(GAMES[self.which][0]); d['maximized'] = self.IsMaximized()
        if not self.IsMaximized() and not self.IsIconized() and tuple(self.GetSize()) != self.first_size: d['window'] = list(self.GetSize())
        g.update(show=self.show.GetSelection(), sort=self.sort.GetSelection(), arcana=self.arcana_ids[self.by_arcana.GetSelection()-1] if self.by_arcana.GetSelection() > 0 else 0, hide_too_expensive=self.afford.GetValue(), use=self.use.GetSelection(), goal=self.goal.GetSelection(), stay_in_level=self.keep_level, train=self.train,
            filters=dict(skill=self.more['skill'], trait=self.more['trait'], elements=[list(x) for x in self.more['aff']], dlc=self.dlc))
        if not self.store.flag('remember_personas', True): g.pop('personas', None); g.pop('level', None)
        elif not self.was_read: g['personas'] = [dict(id=i, level=l, skills=list(self.held_skills[i]) if i in self.held_skills else None) for i, l in self.roster]; g['level'] = self.joker
    def remember(self):
        """save soon; several changes in a row are saved once"""
        if not self.ready or not self.store.path: return
        self.note()
        if self.timer: self.timer.Stop()
        self.timer = wx.CallLater(700, self.store.save)
    def on_close(self, e):
        if self.timer: self.timer.Stop()
        self.job += 1; self.scan += 1; self.note(); self.store.save(); self.Destroy()
    def on_options(self, e):
        d = Options(self); ok = d.ShowModal() == wx.ID_OK; v = d.back, d.names.GetValue(), d.hand.GetValue(); d.Destroy()
        if ok: self.set_options(*v)
        self.options_button.SetFocus()
    def set_options(self, back, names, hand):
        d = self.store.data
        if back:
            self.note(); self.store.reset(); mine = (self.roster, self.held_skills, self.joker, self.level.GetValue()); self.roster = []; self.held_skills = {}; self.recall(); self.roster, self.held_skills, self.joker, _ = mine; self.level.ChangeValue(mine[3]); self.find.ChangeValue('')
            if self.was_read: self.cap.SetValue(not self.special)
        else: d['show_locked_names'], d['remember_personas'] = names, hand
        self.lock_by_hand(); self.remember(); self.rescan(); self.say('All settings are back to normal.' if back else 'Settings saved.')
    # ---------------------------------------------------------------- hidden names
    def names_shown(self): return self.store.flag('show_locked_names', False)
    def gated(self): return {u['persona'] for u in self.rules.unlocks if u['persona'] in self.rules.p and not self.rules.is_dlc(u['persona'])} | {i for i in self.rules.p if self.rules.p[i]['flags'] & 0x20}
    def hidden_ids(self): return set() if self.names_shown() else {i for i in self.locked if not self.rules.is_dlc(i)} - {i for i, _ in self.roster} - set(self.book)
    def hidden(self, i): return i in self.hidden_ids()
    def found_by(self, i, q):
        """a hidden persona only shows up for someone who already knows its name"""
        return len(q) >= 3 and self.rules.name(i).lower().startswith(q)
    def lock_by_hand(self):
        """without the game we cannot know what is unlocked: personas with a condition count as locked, unless the user wants to see them or has them"""
        if self.was_read: return
        self.locked = set() if self.names_shown() else self.gated()-{i for i, _ in self.roster}; self.rules.set_unavailable(self.locked)
    SECRET = 'This persona is still locked, so its name is hidden. You can show such names in the settings (F2).'
    SECRET_HAND = 'This persona has to be unlocked in the game first, so its name is hidden. If you have it, add it by hand, or show such names in the settings (F2).'

    WELCOME = 'Press the read button to read your personas from the running game (recommended), or type your level and add your personas by hand.'
    def start_game(self):
        """everything back to empty for the chosen game"""
        title, rules, self.reader, self.hero = GAMES[self.which]; self.rules = rules(); self.SetTitle('Wildcard Atlas, ' + title); self.roster = []; self.joker = None; self.locked = set(); self.recipes = {}
        self.book = {}; self.yen = None; self.discount = 0; self.slots = 12; self.special = self.vip = False; self.ranks = {}
        self.was_read = False; self.errands_done = set(); self.held_skills = {}; self.book_skills = {}; self.asked = {}; self.train = 0; self.keep_level = None; self.free = set(); self.more = self.no_filters(); self.dlc = 0; self.job = 0; self.scan = 0; self.scanning = False; self.can = {}; self.shown = []
        self.all = sorted(self.rules.p, key=lambda i: self.rules.name(i).lower())
        self.arcana_ids = sorted({x['arcana'] for x in self.rules.p.values()})

    def on_game(self, e):
        if self.game.GetSelection() == self.which: return
        self.note(); self.ready = False; old = self.which; self.which = self.game.GetSelection()
        if GAMES[self.which][1].TRIPLE:
            try: import numpy
            except ImportError: self.which = old; self.ready = True; self.game.SetSelection(old); return self.say('Persona 4 Golden plans need the Python package numpy, which is not installed.', True)
        self.job += 1; self.scan += 1; jobs = self.job, self.scan; self.start_game(); self.job, self.scan = jobs; self.go.Enable(); self.with_skills.Enable(); self.by_arcana.Set(self.arcana_names()); self.by_arcana.SetSelection(0); self.find.ChangeValue(''); self.level.ChangeValue(''); self.show.SetSelection(0); self.afford.SetValue(False)
        self.filters.SetLabel('Mor&e filters'); self.cap.SetValue(True); self.cap.Show(self.rules.ROYAL); self.panel.Layout(); self.recall(); self.ready = True; self.show_mine(); self.say(' '.join(x for x in (GAMES[self.which][0]+'.', self.WELCOME, self.recalled()) if x))
    def arcana_names(self): return ['All arcana'] + [self.rules.arcana[k] for k in self.arcana_ids]

    # ---------------------------------------------------------------- window
    def build(self):
        p = self.panel = wx.Panel(self); S = wx.BoxSizer(wx.VERTICAL); self.SetMinSize((780, 760))
        def row(*w):
            r = wx.BoxSizer(wx.HORIZONTAL)
            for x in w: r.Add(x, 0, wx.RIGHT, 8)
            S.Add(r, 0, wx.ALL, 6)
        def labelled(text, make, grow):
            S.Add(wx.StaticText(p, label=text), 0, wx.LEFT | wx.TOP, 6); c = make(); c.SetName(text.replace('&', '').rstrip(':')); S.Add(c, grow, wx.EXPAND | wx.ALL, 6); return c
        def choice(text, items):
            r = wx.BoxSizer(wx.HORIZONTAL); r.Add(wx.StaticText(p, label=text), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
            c = wx.Choice(p, choices=items); c.SetName(text.replace('&', '').rstrip(':')); c.SetSelection(0); r.Add(c); return r, c
        g, self.game = choice('&Game:', [x[0] for x in GAMES]); g.Add(wx.StaticText(p, label='Your ow&n level:'), 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT | wx.RIGHT, 8); self.level = wx.TextCtrl(p, size=(50, -1)); self.level.SetMaxLength(2); self.level.SetName('Your own level'); g.Add(self.level); S.Add(g, 0, wx.ALL, 6)
        self.read = wx.Button(p, label='&Read my personas from the game'); row(self.read)
        self.mine = labelled('&My personas:', lambda: wx.ListBox(p, size=(-1, 100)), 2)
        self.hand = wx.Button(p, label='Add a persona &by hand'); self.change = wx.Button(p, label='Change selected persona'); self.remove = wx.Button(p, label='Remo&ve selected persona'); row(self.hand, self.change, self.remove)
        self.find = labelled('&Search for a persona:', lambda: wx.TextCtrl(p), 0)
        a, self.show = choice('S&how:', SHOW)
        b, self.by_arcana = choice('Ar&cana:', self.arcana_names())
        c, self.sort = choice('Sor&t by:', SORT)
        self.afford = wx.CheckBox(p, label='Hide what I cannot pa&y for')
        self.filters = wx.Button(p, label='Mor&e filters'); self.clear = wx.Button(p, label='Clear all f&ilters')
        g = wx.FlexGridSizer(2, 6, 12); g.AddMany([a, b, c, self.afford, self.filters, self.clear]); S.Add(g, 0, wx.ALL, 6)
        self.names_label = wx.StaticText(p, label='&Persona list:'); S.Add(self.names_label, 0, wx.LEFT | wx.TOP, 6)
        self.names = wx.ListBox(p, size=(-1, 130)); S.Add(self.names, 3, wx.EXPAND | wx.ALL, 6)
        self.go = wx.Button(p, label='&Find a plan for this persona'); self.with_skills = wx.Button(p, label='Plan &with chosen skills'); self.add = wx.Button(p, label='&Add to my personas'); self.info = wx.Button(p, label='&Details of this persona'); self.asks = wx.Button(p, label='Velvet Room re&quests'); row(self.go, self.with_skills, self.add, self.info, self.asks)
        one = dict(majorDimension=1, style=wx.RA_SPECIFY_COLS)
        self.use = wx.RadioBox(p, label='&Use', choices=["Only the personas I'm holding", 'My personas and the compendium'], **one)
        self.goal = wx.RadioBox(p, label='C&ompendium plans should have', choices=['The fewest fusions', 'The lowest cost'], **one); row(self.use, self.goal)
        self.cap = wx.CheckBox(p, label="&Keep every fusion within Joker's level (no Special Treatment)"); self.cap.SetValue(True); self.options_button = wx.Button(p, label='Settings (F2)'); row(self.cap, self.options_button)
        self.out = labelled('P&lan:', lambda: wx.TextCtrl(p, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP, size=(-1, 160)), 3)
        p.SetSizer(S); self.CreateStatusBar(); self.go.SetDefault()
        self.options_button.Bind(wx.EVT_BUTTON, self.on_options); self.game.Bind(wx.EVT_CHOICE, self.on_game); self.read.Bind(wx.EVT_BUTTON, self.on_read); self.remove.Bind(wx.EVT_BUTTON, self.on_remove); self.add.Bind(wx.EVT_BUTTON, self.on_add_selected); self.hand.Bind(wx.EVT_BUTTON, self.on_add); self.change.Bind(wx.EVT_BUTTON, self.on_change); self.level.Bind(wx.EVT_TEXT, self.on_level); self.go.Bind(wx.EVT_BUTTON, self.on_go)
        self.filters.Bind(wx.EVT_BUTTON, self.on_filters); self.clear.Bind(wx.EVT_BUTTON, self.on_clear); self.info.Bind(wx.EVT_BUTTON, self.on_info); self.with_skills.Bind(wx.EVT_BUTTON, self.on_skills); self.asks.Bind(wx.EVT_BUTTON, self.on_asks)
        self.find.Bind(wx.EVT_TEXT, lambda e: self.fill()); self.afford.Bind(wx.EVT_CHECKBOX, lambda e: self.fill())
        for w in (self.show, self.by_arcana, self.sort): w.Bind(wx.EVT_CHOICE, lambda e: self.fill())
        for w, ev in ((self.use, wx.EVT_RADIOBOX), (self.goal, wx.EVT_RADIOBOX)): w.Bind(ev, lambda e: self.rescan())
        self.cap.Bind(wx.EVT_CHECKBOX, self.on_cap); self.Bind(wx.EVT_SIZE, lambda e: (e.Skip(), self.remember()))
        self.names.Bind(wx.EVT_KEY_DOWN, self.on_key); self.mine.Bind(wx.EVT_KEY_DOWN, self.on_mine_key)

    def say(self, text, focus=False):
        self.out.SetValue(text); self.out.SetInsertionPoint(0); self.SetStatusText(text.split('\n')[0])
        if focus: self.out.SetFocus()

    def picked(self, box, ids): k = box.GetSelection(); return ids[k] if 0 <= k < len(ids) else None
    def on_key(self, e): self.on_go(None) if e.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) else e.Skip()
    def on_mine_key(self, e): self.on_remove(None) if e.GetKeyCode() == wx.WXK_DELETE else self.on_change(None) if e.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) else e.Skip()

    def on_cap(self, e): self.keep_level = self.cap.GetValue(); self.rescan()

    # ---------------------------------------------------------------- filters and details
    def filters_on(self): m = self.more; return bool(m['skill'])+bool(m['trait'])+sum(1 for _, k in m['aff'] if k)+bool(self.dlc)
    def filter_label(self): n = self.filters_on(); self.filters.SetLabel('Mor&e filters' + (', %d in use' % n if n else ''))
    def no_filters(self): return dict(skill='', trait='', aff=[(0, 0), (1, 0)])
    def set_filters(self, more, dlc):
        again = (dlc == 1) != (self.dlc == 1); self.more, self.dlc = more, dlc; self.filter_label(); self.rescan() if again else self.fill()
    def on_filters(self, e):
        d = Filters(self, self.more, self.dlc)
        if d.ShowModal() == wx.ID_OK: self.set_filters(*d.values()); self.names.SetFocus()
        d.Destroy()
    def on_clear(self, e):
        self.find.ChangeValue(''); self.show.SetSelection(0); self.by_arcana.SetSelection(0); self.afford.SetValue(False); self.set_filters(self.no_filters(), 0); self.say('All filters cleared. %d personas shown.' % len(self.shown))
    def learned(self, i): b = self.rules.p[i]['level']; return ['%s%s' % (self.rules.skill(s), ' at level %d' % (b+w) if w else '') for w, s in self.rules.p[i]['learns']]
    def matches(self, i):
        R = self.rules; m = self.more
        if m['skill'] and not any(m['skill'].lower() in R.skill(s).lower() for _, s in R.p[i]['learns']): return False
        if m['trait'] and m['trait'].lower() not in R.trait(i).lower(): return False
        if any(not AFF_TEST[k](R.affinity(i, e)) for e, k in m['aff']): return False
        return self.dlc == 0 or R.is_dlc(i) == (self.dlc == 2)
    def on_info(self, e):
        i = self.picked(self.names, self.shown)
        if i is None: return self.say('Pick a persona in the persona list first.', True)
        if self.hidden(i) and not self.found_by(i, self.find.GetValue().strip().lower()): return self.say(self.SECRET if self.was_read else self.SECRET_HAND, True)
        R = self.rules; x = R.p[i]; by = {}
        for k, n in enumerate(R.ELEMENTS): by.setdefault(R.affinity(i, k), []).append(n)
        L = [R.describe(i) + ('. DLC.' if R.is_dlc(i) else '.'), 'Strength %d, magic %d, endurance %d, agility %d, luck %d.' % tuple(x['stats'])]
        L += ['%s: %s.' % (a.capitalize(), ', '.join(by[a])) for a in ('weak', 'resist', 'null', 'repel', 'drain') if a in by] + ([] if not R.ROYAL else ['Trait: %s.' % R.trait(i)]) + ['Skills it learns:'] + self.learned(i)
        if i in self.book and i not in self.free: L += ['', 'In your compendium at level %d, %s yen.' % (self.book[i][0], yen(self.book[i][1]))]
        if i in self.free: L += ['', 'DLC you own but have not summoned yet. The first summon is free.']
        ways = sum(1 for s in R.special if s['result'] == i); L += ['Made with a special recipe.'] if ways else []
        self.say('\n'.join(L), True)

    # ---------------------------------------------------------------- searching
    def fee(self, i):
        """Special Treatment fee for making this persona"""
        if not self.joker: return 0
        x = self.rules.p[i]; r = max([self.ranks.get(c, 0) for c in self.rules.data['confidants'].get(str(x['arcana']), [])] or [0])
        return self.rules.over_level_fee(x['level'], self.joker, r, self.vip)

    def options(self):
        """everything a search needs, copied so it can run in the background"""
        ready = dict(self.recipes); cap = self.joker if self.joker and (self.cap.GetValue() or not self.rules.ROYAL) else 99
        now = cap if self.special or self.vip or not self.joker else self.joker  # what is really possible today
        book = {i: v for i, v in self.book.items() if self.dlc != 1 or not self.rules.is_dlc(i)}
        return dict(roster=list(self.roster), book=book, free=set(self.free) & set(book), both=self.use.GetSelection() == 1, cheap=self.goal.GetSelection() == 1, discount=self.discount,
                    cap=cap, now=now, ok=lambda s: ready.get(s['result'], True), fees={i: self.fee(i) for i in self.rules.p})

    def search(self, o, target, cap, cancelled=lambda: False):
        fee = o['fees'].__getitem__; n = len(o['roster'])
        if o['both']:
            book = lambda cheap: planner.plan_compendium(self.rules, o['roster'], o['book'], target, cap, o['ok'], cheap, o['discount'], fee, free=o['free'])
            r = book(o['cheap'])
            if r and target and o['cheap']: q = book(False); r = q if q and q.yen < r.yen else r  # now and then the short plan is the cheap one
            return r
        return planner.plan_roster(self.rules, o['roster'], target, cap, max_used=n if n <= 8 else 6 if target else 5, recipe_ok=o['ok'], cancelled=cancelled, fee=fee)

    def rescan(self):
        """work out in the background everything that can be made with the current settings"""
        self.scan += 1; me = self.scan; o = self.options(); self.scanning = True; self.can = {}; self.fill()
        def run():
            try:
                f = o['fees']; r = self.search(o, None, o['now'], lambda: me != self.scan) or {}
                out = {i: (len(q.todo), q.yen) if o['both'] else (len(q.order()), sum(f[x.result] for x in q.order())) for i, q in r.items()}
            except Exception: out = {}
            wx.CallAfter(self.scanned, me, out)
        threading.Thread(target=run, daemon=True).start()

    def scanned(self, me, out):
        if self and me == self.scan: self.scanning = False; self.can = out; self.fill()

    # ---------------------------------------------------------------- lists
    def line(self, i, held):
        if self.hidden(i) and not self.found_by(i, self.find.GetValue().strip().lower()): x = self.rules.p[i]; return 'Locked persona, %s, level %d, name hidden' % (self.rules.arcana[x['arcana']], x['level'])
        t = self.rules.describe(i)
        if i in held: t += ', you are holding it'
        elif i in self.free: t += ', DLC you own, first summon free'
        elif i in self.book: t += ', in your compendium, %s yen' % yen(self.book[i][1])
        if i in self.can and i not in held: n, y = self.can[i]; t += ', ' + count(n, 'fusion') + (', %s yen' % yen(y) if y else '')
        return t + (', still locked' if i in self.locked else '')

    def cost(self, i):
        c = [x for x in (0 if i in self.free else self.book[i][1] if i in self.book else None, self.can[i][1] if i in self.can else None) if x is not None]
        return min(c) if c else None

    def fill(self):
        q = self.find.GetValue().strip().lower(); keep = self.picked(self.names, self.shown); R = self.rules; P = R.p; w = self.show.GetSelection(); held = {x[0] for x in self.roster}
        H = self.hidden_ids(); L = [i for i in self.all if (self.found_by(i, q) or not q if i in H else q in R.describe(i).lower())]; L.sort(key=lambda i: i in H)
        if self.by_arcana.GetSelection() > 0: k = self.arcana_ids[self.by_arcana.GetSelection()-1]; L = [i for i in L if P[i]['arcana'] == k]
        if w in (1, 3): L = [i for i in L if i in self.can and i not in held]
        listed = lambda i: i in self.book and i not in self.free  # owned DLC is offered by the game but not registered yet
        if w in (2, 3): L = [i for i in L if not listed(i)]
        if w == 4: L = [i for i in L if listed(i)]
        L = [i for i in L if self.matches(i)]
        if self.afford.GetValue() and self.yen is not None: L = [i for i in L if i in held or (self.cost(i) is not None and self.cost(i) <= self.yen)]
        last = 10**9; level = lambda i: P[i]['level']
        L.sort(key=[lambda i: 0, lambda i: (P[i]['arcana'], level(i)), level, lambda i: -level(i), lambda i: self.can.get(i, (last, last)),
                    lambda i: (last if self.cost(i) is None else self.cost(i), self.can.get(i, (0, 0))[0])][self.sort.GetSelection()])
        if q: L.sort(key=lambda i: not R.name(i).lower().startswith(q))
        self.shown = L; self.names.Set([self.line(i, held) for i in L] or ['Still working out what you can make' if self.scanning and w in (1, 3) else 'Nothing matches'])
        self.names.SetSelection(L.index(keep) if keep in L and not q else 0)
        t = '&Persona list, %d shown:' % len(L); self.names_label.SetLabel(t); self.names.SetName(t.replace('&', '').rstrip(':')); self.remember()

    def show_mine(self, k=0):
        self.mine.Set(['%s, level %d now' % (self.rules.name(i), l) for i, l in self.roster] or ['Empty']); self.mine.SetSelection(min(max(k, 0), self.mine.GetCount()-1)); self.rescan()

    def on_read(self, e):
        g = None; R = self.rules
        try:
            g = self.reader()
            if not g.supported(R): return self.say('The game was found, but this version of it is not supported yet. You can still add your personas by hand.', True)
            ro = g.roster(); J = g.joker_level(); locked = g.unavailable(R); recipes = {s['result']: g.recipe_ready(s) for s in R.special}; ranks = g.confidants()
            disc = g.discount(); money = g.money(); slots = g.slots(); rows = g.registered(R); book = {i: (l, R.price(sk, st, disc)) for i, (l, sk, st) in rows.items()}; known = {i: tuple(filter(None, v[1])) for i, v in rows.items()}; carry = g.roster_skills(); errands = {q['id'] for q in R.data['errands']['list'] if g.flag(q['done'])} if 'errands' in R.data else set()
            free = g.free_dlc(R) - set(book); reg = len(book); book.update({i: (R.p[i]['level'], R.fresh_price(i, disc)) for i in free}); known.update({i: tuple(R.p[i]['skills']) for i in free})
        except NotRunning as x: return self.say('%s You can still add your personas by hand.' % x, True)
        finally:
            if g and getattr(g, 'h', None): g.close()
        self.roster = [x for x in ro if x[0] in R.p]; self.joker, self.locked, self.recipes, self.ranks, self.discount, self.yen, self.slots, self.book, self.free = J, locked, recipes, ranks, disc, money, slots, book, free
        self.held_skills, self.book_skills = carry, known; self.was_read = True; self.errands_done = errands; self.level.ChangeValue(str(J))
        k = 0 if not R.ROYAL else ranks.get(STRENGTH, 0); self.special = k >= 5; self.vip = k >= 10; self.cap.SetValue(not self.special if self.keep_level is None or not self.special else self.keep_level); R.set_unavailable(locked); self.show_mine()
        if not self.roster: return self.say('The game is running, but you have no personas yet. Load your save first.', True)
        self.say('Read %s and %d in the compendium. %s is level %d and has %s yen. %sNow search for the persona you want.' % (count(len(self.roster), 'persona'), reg, self.hero[0].upper()+self.hero[1:], J, yen(money),
            '' if not R.ROYAL else
            'You have VIP Treatment, so personas above your level are included, with a lower fee. ' if self.vip else 'You have Special Treatment, so personas above your level are included, with their fee. ' if self.special
            else 'Special Treatment is not unlocked yet; it comes with rank 5 of the Strength confidant. ') + (' You can still summon %s for free.' % count(len(free), 'DLC persona') if free else '')); self.find.SetFocus()

    def on_add(self, e, i=None):
        """by hand; i: the persona to start with (the selected one for the lower button)"""
        if len(self.roster) >= 12: return self.say('You can hold 12 personas at most. Remove one first.', True)
        self.ask_persona(ByHand(self, i))
    def on_add_selected(self, e):
        i = self.picked(self.names, self.shown)
        if i is None: return self.say('Pick a persona in the persona list first.', True)
        if self.hidden(i) and not self.found_by(i, self.find.GetValue().strip().lower()): return self.say(self.SECRET if self.was_read else self.SECRET_HAND, True)
        if i in [x[0] for x in self.roster]: return self.say('%s is already in your personas.' % self.rules.name(i))
        self.on_add(e, i)
    def on_change(self, e):
        k = self.mine.GetSelection()
        if not self.roster or k < 0: return self.say('There is no persona to change yet. Add one by hand or read them from the game.', True)
        i, l = self.roster[k]; self.ask_persona(ByHand(self, i, l, self.held_skills.get(i), k))
    def ask_persona(self, d):
        ok = d.ShowModal() == wx.ID_OK; v = d.values() if ok else None; k = d.place; d.Destroy()
        if ok: self.put_persona(v, k)
        self.mine.SetFocus()
    def put_persona(self, v, k=None):
        i, l, skills = v
        if k is None: self.roster.append((i, l)); k = len(self.roster)-1
        else: self.held_skills.pop(self.roster[k][0], None); self.roster[k] = (i, l)
        if skills is None: self.held_skills.pop(i, None)
        else: self.held_skills[i] = skills
        self.lock_by_hand(); self.show_mine(k); self.say('%s, level %d, is in your personas. You have %d.' % (self.rules.name(i), l, len(self.roster)))
    def on_level(self, e):
        v = self.level.GetValue().strip(); n = int(v) if v.isdigit() and 1 <= int(v) <= 99 else None
        if n != self.joker: self.joker = n; self.rescan()

    def on_remove(self, e):
        k = self.mine.GetSelection()
        if self.roster and k >= 0: i, _ = self.roster.pop(k); self.lock_by_hand(); self.show_mine(k); self.say('Removed %s.' % self.rules.name(i))

    # ---------------------------------------------------------------- plans
    def on_go(self, e):
        t = self.picked(self.names, self.shown)
        if t is None: return self.say('No persona matches that search and those filters.', True)
        n = self.rules.name(t); o = self.options(); both = o['both']; cap = o['cap']; level = self.rules.p[t]['level']; no = self.refuse(t, o)
        if no: return self.say(no, True)
        if both and t in o['free']: return self.say('%s is DLC you own. Summon it from the compendium, free the first time, at level %d.' % (n, level), True)
        if both and t in o['book']: return self.say('%s is already in your compendium. Summon it at level %d for %s yen.' % (n, self.book[t][0], yen(self.book[t][1])), True)
        self.start(n, o, lambda stop: self.search(o, t, cap, stop), lambda r: self.done(n, r, o), 'Searching for a way to make %s...' % n)

    def start(self, n, o, work, show, text):
        """run a search in the background, then show its result"""
        self.job += 1; job = self.job; self.go.Disable(); self.with_skills.Disable(); self.say(text, True)
        def run():
            try: r = work(lambda: job != self.job)
            except Exception as x: r = x
            wx.CallAfter(finish, r)
        def finish(r):
            if not self or job != self.job: return
            self.go.Enable(); self.with_skills.Enable()
            self.say('Something went wrong: %r' % r, True) if isinstance(r, Exception) else show(r)
        threading.Thread(target=run, daemon=True).start()

    def refuse(self, t, o):
        """why this persona cannot be planned right now, or None"""
        if self.hidden(t): return self.SECRET if self.was_read else self.SECRET_HAND
        n = self.rules.name(t); both = o['both']; cap = o['cap']; level = self.rules.p[t]['level']
        if t in [x[0] for x in self.roster]: return 'You already have %s. The game does not let you make one you are holding.' % n
        if both and not self.book: return 'I need to read your compendium first. Start the game, load your save and press the first button.'
        if not both and len(self.roster) < 2: return 'You need at least two personas to fuse. Read them from the game or add them by hand.'
        if t in self.locked: return '%s is still locked in your game, or is DLC you do not own.' % n
        if level > cap and not self.rules.ROYAL: return "%s is level %d, above your level %d. %s does not allow that fusion yet." % (n, level, cap, self.rules.data['game'])
        if level > cap: return "%s is level %d, above Joker's level %d. Untick the level box to plan it with Special Treatment.%s" % (n, level, cap, '' if self.special or self.vip else NEEDS if self.was_read else MAYBE)

    def done(self, n, r, o):
        if r: return self.say('\n'.join(self.book_text(n, r, o) if o['both'] else self.held_text(n, r, o)), True)
        L = ['No way to make %s, even with the compendium.' % n if o['both'] else 'No way to make %s from these personas alone.' % n]
        if not o['both'] and len(o['roster']) > 8: L.append('With this many personas I only check chains that use up to 6 of them.')
        if o['cap'] < 99: L.append("Fusions above %s level %d were left out." % ("Joker's" if self.hero == 'Joker' else 'your', o['cap']))
        self.say('\n'.join(L), True)

    # ---------------------------------------------------------------- plans with chosen skills
    LIMIT = 30  # seconds
    def guess(self, i, l):
        """skills of a persona that was added by hand: what it has learned by this level"""
        p = self.rules.p[i]; return tuple(s for w, s in p['learns'] if p['level']+w <= l)[-8:]
    def skill_options(self):
        o = self.options(); o['held'] = [(i, l, self.held_skills[i] if i in self.held_skills else self.guess(i, l)) for i, l in o['roster']]; o['guessed'] = [i for i, _ in o['roster'] if i not in self.held_skills]
        o['known'] = {i: (l, self.book_skills[i], y) for i, (l, y) in o['book'].items() if i in self.book_skills} if o['both'] else {}; C = o['carriers'] = {}
        for i, sk in [(i, sk) for i, _, sk in o['held']]+[(i, v[1]) for i, v in o['known'].items()]:
            for s in sk:
                if self.rules.name(i) not in C.setdefault(s, []): C[s].append(self.rules.name(i))
        return o
    def on_skills(self, e):
        try:
            from . import skills
            if self.rules.TRIPLE: from . import triple
        except ImportError: return self.say('Planning with skills needs the Python package numpy, which is not installed.', True)
        t = self.picked(self.names, self.shown)
        if t is None: return self.say('No persona matches that search and those filters.', True)
        o = self.skill_options(); no = self.refuse(t, o)
        if no: return self.say(no, True)
        now, train = self.asked.get(t, ((), 0)); room = skills.most(self.rules, t)
        if not room: return self.say('%s has no free place for more skills.' % self.rules.name(t), True)
        train = train if t in self.asked else self.train; d = SkillChoice(self, t, o['carriers'], now, train, room); ok = d.ShowModal() == wx.ID_OK; v = d.values(); d.Destroy()
        if ok: self.asked[t] = v; self.train = v[1]; self.remember(); self.plan_skills(t, *v, o)
        else: self.with_skills.SetFocus()
    def request_rank(self): return self.ranks.get(self.rules.data['requests']['link'], 0) if self.was_read else None
    def request_open(self, q):
        """may this request be shown? Later ones are hidden unless the user wants to see them"""
        first = self.rules.data['requests']['list'][0]['rank']; r = self.request_rank(); return self.names_shown() or q['rank'] <= max(r or 0, first)
    def request_line(self, q):
        r = self.request_rank(); R = self.rules
        if not self.request_open(q): return 'Rank %d to %d: %s' % (q['rank'], q['rank']+1, 'not available yet' if r is not None else 'hidden, because your rank is not known')
        t = 'Rank %d to %d: %s with %s' % (q['rank'], q['rank']+1, R.describe(q['persona']), R.skill(q['skill']))
        return t if r is None else t+(', done' if q['rank'] < r else ', this is the next one' if q['rank'] == max(r, self.rules.data['requests']['list'][0]['rank']) else '')
    def errand_text(self, q):
        R = self.rules; n = R.describe(q['persona']) if q['persona'] else 'any persona'
        return {'Skill': lambda: '%s with %s' % (n, R.skill(q['value'])), 'Level': lambda: '%s, level %d or higher' % (n if not q['persona'] else R.name(q['persona']), q['value']), 'Has': lambda: n}[q['kind']]()
    def errand_open(self, q): return self.names_shown() or q['id'] in self.errands_done or set(q['after']) <= self.errands_done | {0} and not (q['persona'] and self.hidden(q['persona']))
    def errand_line(self, q):
        if not self.errand_open(q): return 'Number %d: not available yet' % q['number']
        t = 'Number %d: %s' % (q['number'], self.errand_text(q)); by = {x['id']: x['number'] for x in self.rules.data['errands']['list']}; first = [by[i] for i in q['after'] if i in by and i not in self.errands_done]
        if q['id'] in self.errands_done: return t+', done'
        return t+(', after number %s' % and_list([str(x) for x in first]) if first else '')+(', from %d %s' % (q['day'], MONTHS[q['month']]) if (q['month'], q['day']) not in ((3, 31), (4, 1)) else '')
    def plan_errand(self, q):
        """a plan for one of Elizabeth's requests"""
        if not self.errand_open(q): return self.say('This request is not available yet, so it is hidden. You can show later requests in the settings (F2).', True)
        R = self.rules; t, v = q['persona'], q['value']; o = self.skill_options(); who = R.data['errands']['who']; held = {i: (l, sk) for i, l, sk in o['held']}; good = lambda i, l, sk: (not t or i == t) and (q['kind'] == 'Has' or q['kind'] == 'Level' and l >= v or q['kind'] == 'Skill' and v in sk); want = self.errand_text(q); up = lambda i: 'raise it to level %d' % v
        ready = [i for i, (l, sk) in held.items() if good(i, l, sk)]
        if ready: return self.say('You already have what this request needs: %s. Talk to %s.' % (R.name(ready[0]), who), True)
        book = sorted((y, i) for i, (l, sk, y) in o['known'].items() if good(i, l, sk) and i not in held)
        if book: y, i = book[0]; return self.say('No fusion needed for %s. Summon %s at level %d for %s yen, then talk to %s.' % (want, R.name(i), o['known'][i][0], yen(y), who), True)
        if t and q['kind'] == 'Level' and t in held: return self.say('You have %s at level %d. Now %s.' % (R.name(t), held[t][0], up(t)), True)
        if t:
            no = self.refuse(t, o)
            if no: return self.say(no, True)
            if q['kind'] == 'Skill': return self.plan_skills(t, [v], 0, o, True)
            after = '\n\nThen %s.' % up(t) if q['kind'] == 'Level' and R.p[t]['level'] < v else ''
            if o['both'] and t in o['book']: return self.say('Summon %s at level %d for %s yen.%s' % (R.name(t), o['book'][t][0], yen(o['book'][t][1]), after), True)
            return self.start(R.name(t), o, lambda stop: self.search(o, t, o['cap'], stop), lambda r: (self.done(R.name(t), r, o), r and after and self.say(self.out.GetValue()+after, True)), 'Searching for a way to make %s...' % R.name(t))
        if q['kind'] == 'Level':
            L = sorted((n, y, i) for i, (n, y) in self.can.items() if R.p[i]['level'] >= v and i not in held)
            if L: i = L[0][2]; return self.start(R.name(i), o, lambda stop: self.search(o, i, o['cap'], stop), lambda r: self.done(R.name(i), r, o), 'Searching for a way to make %s...' % R.name(i))
            top = max(held.items(), key=lambda x: x[1][0], default=None); return self.say('Nothing you can make now is level %d or higher.%s' % (v, ' Your highest is %s at level %d; raise it to level %d.' % (R.name(top[0]), top[1][0], v) if top else ''), True)
        try: from . import skills
        except ImportError: return self.say('Planning with skills needs the Python package numpy, which is not installed.', True)
        L = [i for i in self.can if i not in held and (R.can_inherit(i, v) or v in R.p[i]['skills'])]; L.sort(key=lambda i: (v not in R.p[i]['skills'], self.can[i])); best = []; name = 'any persona with '+R.skill(v); fee = o['fees'].__getitem__; k = len(o['held'])
        def work(stop):
            end = time.time()+15; late = lambda: stop() or time.time() > end
            for i in L:
                if late() or best and best[0][0].fusions <= 1: break
                p = skills.plan(R, o['held'], o['known'], i, [v], o['cap'], 0, o['ok'], fee, late, free=o['free']) if o['both'] else skills.plan_held(R, o['held'], i, [v], o['cap'], k if k <= 8 else 6, 0, o['ok'], fee, late)
                if p and (not best or p.fusions < best[0][0].fusions): best[:] = [(p, i)]
            return best[0] if best else None
        def show(r):
            if r: return self.say('\n'.join(self.skill_text('%s with %s' % (R.name(r[1]), R.skill(v)), r[0], o, skills)), True)
            who2 = sorted((R.p[i]['level']+w, R.name(i)) for i in R.p if i not in self.locked for w, s in R.p[i]['learns'] if s == v); self.say('I found no plan for %s.%s' % (name, ' %s is learned by: %s.' % (R.skill(v), ', '.join('%s at level %d' % (m, l) for l, m in who2[:8])) if who2 else ''), True)
        self.start(name, o, work, show, 'Searching for %s...' % name)
    def on_asks(self, e):
        if 'errands' in self.rules.data:
            d = Errands(self); ok = d.ShowModal() == wx.ID_OK; v = d.values(); d.Destroy(); return self.plan_errand(v) if ok else self.asks.SetFocus()
        d = Requests(self); ok = d.ShowModal() == wx.ID_OK; v = d.values(); d.Destroy()
        if ok: self.plan_request(*v)
        else: self.asks.SetFocus()
    def plan_request(self, q, train=0):
        try: from . import skills, triple
        except ImportError: return self.say('Planning with skills needs the Python package numpy, which is not installed.', True)
        if not self.request_open(q): return self.say('This request is not available yet, so it is hidden. You can show later requests in the settings (F2).' if self.was_read else 'Read your personas from the game to see your next request, or show all requests in the settings (F2).', True)
        R = self.rules; t, s = q['persona'], q['skill']; n = R.name(t); o = self.skill_options(); who = R.data['requests']['who']; mine = next((sk for i, _, sk in o['held'] if i == t), None)
        if mine is not None: return self.say('You are already holding %s with %s. %s' % (n, R.skill(s), 'Keep it: %s will ask for it at rank %d.' % (who, q['rank']) if self.request_rank() is not None and q['rank'] > max(self.request_rank(), R.data['requests']['list'][0]['rank']) else 'Talk to %s.' % who) if s in mine else 'You are holding %s, but without %s. The game does not let you make a second one. Use this one up or let it go first.' % (n, R.skill(s)), True)
        no = self.refuse(t, o)
        self.say(no, True) if no else self.plan_skills(t, [s], train, o, True)
    def plan_skills(self, t, wanted, train, o=None, retry=False):
        """retry: if nothing works, allow raising personas in level"""
        from . import skills
        o = o or self.skill_options(); R = self.rules; n = R.name(t); full = '%s with %s' % (n, and_list([R.skill(s) for s in wanted])); late = [False]; fee = o['fees'].__getitem__; k = len(o['held']); most = 5 if R.TRIPLE else 6
        def work(stop, train=train):
            end = time.time()+self.LIMIT
            def halt(): late[0] = late[0] or time.time() > end; return late[0] or stop()
            if R.TRIPLE:
                from . import triple
                if o['both']: return triple.plan(R, o['held'], o['known'], t, wanted, o['cap'], train, o['ok'], fee, halt)
                return (triple.plan_held(R, o['held'], t, wanted, o['cap'], k if k <= 8 else most, train, o['ok'], fee, halt) or [None])[0]
            if o['both']: return skills.plan(R, o['held'], o['known'], t, wanted, o['cap'], train, o['ok'], fee, halt, free=o['free'])
            return skills.plan_held(R, o['held'], t, wanted, o['cap'], k if k <= 8 else 6, train, o['ok'], fee, halt)
        def twice(stop):
            r = work(stop)
            return r if r or not retry or train or late[0] or stop() else work(stop, 10)
        def show(r):
            if r: return self.say('\n'.join(self.skill_text(full, r, o, skills)), True)
            L = ['I stopped after %d seconds without a plan for %s. Try fewer skills.' % (self.LIMIT, full) if late[0] else 'I found no plan for %s%s.' % (full, '' if o['both'] else ' from these personas alone')]
            never = skills.why_not(R, t, wanted)
            for s, l in never: L.append('%s cannot be given %s by fusion' % (n, R.skill(s)) + ('. It learns it itself at level %d.' % l if l else '.'))
            lost = [R.skill(s) for s in wanted if s not in o['carriers']]
            if lost: L.append('None of your personas%s know %s.' % (' or registered ones' if o['both'] else '', and_list(lost)))
            for s in wanted:
                if s in o['carriers']: continue
                who = sorted((R.p[i]['level']+w, R.name(i)) for i in R.p if i not in self.locked and not self.hidden(i) for w, q in R.p[i]['learns'] if q == s)
                if who: L.append('%s is learned by: %s%s.' % (R.skill(s), ', '.join('%s at level %d' % (m, l) for l, m in who[:8]), ' and %d more' % (len(who)-8) if len(who) > 8 else ''))
            if not late[0] and train == 0 and not retry and all(l for _, l in never): L.append('Allowing personas to be raised in level may help.')
            if not o['both'] and k > 8: L.append('With this many personas I only check chains that use up to %d of them.' % most)
            if o['cap'] < 99: L.append("Fusions above %s level %d were left out." % ("Joker's" if self.hero == 'Joker' else 'your', o['cap']))
            self.say('\n'.join(L), True)
        self.start(n, o, twice, show, 'Searching for %s. This can take up to %d seconds...' % (full, self.LIMIT))
    def skill_text(self, full, r, o, skills):
        R = self.rules
        if not r.steps: g = r.goal; return ['%s: no fusion needed. Summon it at level %d for %s yen%s.' % (full, g.level-g.trained, yen(o['known'][g.id][2] if g.id not in o['free'] else 0), ' and raise it to level %d' % g.level if g.trained else '')]
        made = [x.id for x in r.steps]; rows = [q for w in r.rows for q in w]; free = self.slots-len(o['roster'])
        L = ['%s: %s, %s.' % (full, count(r.fusions, 'fusion'), '%s yen for summons' % yen(r.summons) if r.summons else 'no summons needed')]+self.money_text(made, r.fees, r.summons)
        if r.room > free: L.append('You need %s and have %d, so make some room first.' % (count(r.room, 'free persona slot'), free))
        L += ['']+skills.explain(R, r, lambda i: planner.over(self.fee(i)))
        used = [p for p, how, _ in rows if how == 'yours']; level = lambda p: p.level-p.trained
        risk = [p for p in used if self.book.get(p.id, (0,))[0] < level(p) or set(self.book_skills.get(p.id, ())) != set(next(sk for i, _, sk in o['held'] if i == p.id))]
        if used: L += ['', 'This uses up: '+', '.join('%s (level %d)' % (R.name(p.id), level(p)) for p in used)+'.']
        if risk: L.append(('Register these again first, because the compendium has them at another level, with other skills, or not at all: ' if self.was_read else 'If you want to keep them as they are, register them in the compendium first: ')+', '.join(R.name(p.id) for p in risk)+'.')
        guess = [R.name(p.id) for p in used if p.id in o['guessed']]
        if guess: L.append('You added these by hand, so I assumed the skills they learn by level: '+', '.join(guess)+'.')
        L += ['', 'Choose exactly the skills named in each step.' + ('' if not R.ROYAL else ' The plan does not expect a Fusion Alarm.')]
        if o['both'] and o['cheap']: L.append('Plans with skills always look for the fewest fusions, not the lowest cost.')
        return L+self.treasure_text([p.id for p, _, _ in rows])

    def money_text(self, made, fees, summons, about=''):
        L = []; total = fees+summons
        if fees: L.append('Special Treatment fees: %s yen.' % yen(fees) + (' Total with summons: %s%s yen.' % (about, yen(total)) if summons else ''))
        if self.joker and any(self.rules.p[i]['level'] > self.joker for i in made) and not (self.special or self.vip): L.append("This goes above Joker's level, which needs Special Treatment." + (NEEDS if self.was_read else MAYBE))
        if self.yen is not None and total > self.yen: L.append('You have %s yen, so you are short by about %s.' % (yen(self.yen), yen(total-self.yen)))
        return L

    def treasure_text(self, ids):
        return ['', 'Treasure Demon steps depend on current levels. If a persona gains levels when you fuse it, read the game again before that step.'] if any(self.rules.is_treasure(i) for i in ids) else []

    def held_text(self, n, plans, o):
        steps = plans[0].order(); L = ['%s: %s, using %d of your %d personas.%s' % (n, count(len(steps), 'fusion'), len(plans[0].used()), len(o['roster']), ' There are %d plans this short.' % len(plans) if len(plans) > 1 else '')]
        for j, q in enumerate(plans, 1):
            made = [x.result for x in q.order()]
            if len(plans) > 1: L += ['', 'Plan %d:' % j]
            L += self.money_text(made, sum(self.fee(i) for i in made), 0) + planner.explain(self.rules, q, self.fee)
        return L + self.treasure_text([planner.pid(p) for q in plans for s in q.order() for p in s.parts])

    def book_text(self, n, r, o):
        parts = [q for x in r.todo for q in x.parts]; made = [x.result for x in r.todo]; about = 'about ' if any(q[1] == 'buy' and q[0] in made for q in parts) else ''
        L = ['%s: %s, %s.' % (n, count(len(r.todo), 'fusion'), '%s%s yen for summons' % (about, yen(r.summons)) if r.summons else 'no summons needed')] + self.money_text(made, r.fees, r.summons, about)
        free = self.slots-len(o['roster'])
        if r.room > free: L.append('You need %s and have %d, so make some room first.' % (count(r.room, 'free persona slot'), free))
        L += [''] + planner.explain_book(self.rules, r, self.fee)
        used = [q for q in parts if q[1] == 'yours']; risk = [q for q in used if self.book.get(q[0], (0,))[0] < q[2]]
        if used: L += ['', 'This uses up: ' + ', '.join('%s (level %d)' % (self.rules.name(q[0]), q[2]) for q in used) + '.']
        if risk: L.append('Register these again first, because the compendium has them at a lower level or not at all: ' + ', '.join(self.rules.name(q[0]) for q in risk) + '.')
        if about: L += ['', '"About" prices are for personas made in this plan. The real price depends on the skills you pass on. This expects each one to be in the compendium after you make it.']
        return L + self.treasure_text([q[0] for q in parts])


def main():
    app = wx.App(); f = Frame(place()); f.Show(); app.MainLoop()
