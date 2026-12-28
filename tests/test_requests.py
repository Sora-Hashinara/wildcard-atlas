"""Velvet Room requests: the list, plans from starter compendiums (no game needed), and with 'window' the real window on the running game."""
import sys, os, time, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.stdout.reconfigure(encoding='utf-8')
from atlas import rules_p5r, rules_p4g, skills, triple
if 'window' not in sys.argv:
    M, mod = (rules_p4g, triple) if 'p4g' in sys.argv else (rules_p5r, skills); R = M.Rules(); random.seed(2)
    for q in R.data['requests']['list']:
        t, s = q['persona'], q['skill']; top = R.p[t]['level']; pool = [i for i in R.p if R.p[i]['level'] <= top and i != t and R.p[i]['flags'] in (0, 0x80)]; book = {i: (R.p[i]['level'], R.p[i]['skills'], R.fresh_price(i)) for i in random.sample(pool, min(len(pool), 25))}; out = []
        for tr in (0, 10): a = time.time(); p = mod.plan(R, [], book, t, [s], top, tr, cancelled=lambda: time.time()-a > 15); out.append('%s in %.1fs' % ('%d fusions' % p.fusions if p else 'no plan', time.time()-a))
        print('rank %d: %s with %s, can be given it: %s | level cap %d, 25 random: %s, with training: %s' % (q['rank'], R.describe(t), R.skill(s), R.can_inherit(t, s), top, *out))
    sys.exit()
import wx; from atlas.app import Frame, Requests
app = wx.App(); f = Frame(); f.Show()
def until(ok):
    t = time.time()
    while not ok() and time.time()-t < 45: wx.Yield(); time.sleep(.01)
d = Requests(f); print(f.GetTitle(), '|', [c.GetLabel() for c in d.GetChildren() if isinstance(c, wx.StaticText)][0]); d.Destroy(); f.on_read(None); until(lambda: not f.scanning); f.use.SetSelection(1); d = Requests(f); print(d.GetTitle(), '\n'+'\n'.join(d.box.GetStrings()), '\nselected:', d.box.GetStringSelection()); v = d.values(); K = [c.GetLabel().split('&')[1][0].lower() for c in d.GetChildren() if '&' in c.GetLabel()]; print('keys', K); assert len(K) == len(set(K)); d.Destroy(); print('special treatment', f.special)
for q in [v[0]]+[x for x in f.rules.data['requests']['list'] if x != v[0]]:
    a = time.time(); f.plan_request(q); until(f.go.IsEnabled); print('>> %s, %.1fs\n%s\n' % (f.request_line(q), time.time()-a, f.out.GetValue() if q is v[0] else f.out.GetValue().split('\n')[0]))
m = [c.GetLabel().split('&')[1][0].lower() for c in f.panel.GetChildren() if '&' in c.GetLabel()]; print('main keys clash', len(m)-len(set(m))); f.Destroy()
