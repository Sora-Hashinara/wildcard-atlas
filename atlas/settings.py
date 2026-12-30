"""Remembers the user's choices in one small text file (JSON). A missing or damaged file is replaced by a new one with the normal settings."""
import json, os, sys
NAME = 'settings.json'
def place():
    """next to the program; if that folder cannot be written, in the user's application data"""
    here = os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # frozen: the compiled program
    try:
        t = os.path.join(here, '.write_test'); open(t, 'w').close(); os.remove(t); return os.path.join(here, NAME)
    except OSError: return os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~'), 'Wildcard Atlas', NAME)
def number(v, low, high, normal): return v if type(v) is int and low <= v <= high else normal
def yes(v, normal): return v if type(v) is bool else normal
def words(v): return v[:60] if type(v) is str else ''
class Settings:
    def __init__(s, path=None):
        """path None: nothing is read or written (used by the tests)"""
        s.path, s.news, s.last, s.data = path, '', None, {'games': {}}
        if not path: return
        try:
            with open(path, encoding='utf-8') as f: d = json.load(f)
            if type(d) is not dict or type(d.get('games', {})) is not dict: raise ValueError
            s.data = d
        except FileNotFoundError: s.save(force=True)
        except (OSError, ValueError, RecursionError):
            try: os.replace(path, path+'.damaged')
            except OSError: pass
            s.news = 'The settings file was damaged, so a new one was made with the normal settings.'; s.save(force=True)
    def game(s, title): g = s.data.setdefault('games', {}).get(title); g = g if type(g) is dict else {}; s.data['games'][title] = g; return g
    def flag(s, name, normal): return yes(s.data.get(name), normal)
    def reset(s):
        """normal settings everywhere; personas typed in by hand stay"""
        keep = {t: {k: g[k] for k in ('personas', 'level') if k in g} for t, g in s.data.get('games', {}).items() if type(g) is dict}; s.data = {'games': keep}
    def save(s, force=False):
        if not s.path: return True
        s.data['about'] = 'Wildcard Atlas settings. You can delete this file; a new one is made.'; t = json.dumps(s.data, ensure_ascii=False, indent=1)
        if t == s.last and not force: return True
        try:
            os.makedirs(os.path.dirname(s.path), exist_ok=True); w = s.path+'.new'
            with open(w, 'w', encoding='utf-8') as f: f.write(t)
            os.replace(w, s.path); s.last = t; return True  # the old file stays whole until the new one is complete
        except OSError: return False
