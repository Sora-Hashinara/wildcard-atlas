"""Tests the compiled zip like a user: unpacks it, starts it without Python in the path, and works its window from outside. test_exe.py ZIP"""
import ctypes, json, os, subprocess, sys, tempfile, time, zipfile; from ctypes import wintypes as W
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); u = ctypes.windll.user32; u.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, ctypes.c_void_p]; u.SendMessageW.restype = ctypes.c_ssize_t; u.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]; PROC = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM); u.EnumWindows.argtypes = [PROC, W.LPARAM]; u.EnumChildWindows.argtypes = [W.HWND, PROC, W.LPARAM]
folder = os.path.join(tempfile.mkdtemp(), 'My games é'); zipfile.ZipFile(sys.argv[1]).extractall(folder); root = os.path.join(folder, 'Wildcard Atlas'); exe = os.path.join(root, 'Wildcard Atlas.exe'); cfg = os.path.join(root, 'settings.json'); bad = []
def ok(x, name): print('ok ' if x else 'BAD', name); bad.append(name) if not x else None
def text(h): n = u.SendMessageW(h, 14, 0, None); b = ctypes.create_unicode_buffer(n+2); u.SendMessageW(h, 13, n+1, ctypes.cast(b, ctypes.c_void_p)); return b.value
def kind(h): b = ctypes.create_unicode_buffer(99); u.GetClassNameW(h, b, 99); return b.value
def windows(pid):
    out = []
    def f(h, l):
        p = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p)); p.value == pid and u.IsWindowVisible(h) and out.append(h); return True
    u.EnumWindows(PROC(f), 0); return out
def inside(h): out = []; u.EnumChildWindows(h, PROC(lambda c, l: out.append(c) or True), 0); return out
def wait(f, s=40):
    t = time.time()
    while time.time()-t < s:
        r = f()
        if r: return r
        time.sleep(.1)
class App:
    def __init__(s):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith('PYTHON')}; env['PATH'] = r'C:\Windows\System32;C:\Windows'; t = time.time(); s.p = subprocess.Popen([exe], env=env, cwd='C:\\'); s.h = wait(lambda: next((h for h in windows(s.p.pid) if text(h).startswith('Wildcard Atlas,')), None)); s.t = time.time()-t; time.sleep(1.5)
    def label(s, name): return next(c for c in inside(s.h) if text(c).replace('&', '').startswith(name))
    def after(s, name, cls): L = inside(s.h); k = L.index(s.label(name)); return next(c for c in L[k+1:] if cls in kind(c))
    def press(s, name): u.PostMessageW(s.label(name), 0xF5, 0, 0); time.sleep(.3)
    def plan(s): return text(s.after('Plan:', 'dit'))
    def search(s, t): h = s.after('Search for a persona', 'dit'); b = ctypes.create_unicode_buffer(t); u.SendMessageW(h, 12, 0, ctypes.cast(b, ctypes.c_void_p)); u.SendMessageW(u.GetParent(h), 0x111, (0x300 << 16) | (u.GetDlgCtrlID(h) & 0xffff), h); time.sleep(.6)
    def close(s): u.PostMessageW(s.h, 16, 0, 0); return s.p.wait(15)
a = App(); ok(a.h, 'starts, %.1f s, title: %s' % (a.t, a.h and text(a.h))); ok(os.path.exists(cfg), 'settings.json is next to the program'); print('   ', a.plan()[:160]); ok(a.close() == 0, 'closes cleanly')
sys.path.insert(0, here); from atlas import rules_p4g, rules_p5r, rules_p3r
for title, mod, held, want in (('Persona 4 Golden', rules_p4g, ('Clotho', 'Lachesis', 'Atropos'), 'Norn'), ('Persona 5 Royal', rules_p5r, ('Isis', 'Anubis', 'Thoth', 'Horus'), 'Seth'), ('Persona 3 Reload', rules_p3r, ('Eligor', 'King Frost'), 'Hanuman')):
    R = mod.Rules(); N = {R.name(i): i for i in R.p}; json.dump(dict(last_game=title, show_locked_names=True, games={title: dict(personas=[dict(id=N[x], level=R.p[N[x]]['level'], skills=None) for x in held], level=99)}), open(cfg, 'w'))
    a = App(); ok(title in text(a.h), title); a.search(want); a.press('Find a plan'); r = wait(lambda: a.plan().startswith(want+':') and a.plan(), 25); ok(r, 'plan: '+(r or a.plan()).replace('\r\n', ' | ')[:190])
    if title == 'Persona 3 Reload': a.press('Velvet Room'); d = wait(lambda: next((h for h in windows(a.p.pid) if text(h).startswith('Elizabeth')), None), 10); ok(d, 'requests window: '+(text(d) if d else '')); d and u.PostMessageW(d, 16, 0, 0); time.sleep(.5)
    a.press('Read my personas'); r = wait(lambda: 'not running' in a.plan() or a.plan().startswith('Read '), 10); ok(r, 'read button: '+a.plan()[:90]); ok(a.close() == 0, 'closes'); ok(len(json.load(open(cfg, encoding='utf-8'))['games'][title]['personas']) >= len(held), 'personas kept')
print('problems', bad); sys.exit(bool(bad))
