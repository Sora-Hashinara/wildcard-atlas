"""Drives the real window: reads the game, filters, sorting, plans, manual list, error messages, names and keys. Needs P5R running."""
import sys, os, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import wx; from atlas.app import Frame, SHOW
app = wx.App(); f = Frame(); f.Show(); bad = []
def until(ok):
    t = time.time()
    while not ok() and time.time()-t < 40: wx.Yield(); time.sleep(.01)
    return time.time()-t
def settle(): return until(lambda: not f.scanning)
def view(show=0, sort=0, arc=0, find='', pay=False, n=3):
    f.show.SetSelection(show); f.sort.SetSelection(sort); f.by_arcana.SetSelection(arc); f.afford.SetValue(pay); f.find.SetValue(find); f.fill(); I = list(f.shown); held = {x[0] for x in f.roster}
    if n: print('  [%s | %s | %s%s] %d ->' % (f.show.GetStringSelection(), f.by_arcana.GetStringSelection(), f.sort.GetStringSelection(), ' | payable' if pay else '', len(I)), [f.names.GetString(i) for i in range(min(n, f.names.GetCount()))])
    if show in (1, 3) and any(i not in f.can or i in f.locked or i in held for i in I) or show in (2, 3) and any(i in f.book and i not in f.free for i in I) or show == 4 and any(i not in f.book or i in f.free for i in I): bad.append((show, sort))
    return I
def plan(x): f.show.SetSelection(0); f.by_arcana.SetSelection(0); f.afford.SetValue(False); f.sort.SetSelection(0); f.find.SetValue(x); f.on_go(None); until(f.go.IsEnabled); return f.out.GetValue()
settle(); print(plan('Pixie').split('\n')[0]); f.on_read(None); print(f.out.GetValue())
for use in (0, 1):
    f.use.SetSelection(use); f.rescan(); print('##', f.use.GetStringSelection(), '| stay within level:', f.cap.GetValue(), '| scan %.2fs' % settle())
    for show in range(5): view(show, 4, n=1)
    for sort in range(6): view(1, sort, n=1)
    view(3, 5, pay=True); view(1, 2, 7)
    miss = 0
    for i in view(1, n=0)[::5]:  # everything in the "can be made now" list must really get a plan with the same number of fusions
        if (f.rules.name(i) + ': %d fusion' % f.can[i][0]) not in plan(f.rules.describe(i)): miss += 1
        view(1, n=0)
    print('  listed as possible but planned differently:', miss); bad += [miss] if miss else []
f.cap.SetValue(True); f.rescan(); settle(); view(1, 3, n=2); f.cap.SetValue(False); f.rescan(); settle()
for x in ('Horus', 'Kodama', 'Alice', 'Jack Frost', 'Black Ooze', 'zzz'): print('>>', x, '->', plan(x).replace('\n', ' | ')[:800])
f.use.SetSelection(0); f.rescan(); settle(); print('>> held only, Kushinada ->', plan('Kushinada').replace('\n', ' | ')[:500])
f.special = False; f.rescan(); settle(); print('>> pretend no Special Treatment ->', plan('Kushinada').replace('\n', ' | ')[:330]); view(1, 3, n=1)
f.special = True; f.use.SetSelection(1); f.rescan(); settle(); none = f.no_filters()
def more(dlc=0, show=0, sort=0, **k): f.set_filters(dict(none, **k), dlc); settle(); print('  more filters', k, 'dlc', dlc, '|', f.filters.GetLabel()); return view(show, sort, n=3)
a = more(skill='megidola'); b = more(trait='ailment'); c = more(aff=[(2, 1), (9, 3)]); d = more(show=1, sort=3, aff=[(0, 2), (1, 0)])
if any(f.rules.affinity(i, 2) not in ('null', 'repel', 'drain') or f.rules.affinity(i, 9) == 'weak' for i in c) or not a or not c: bad.append('filters')
free = sorted(f.free); print('  free DLC:', len(free)); x = more(dlc=2, show=3, sort=2); y = more(dlc=1, show=1, sort=4)
if any(f.rules.is_dlc(i) for i in y) or any(not f.rules.is_dlc(i) for i in x): bad.append('dlc')
f.set_filters(none, 1); settle(); t = plan('Zouchouten'); print('>> no DLC ->', t.replace('\n', ' | ')[:300]); f.set_filters(none, 0); settle()
for q in ('Zouchouten', 'Horus', 'Izanagi (', 'Vishnu'): print('>> with DLC,', q, '->', plan(q).replace('\n', ' | ')[:520])
f.find.SetValue('Jack Frost'); f.on_info(None); print('>> details ->', f.out.GetValue().replace('\n', ' | ')); f.find.SetValue('Raoul'); f.on_info(None); print('>> details ->', f.out.GetValue().replace('\n', ' | ')[-200:])
from atlas.app import Filters
g = Filters(f, dict(none, skill='agi', aff=[(2, 1), (3, 4)]), 1); v = g.values(); print('  dialog gives back', v); bad += [] if v == (dict(none, skill='agi', aff=[(2, 1), (3, 4)]), 1) else ['dialog']
W = [c for c in g.GetChildren() if isinstance(c, (wx.Choice, wx.TextCtrl))]; L = [c.GetPrevSibling().GetLabel() for c in W]; print('  dialog:', L); K = [l.split('&')[1][0].lower() for l in L]; bad += ['dialog keys'] if len(K) != len(set(K)) else []; g.Destroy()
f.show.SetSelection(3); f.on_clear(None); print('  after clear:', len(f.shown), f.out.GetValue()); bad += ['clear'] if len(f.shown) != 232 else []
f.mine.SetSelection(0); f.on_remove(None); settle(); print(f.out.GetValue(), len(f.roster))
def walk(w):
    for c in w.GetChildren():
        if c.AcceptsFocusFromKeyboard() and not isinstance(c, (wx.Panel, wx.RadioButton)): print('  tab stop:', type(c).__name__, '|', c.GetLabel() if isinstance(c, (wx.Button, wx.CheckBox, wx.RadioBox)) else c.GetPrevSibling().GetLabel())
        walk(c)
walk(f); m = [c.GetLabel().split('&')[1][0].lower() for c in f.GetChildren()[0].GetChildren() if '&' in c.GetLabel()]; print('alt keys', ''.join(m), 'clashes', len(m)-len(set(m)), '| problems', bad); f.Destroy(); sys.exit(bool(bad) or len(m) != len(set(m)))
