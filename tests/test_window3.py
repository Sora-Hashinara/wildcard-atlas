"""Drives the window with Persona 3 Reload. Needs P3R running with a save loaded."""
import sys, os, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
import wx; from atlas.app import Frame, SkillChoice, Filters, Errands; from atlas import skills as S
app = wx.App(); f = Frame(); f.Show(); bad = []
def until(ok):
    t = time.time()
    while not ok() and time.time()-t < 45: wx.Yield(); time.sleep(.01)
    return time.time()-t
def settle(): return until(lambda: not f.scanning)
def plan(x): f.show.SetSelection(0); f.by_arcana.SetSelection(0); f.find.SetValue(x); f.on_go(None); d = until(f.go.IsEnabled); return '(%.1fs) ' % d+f.out.GetValue()
print('starts with', f.game.GetStringSelection(), '| level box', f.cap.IsShown()); bad += [] if f.game.GetStringSelection() == 'Persona 3 Reload' and not f.cap.IsShown() else ['start']
f.on_read(None); settle(); R = f.rules; print(f.out.GetValue()); print(f.mine.GetStrings()); N = {R.name(i): i for i in R.p}; K = {v: int(k) for k, v in R.data['skill_names'].items()}
for use in (0, 1):
    f.find.SetValue(''); f.use.SetSelection(use); f.rescan(); print('##', f.use.GetStringSelection(), 'scan %.1fs' % settle(), 'can be made:', len(f.can)); f.show.SetSelection(1); f.sort.SetSelection(3); f.fill(); print([f.names.GetString(k) for k in range(min(4, f.names.GetCount()))]); miss = 0
    for i in list(f.shown)[::4]:
        head = plan(R.describe(i)).split(') ', 1)[1].split('\n')[0]; miss += '%s: %d fusion' % (R.name(i), f.can[i][0]) not in head
    print('  listed but planned differently', miss); bad += ['list'] if miss else []; bad += ['above level'] if any(R.p[i]['level'] > f.joker for i in f.can) else []
for x in ('Black Frost', 'Fortuna', 'King Frost', 'Shiva'): print('>>', x, '->', plan(x)[:900], '\n')
o = f.skill_options(); t = max((i for i in f.can if i not in f.held_skills), key=lambda i: R.p[i]['level']); have = [s for s in o['carriers'] if R.can_inherit(t, s) and s not in R.p[t]['skills']][:2]; f.plan_skills(t, have, 0); print('%.1fs' % until(f.go.IsEnabled), f.out.GetValue(), '\n')
d = Errands(f); print('\n'.join(d.box.GetStrings()[:9]), '\nselected:', d.box.GetStringSelection(), '|', [c.GetLabel() for c in d.GetChildren()][0]); q0 = d.values(); d.Destroy()
for q in R.data['errands']['list']: f.plan_errand(q); until(f.go.IsEnabled); a = f.out.GetValue(); print('>> number', q['number'], '|', a if q is q0 else a.split('\n')[0]); bad += ['errand %d' % q['number']] if 'went wrong' in a else []
g = Filters(f, f.no_filters(), 0); print('filters', [c.GetPrevSibling().GetLabel() for c in g.GetChildren() if isinstance(c, (wx.Choice, wx.TextCtrl))]); g.Destroy(); f.find.SetValue('Jack Frost'); f.on_info(None); print(f.out.GetValue().replace('\n', ' | ')[:400])
m = [c.GetLabel().split('&')[1][0].lower() for c in f.panel.GetChildren() if '&' in c.GetLabel()]; print('keys clash', len(m)-len(set(m)), '| problems', bad); f.Destroy(); sys.exit(bool(bad))
