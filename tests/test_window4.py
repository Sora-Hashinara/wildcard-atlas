"""Drives the window with Persona 4 Golden. Needs P4G running."""
import sys, os, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
import wx; from atlas.app import Frame, SkillChoice, Filters; from atlas import skills as S
app = wx.App(); f = Frame(); f.Show(); bad = []
def until(ok):
    t = time.time()
    while not ok() and time.time()-t < 45: wx.Yield(); time.sleep(.01)
    return time.time()-t
def settle(): return until(lambda: not f.scanning)
def plan(x): f.show.SetSelection(0); f.by_arcana.SetSelection(0); f.find.SetValue(x); f.on_go(None); d = until(f.go.IsEnabled); return '(%.1fs) ' % d+f.out.GetValue()
def ask(i, w, train=0): settle(); f.plan_skills(i, w, train); d = until(f.go.IsEnabled); t = f.out.GetValue(); print('>> %s, %.1fs\n%s\n' % (f.rules.name(i), d, t)); return t
print('starts with', f.game.GetStringSelection(), '|', f.GetTitle(), '| level box shown', f.cap.IsShown()); bad += [] if f.game.GetSelection() == 1 and not f.cap.IsShown() else ['start']
f.on_read(None); settle(); R = f.rules; print(f.out.GetValue()); K = {v: int(k) for k, v in R.data['skill_names'].items()}; N = {R.name(i): i for i in R.p}
for use in (0, 1):
    f.find.SetValue(''); f.use.SetSelection(use); f.rescan(); print('##', f.use.GetStringSelection(), 'scan %.1fs' % settle(), 'can be made:', len(f.can)); f.show.SetSelection(1); f.sort.SetSelection(4); f.fill(); print([f.names.GetString(k) for k in range(3)]); miss = 0
    for i in [i for i in f.shown][::12]:
        head = plan(R.describe(i)).split(') ', 1)[1].split('\n')[0]; miss += '%s: %d fusion' % (R.name(i), f.can[i][0]) not in head
    print('  listed but planned differently', miss); bad += ['list'] if miss else []
for x in ('Mahakala', 'Isis', 'Yoshitsune', 'Lucifer', 'Izanagi-no-Okami', 'Pixie'): print('>>', x, '->', plan(x)[:1500], '\n')
f.goal.SetSelection(1); f.rescan(); settle(); print('cheapest Shiva ->', plan('Shiva')[:900]); f.goal.SetSelection(0); f.rescan(); settle()
o = f.skill_options(); t = N['Odin']; d = SkillChoice(f, t, o['carriers'], (), 0, S.most(R, t)); print('dialog:', len(d.shown), d.list.GetStrings()[:3], d.mine.head.GetLabel()); d.Destroy()
a = ask(t, [K['Ziodyne'], K['Mind Charge']] if R.can_inherit(t, K['Mind Charge']) else [K['Ziodyne']]); c = sorted((s for s in o['carriers'] if R.can_inherit(N['Shiva'], s)), key=lambda s: len(o['carriers'][s])); ask(N['Shiva'], c[:4]); f.use.SetSelection(0); f.rescan(); settle(); h = [s for _, _, sk in f.skill_options()['held'] for s in sk if R.can_inherit(t, s) and s not in R.p[t]['skills']]; ask(t, h[:2])
g = Filters(f, dict(f.no_filters(), aff=[(5, 1), (6, 3)]), 0); L = [c.GetPrevSibling().GetLabel() for c in g.GetChildren() if isinstance(c, (wx.Choice, wx.TextCtrl))]; print('filters:', L, g.values()); g.Destroy(); f.find.SetValue(''); f.set_filters(dict(f.no_filters(), aff=[(5, 1), (6, 3)]), 0); print('light and dark filter:', len(f.shown)); f.on_clear(None)
f.find.SetValue('Alice'); f.on_info(None); print(f.out.GetValue().replace('\n', ' | '))
f.game.SetSelection(0); f.on_game(None); settle(); print('switched:', f.GetTitle(), len(f.shown), 'level box', f.cap.IsShown(), '|', f.out.GetValue()); bad += [] if len(f.shown) == 232 and f.cap.IsShown() and not f.roster else ['switch']; f.on_read(None); print(f.out.GetValue())
f.game.SetSelection(1); f.on_game(None); settle(); bad += [] if len(f.shown) == 205 else ['back']
m = [c.GetLabel().split('&')[1][0].lower() for c in f.panel.GetChildren() if '&' in c.GetLabel()]; print('keys', ''.join(m), 'clashes', len(m)-len(set(m)), '| problems', bad); f.Destroy(); sys.exit(bool(bad) or len(m) != len(set(m)))
