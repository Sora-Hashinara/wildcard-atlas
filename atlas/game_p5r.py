"""Reads Joker's personas and unlocks from the running Persona 5 Royal (Steam). Opens the game for reading only; never writes."""
import ctypes, struct
from ctypes import wintypes
EXE = 'P5R.exe'; ROSTER = 0x2851D74; SLOT = 0x30; JOKER_LEVEL = 0x2851D48; FLAGS = 0x2511310; ALIAS = 0x188E4E0; ALIAS_BITS = 0x28DF270; PERSONA_TABLE = 0x2361AB0; BOOK = 0x2855E40; MONEY = 0x28551FC; CONFIDANTS = 0x2865254; GIFTS = 0x28FFC20; STRENGTH = 12
class NotRunning(Exception): pass
class Entry(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('mid', wintypes.DWORD), ('pid', wintypes.DWORD), ('g', wintypes.DWORD), ('p', wintypes.DWORD), ('base', ctypes.c_void_p), ('bsize', wintypes.DWORD), ('h', wintypes.HMODULE), ('module', ctypes.c_wchar*256), ('path', ctypes.c_wchar*260)]
class PEntry(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('u', wintypes.DWORD), ('pid', wintypes.DWORD), ('heap', ctypes.c_size_t), ('mid', wintypes.DWORD), ('threads', wintypes.DWORD), ('ppid', wintypes.DWORD), ('pri', wintypes.LONG), ('flags', wintypes.DWORD), ('exe', ctypes.c_wchar*260)]
k = ctypes.WinDLL('kernel32', use_last_error=True)
k.CreateToolhelp32Snapshot.restype = k.OpenProcess.restype = wintypes.HANDLE; k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]; k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k.CloseHandle.argtypes = [wintypes.HANDLE]; k.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
for f, t in ((k.Process32FirstW, PEntry), (k.Process32NextW, PEntry), (k.Module32FirstW, Entry), (k.Module32NextW, Entry)): f.argtypes = [wintypes.HANDLE, ctypes.POINTER(t)]; f.restype = wintypes.BOOL
def walk(kind, pid, cls, first, nxt):
    s = k.CreateToolhelp32Snapshot(kind, pid); e = cls(); e.size = ctypes.sizeof(cls)
    if s in (None, ctypes.c_void_p(-1).value): return
    try:
        ok = first(s, ctypes.byref(e))
        while ok: yield e; ok = nxt(s, ctypes.byref(e))
    finally: k.CloseHandle(s)
class Game:
    EXE, TITLE, BOOK, ROSTER = EXE, 'Persona 5 Royal', BOOK, ROSTER
    @classmethod
    def running(cls): return any(e.exe.lower() == cls.EXE.lower() for e in walk(2, 0, PEntry, k.Process32FirstW, k.Process32NextW))
    def __init__(self):
        pid = next((e.pid for e in walk(2, 0, PEntry, k.Process32FirstW, k.Process32NextW) if e.exe.lower() == self.EXE.lower()), None)
        if not pid: raise NotRunning('%s is not running.' % self.TITLE)
        self.base = next((e.base for e in walk(0x18, pid, Entry, k.Module32FirstW, k.Module32NextW) if e.module.lower() == self.EXE.lower()), None)
        self.h = k.OpenProcess(0x0410, False, pid)  # read memory and query only
        if not self.h or not self.base: raise NotRunning('%s is running but could not be read.' % self.TITLE)
    def close(self): k.CloseHandle(self.h); self.h = None
    def read(self, a, n):
        b = ctypes.create_string_buffer(n); g = ctypes.c_size_t()
        if not k.ReadProcessMemory(self.h, a, b, n, ctypes.byref(g)) or g.value != n: raise NotRunning('Could not read the game memory.')
        return b.raw
    def supported(self, rules):
        """the persona table must be where we expect it (a game patch can move everything)"""
        t = self.read(self.base+PERSONA_TABLE, 464*14); return all(t[i*14+2] == p['arcana'] and t[i*14+3] == p['level'] for i, p in rules.p.items())
    def flag(self, v):
        for i in range(16):
            key, bit = struct.unpack('<II', self.read(self.base+ALIAS+8*i, 8))
            if key == v: return bool(struct.unpack('<I', self.read(self.base+ALIAS_BITS, 4))[0] & bit)
        sec = v >> 28
        if sec > 5: return False
        p = struct.unpack('<Q', self.read(self.base+FLAGS+16*sec, 8))[0]; i = v & 0xfffffff
        return bool(struct.unpack('<I', self.read(p+4*(i >> 5), 4))[0] >> (i & 31) & 1)
    def slots(self): return 12 if self.flag(0x40000042) else 10 if self.flag(0x40000041) else 8 if self.flag(0x40000040) else 6
    def roster(self):
        out = []
        for i in range(self.slots()):
            f, pid, lv = struct.unpack('<HHB', self.read(self.base+self.ROSTER+SLOT*i, 5))
            if f & 1 and pid: out.append((pid, lv))
        return out
    def roster_skills(self):
        """held personas: id -> skills"""
        rows = [self.read(self.base+self.ROSTER+SLOT*i, SLOT) for i in range(self.slots())]
        return {struct.unpack_from('<H', r, 2)[0]: tuple(s for s in struct.unpack_from('<8H', r, 12) if s) for r in rows if r[0] & 1}
    def record(self, i): return self.read(self.base+self.BOOK+SLOT*i, SLOT)
    def registered(self, rules):
        """compendium: id -> (level, skills, stats)"""
        b = self.read(self.base+self.BOOK, SLOT*(max(rules.p)+1)); out = {}
        for i in rules.p:
            r = b[i*SLOT:i*SLOT+SLOT]
            if r[0] & 1 and struct.unpack_from('<H', r, 2)[0] == i: out[i] = (r[4], struct.unpack_from('<8H', r, 12), tuple(r[28:33]))
        return out
    def free_dlc(self, rules):
        """owned DLC personas whose first, free summon has not been used"""
        p, n = struct.unpack('<QI', self.read(self.base+GIFTS, 12)); b = self.read(p, 8*min(n, 64)); lock = self.unavailable(rules)
        return {i for f, i in (struct.unpack_from('<IH', b, 8*k) for k in range(min(n, 64))) if i in rules.p and i not in lock and not self.flag(f)}
    def discount(self):
        for f, pct in ((0x400000f3, 50), (0x400000f2, 25), (0x400000f1, 15), (0x400000f0, 10)):
            if self.flag(f): return pct
        return 0
    def confidants(self):
        """confidant id -> rank (0 if it is broken off)"""
        b = self.read(self.base+CONFIDANTS, 16*24); out = {}
        for i in range(24):
            st, cid, rank = struct.unpack_from('<HHH', b, 16*i+4)
            if cid: out[cid] = 0 if st & 3 or (cid == 21 and rank < 10) else rank
        return out
    def money(self): return struct.unpack('<I', self.read(self.base+MONEY, 4))[0]
    def joker_level(self): return self.read(self.base+JOKER_LEVEL, 1)[0]
    def unavailable(self, rules):
        """personas still locked, or DLC not owned (same test as the game: P5R.exe+EE30C0)"""
        out = set()
        for i in rules.p:
            U = [u for u in rules.unlocks if u['persona'] == i]; ok = True
            for u in U:
                if u['kind'] & 1:
                    if not self.flag(u['needs']): ok = False; break
                elif u['kind'] & 2:
                    ok = self.flag(u['needs'])
                    if ok: break
            if not ok: out.add(i)
        return out
    def recipe_ready(self, s): return s['needs'] is None or self.flag(s['needs'])
