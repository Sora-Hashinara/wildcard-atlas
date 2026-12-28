"""Drives the skill dialog and skill plans in the real window. Needs P5R running."""
import sys, os, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
import wx; from atlas.app import Frame, SkillChoice; from atlas import skills as S
app = wx.App(); f = Frame(); f.Show(); bad = []; R = f.rules; K = {v: int(k) for k, v in R.data['skill_names'].items()}; N = {R.name(i): i for i in R.p}
def until(ok):
    t = time.time()
    while not ok() and time.time()-t < 40: wx.Yield(); time.sleep(.01)
    return time.time()-t
def ask(name, *w, train=0): d = until(lambda: not f.scanning); f.plan_skills(N[name], [K[x] for x in w], train); d = until(f.go.IsEnabled); t = f.out.GetValue(); print('>> %s %s, %.1fs\n%s\n' % (name, w, d, t)); return t
f.on_read(None); until(lambda: not f.scanning); f.use.SetSelection(1); f.cap.SetValue(True); f.rescan(); until(lambda: not f.scanning)
print('held:', [(R.name(i), l, [R.skill(s) for s in f.held_skills[i]]) for i, l in f.roster]); bad += ['held skills'] if set(f.held_skills) != {i for i, _ in f.roster} else []
o = f.skill_options(); t = next(i for i in (N['Leanan Sidhe'], N['Phoenix'], N['Lamia']) if i not in f.held_skills); d = SkillChoice(f, t, o['carriers'], (), 0, S.most(R, t)); d.find.SetValue('kouha'); print('dialog:', d.list.GetStrings()[:3], '|', d.list.head.GetLabel())
bad += ['add'] if d.toggle() or 'Wanted' not in d.list.GetStringSelection() else []; print('after adding:', d.list.GetStringSelection(), '|', d.mine.head.GetLabel(), d.mine.GetStrings())
bad += ['take off'] if d.toggle() or d.wanted else []; d.find.SetValue(''); n = len(d.shown); msg = None
for k in range(min(n, 9)): d.list.SetSelection(k); msg = msg or d.toggle()
print('limit message:', msg); bad += ['limit'] if n > S.most(R, t) and not msg else []; d.mine.SetSelection(0); a = len(d.wanted); d.on_drop(None); bad += ['drop'] if len(d.wanted) != a-1 else []
d.which.SetSelection(1); d.fill(); print('every skill it can take:', len(d.shown), 'carried:', n, d.list.GetStrings()[:3]); bad += ['own skill offered'] if any(s in R.p[t]['skills'] for s in d.all) else []
L = [c.GetLabel() for c in d.GetChildren() if '&' in c.GetLabel()]; keys = [x.split('&')[1][0].lower() for x in L]; print('dialog keys', keys, L); bad += ['dialog keys'] if len(keys) != len(set(keys)) else []
print('tab order:', [c.GetName() or c.GetLabel() for c in d.GetChildren() if c.AcceptsFocusFromKeyboard()]); d.Destroy()
a = ask('Leanan Sidhe', 'Kouha', 'Life Drain'); bad += ['plan'] if 'fusion' not in a.split('\n')[0] or 'Kouha' not in a.split('It ends with')[-1] else []
ask('Zouchouten', 'Sledgehammer', 'Dodge Psy', 'Counter'); ask('Lamia', 'Megidolaon'); ask('Lamia', 'Dia', 'Psi', train=10)
f.use.SetSelection(0); f.rescan(); reach = [i for i in f.can] or (until(lambda: not f.scanning), list(f.can))[1]; until(lambda: not f.scanning); some = sorted(f.can, key=lambda i: f.can[i])[:40:13]
for i in some:
    w = next((s for _, _, sk in f.skill_options()['held'] for s in sk if R.can_inherit(i, s) and s not in R.p[i]['skills']), None)
    if w: ask(R.name(i), R.skill(w))
f.roster.append((N['Pixie'], 5)) if N['Pixie'] not in f.held_skills else None; print('added by hand, assumed skills:', [R.skill(s) for s in f.guess(N['Pixie'], 5)])
m = [c.GetLabel().split('&')[1][0].lower() for c in f.GetChildren()[0].GetChildren() if '&' in c.GetLabel()]; print('main window keys', ''.join(m), 'clashes', len(m)-len(set(m)), '| problems', bad); f.Destroy(); sys.exit(bool(bad) or len(m) != len(set(m)))
