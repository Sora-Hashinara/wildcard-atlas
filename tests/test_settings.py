"""The settings file and the hidden names, in the real window. Uses a temporary file; no game needed (it pretends none is running)."""
import sys, os, json, time, tempfile, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
import wx; from atlas import app as A, game_p5r, settings; from atlas.app import Frame, ByHand, Options, Requests, Errands, GAMES
run = {'on': None}; game_p5r.Game.running = classmethod(lambda c: c.EXE == run['on']); app = wx.App(); loop = wx.GUIEventLoop(); act = wx.EventLoopActivator(loop); bad = []; path = os.path.join(tempfile.mkdtemp(), 'sub', 'settings.json')
def ok(x, name): print('  ', 'ok ' if x else 'BAD', name); bad.append(name) if not x else None
def pump(s=.05):
    t = time.time()
    while time.time()-t < s:
        while loop.Pending(): loop.Dispatch()
        loop.ProcessIdle(); time.sleep(.005)
def settle(f):
    t = time.time()
    while f.scanning and time.time()-t < 40: pump(.02)
def shut(f): f.Close(); pump()
load = lambda: json.load(open(path, encoding='utf-8'))
print('missing file'); f = Frame(path); f.Show(); settle(f); ok(os.path.exists(path), 'made at once'); ok('damaged' not in f.out.GetValue(), 'no fuss about it')
ok(f.game.GetStringSelection() == 'Persona 5 Royal', 'first game when nothing is known'); R = f.rules; N = {R.name(i): i for i in R.p}
f.sort.SetSelection(3); f.show.SetSelection(2); f.by_arcana.SetSelection(4); a = f.arcana_ids[3]; f.afford.SetValue(True); f.goal.SetSelection(1); f.cap.SetValue(False); f.on_cap(None); f.set_filters(dict(skill='agi', trait='', aff=[(2, 1), (3, 0)]), 1); f.train = 5; f.level.SetValue('42')
f.put_persona((N['Pixie'], 9, (N and tuple(R.p[N['Pixie']]['skills'])))); f.put_persona((N['Berith'], 12, None)); f.SetSize((900, 860)); big = list(f.GetSize()); settle(f); pump(1.2); ok(load()['games']['Persona 5 Royal']['sort'] == 3, 'saved while running, not only on closing')
f.game.SetSelection(2); f.on_game(None); settle(f); ok(f.sort.GetSelection() == 0 and f.show.GetSelection() == 0 and not f.roster and f.level.GetValue() == '', 'other game has its own settings'); f.sort.SetSelection(1); f.fill(); shut(f)
print('second start'); f = Frame(path); f.Show(); settle(f); ok(f.game.GetStringSelection() == 'Persona 3 Reload' and f.sort.GetSelection() == 1, 'opens the last game'); f.game.SetSelection(0); f.on_game(None); settle(f)
ok((f.sort.GetSelection(), f.show.GetSelection(), f.arcana_ids[f.by_arcana.GetSelection()-1], f.afford.GetValue(), f.goal.GetSelection(), f.cap.GetValue(), f.more['skill'], f.more['aff'][0], f.dlc, f.train) == (3, 2, a, True, 1, False, 'agi', (2, 1), 1, 5), 'every choice is back'); ok('3 in use' in f.filters.GetLabel(), 'filter button says so: '+f.filters.GetLabel())
ok(f.roster == [(N['Pixie'], 9), (N['Berith'], 12)] and N['Pixie'] in f.held_skills and N['Berith'] not in f.held_skills and f.joker == 42 and f.level.GetValue() == '42', 'typed personas, skills and own level are back'); print('     says:', f.out.GetValue()); ok(load()['window'] == big, 'window size kept'); 
run['on'] = 'P4G.exe'; shut(f); f = Frame(path); f.Show(); settle(f); ok(f.game.GetStringSelection() == 'Persona 4 Golden', 'a running game comes first'); run['on'] = None
print('hidden names'); R = f.rules; f.show.SetSelection(0); f.find.SetValue(''); L = f.names.GetStrings(); H = f.hidden_ids(); names = [R.name(i) for i in H]; ok(len(H) > 10 and all(n not in t for n in names for t in L if t.startswith('Locked')) and not any(t.startswith(n+' (') for n in names for t in L), '%d names hidden, e.g. %s' % (len(H), L[-1])); ok(L[0].split(' (')[0] == 'Abaddon' or not L[0].startswith('Locked'), 'known names come first')
k = next(i for i in H if R.name(i) == 'Odin'); f.find.SetValue('od'); ok(k not in f.shown, 'two letters do not give it away'); f.find.SetValue('odi'); ok(k in f.shown and 'Odin' in f.names.GetString(f.shown.index(k)), 'typing the name finds it'); f.on_info(None); ok('Odin' in f.out.GetValue(), 'details work then'); f.find.SetValue('')
f.names.SetSelection(len(f.shown)-1); f.on_info(None); ok('hidden' in f.out.GetValue(), 'details refused: '+f.out.GetValue()[:60]); f.on_go(None); ok('hidden' in f.out.GetValue(), 'plan refused')
ok(not any(R.name(i) in f.out.GetValue() for i in H), 'message gives no name'); d = ByHand(f); ok(not any(i in H for i in d.shown), 'add window hides them'); d.find.SetValue('odin'); ok(d.who == k, 'but finds a typed name'); d.Destroy()
d = Requests(f); T = d.box.GetStrings(); ok('Ippon' in T[0] and all('hidden' in t for t in T[1:]), 'requests: '+T[1]); d.Destroy(); f.plan_request(R.data['requests']['list'][4]); ok('Black Frost' not in f.out.GetValue(), 'hidden request refused')
f.put_persona((k, 80, None)); ok(k not in f.hidden_ids() and k not in f.locked and any('Odin' in t for t in f.names.GetStrings()), 'a persona you have is not hidden'); f.mine.SetSelection(0); f.on_remove(None)
f.set_options(False, True, True); settle(f); ok(not f.hidden_ids() and not f.locked and any(t.startswith('Odin') for t in f.names.GetStrings()), 'setting shows the names'); d = Requests(f); ok('Trumpeter' in d.box.GetStrings()[-1], 'and the requests'); d.Destroy(); shut(f); f = Frame(path); f.Show(); settle(f); ok(f.names_shown(), 'remembered')
f.game.SetSelection(2); f.on_game(None); f.set_options(False, False, True); settle(f); d = Errands(f); T = d.box.GetStrings(); ok(any('not available yet' in t for t in T) and not any('Masakado' in t for t in T), 'Reload requests: '+T[-3]); d.Destroy()
print('reset'); f.game.SetSelection(0); f.on_game(None); settle(f); f.set_options(True, False, False); settle(f); ok(f.sort.GetSelection() == 0 and f.show.GetSelection() == 0 and not f.filters_on() and f.train == 0 and f.cap.GetValue() and len(f.roster) == 2 and f.level.GetValue() == '42', 'normal again, typed personas stay'); f.set_options(False, False, False); shut(f); ok('personas' not in load()['games']['Persona 5 Royal'], 'personas forgotten when switched off')
print('damaged files')
for n, t in (('cut off', '{"games": {"Persona 5'), ('empty', ''), ('a list', '[1, 2]'), ('wrong inside', '{"games": 5}'), ('not text', None)):
    open(path, 'wb').write(os.urandom(300) if t is None else t.encode()); f = Frame(path); f.Show(); settle(f); ok('damaged' in f.out.GetValue() and type(load()['games']) is dict and os.path.exists(path+'.damaged'), n); shut(f)
random.seed(1); junk = [None, -1, 99999, 'x', [], {}, True, 3.5, [[9, 9], [9]], '9'*500, [{'id': 5}, 7, {'id': 'a'}, {'id': N['Pixie'], 'level': 900, 'skills': ['a', 99999, 10]}]]; fields = ['show', 'sort', 'arcana', 'hide_too_expensive', 'use', 'goal', 'stay_in_level', 'train', 'filters', 'personas', 'level']
for r in range(12):
    d = {k: random.choice(junk) for k in ('last_game', 'window', 'maximized', 'show_locked_names', 'remember_personas')}; d['maximized'] = False; d['games'] = {g[0]: random.choice([{k: random.choice(junk) for k in fields}]*5+junk) for g in GAMES}; json.dump(d, open(path, 'w'))
    try: f = Frame(path); f.Show(); settle(f); f.game.SetSelection(r % 3); f.on_game(None); settle(f); shut(f); load()
    except Exception as x: ok(False, 'strange values: %r' % x)
ok(True, '12 files with strange values opened')
os.path.exists(path) and os.remove(path); f = Frame(path); ok(settings.Settings(os.path.join('Z:\\', 'no', 'where.json')).save(force=True) is False, 'no crash when it cannot be written'); d = Options(f); K = [c.GetLabel().split('&')[1][0] for c in d.GetChildren() if '&' in c.GetLabel()]; print('settings window keys', K); d.Destroy()
m = [c.GetLabel().split('&')[1][0].lower() for c in f.panel.GetChildren() if '&' in c.GetLabel()]; ok(len(m) == len(set(m)), 'main keys '+''.join(m)); print([c.GetLabel() for c in f.panel.GetChildren() if 'level' in c.GetLabel()]); f.ready = False; f.Destroy(); print('problems', bad); sys.exit(bool(bad))
