"""Adding personas by hand in both games, in the real window. No game needed (it never presses the read button)."""
import sys, os, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
import wx; from atlas.app import Frame, ByHand
app = wx.App(); f = Frame(); f.Show(); bad = []
def until(ok):
    t = time.time()
    while not ok() and time.time()-t < 40: wx.Yield(); time.sleep(.01)
def ok(x, name): bad.append(name) if not x else None
for game, who in ((0, ('Berith', 'Eligor', 'Orobas')), (1, ('Slime', 'Pixie', 'Ukobach'))):
    if f.which != game: f.game.SetSelection(game); f.on_game(None)
    R = f.rules; N = {R.name(i): i for i in R.p}; K = {v: int(k) for k, v in R.data['skill_names'].items()}; ok(not f.roster and f.level.GetValue() == '' and f.joker is None, 'clean start'); f.level.SetValue('30'); ok(f.joker == 30, 'own level')
    for n, name in enumerate(who):
        d = ByHand(f); d.find.SetValue(name.lower()); ok(d.who == N[name], 'find '+name); base = list(d.skills)
        if n == 1:
            d.level.SetValue('40'); ok(len(d.skills) >= len(base), 'learns more'); d.level.SetValue('abc'); ok(d.problem(), 'bad level'); d.level.SetValue('25')
        if n == 2:
            d.word.SetValue('tarukaja'); m = d.add() if K['Tarukaja'] not in d.skills else None; ok(m is None and K['Tarukaja'] in d.skills, 'add skill'); ok(d.add(), 'double skill refused'); d.word.SetValue('')
            for k in range(12): d.pool.SetSelection(k); m = d.add()
            ok(len(d.skills) == 8 and 'at most' in m, 'eight at most'); d.has.SetSelection(7); d.remove(); ok(len(d.skills) == 7, 'remove skill')
        v = d.values(); print(name, v[1], [R.skill(s) for s in d.skills], 'typed' if v[2] else 'assumed', '|', d.has.head.GetLabel()); ok((v[2] is not None) == (n == 2), 'typed or assumed'); d.Destroy(); f.put_persona(v)
    print('  ', f.mine.GetStrings(), '|', f.out.GetValue()); d = ByHand(f); ok(N[who[0]] not in d.all, 'no doubles'); keys = [c.GetLabel().split('&')[1][0].lower() for c in d.GetChildren() if '&' in c.GetLabel()]; print('   dialog keys', keys); ok(len(keys) == len(set(keys)), 'dialog keys'); d.Destroy()
    i, l = f.roster[2]; d = ByHand(f, i, l, f.held_skills.get(i), 2); ok(d.who == i and len(d.skills) == 7 and d.level.GetValue() == str(l), 'change keeps values'); d.level.SetValue('33'); ok(len(d.skills) == 7, 'typed skills stay'); v = d.values(); d.Destroy(); f.put_persona(v, 2); ok(f.roster[2] == (i, 33) and len(f.roster) == 3, 'changed')
    f.use.SetSelection(0); f.rescan(); until(lambda: not f.scanning); print('   can be made:', len(f.can), 'highest level', max([R.p[x]['level'] for x in f.can] or [0])); ok(f.can and all(R.p[x]['level'] <= 30 for x in f.can), 'own level respected')
    t = min(f.can, key=lambda x: f.can[x]); s = next((q for q in f.held_skills[i] if R.can_inherit(t, q) and q not in R.p[t]['skills']), None)
    if s: f.plan_skills(t, [s], 0); until(f.go.IsEnabled); print('  ', f.out.GetValue().replace('\n', ' | ')[:420])
    d = __import__('atlas.app', fromlist=['Requests']).Requests(f); ok('not known' in [c.GetLabel() for c in d.GetChildren()][0], 'rank unknown by hand'); d.Destroy()
    if game == 0: f.show.SetSelection(0); f.find.SetValue('Horus'); f.on_go(None); until(f.go.IsEnabled); print('  ', f.out.GetValue()[:200]); f.find.SetValue('')
m = [c.GetLabel().split('&')[1][0].lower() for c in f.panel.GetChildren() if '&' in c.GetLabel()]; print('main keys', ''.join(m), 'clashes', len(m)-len(set(m)), '| tab order', [c.GetLabel() or c.GetName() for c in f.panel.GetChildren() if c.AcceptsFocusFromKeyboard()][:8], '| problems', bad); f.Destroy(); sys.exit(bool(bad) or len(m) != len(set(m)))
