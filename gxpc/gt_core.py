# -*- coding: utf-8 -*-
"""GOO Smart Tools core: real system functions only. No tkinter here. Python 3.7 compatible."""
import os
import sys
import json
import time
import shutil
import heapq
import ctypes
import platform
import tempfile

IS_WIN = sys.platform.startswith('win')
if IS_WIN:
    from ctypes import wintypes
    import winreg

APP_DIR = 'GOOSmartTools'


# ---------------------------------------------------------------- storage
def data_dir():
    cands = []
    ap = os.environ.get('APPDATA') or os.path.join(os.path.expanduser('~'), '.config')
    cands.append(os.path.join(ap, APP_DIR))
    base = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))
    cands.append(os.path.join(base, 'GOOData'))
    for d in cands:
        try:
            os.makedirs(d, exist_ok=True)
            t = os.path.join(d, '.w')
            with open(t, 'w') as f:
                f.write('1')
            os.remove(t)
            return d
        except Exception:
            continue
    return tempfile.gettempdir()


DATA_DIR = data_dir()
DATA_FILE = os.path.join(DATA_DIR, 'data.json')


def load_data():
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            d = json.load(f)
        if isinstance(d, dict):
            return d
        raise ValueError('not dict')
    except FileNotFoundError:
        return {}
    except Exception:
        try:
            os.replace(DATA_FILE, DATA_FILE + '.bad')
        except Exception:
            pass
        return {}


def save_data(d):
    try:
        tmp = DATA_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, DATA_FILE)
        return True
    except Exception:
        return False


def log_crash(text):
    try:
        with open(os.path.join(DATA_DIR, 'crash.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S') + '\n' + text + '\n')
    except Exception:
        pass


def fmt_size(n):
    n = float(n)
    for u in ('B', 'KB', 'MB', 'GB', 'TB'):
        if n < 1024 or u == 'TB':
            return ('%d %s' % (n, u)) if u == 'B' else ('%.1f %s' % (n, u))
        n /= 1024.0


# ---------------------------------------------------------------- system info
if IS_WIN:
    class _MEMEX(ctypes.Structure):
        _fields_ = [('dwLength', wintypes.DWORD), ('dwMemoryLoad', wintypes.DWORD),
                    ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                    ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                    ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                    ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]

    class _FT(ctypes.Structure):
        _fields_ = [('lo', wintypes.DWORD), ('hi', wintypes.DWORD)]

    class _PE32(ctypes.Structure):
        _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD),
                    ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD),
                    ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', wintypes.DWORD), ('szExeFile', ctypes.c_wchar * 260)]

    class _PMC(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                    ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]

    _k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    _psapi = ctypes.WinDLL('psapi', use_last_error=True)
    _k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    _k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    _k32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PE32)]
    _k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PE32)]
    _k32.OpenProcess.restype = ctypes.c_void_p
    _k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k32.CloseHandle.argtypes = [ctypes.c_void_p]
    _k32.TerminateProcess.argtypes = [ctypes.c_void_p, wintypes.UINT]
    _psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PMC), wintypes.DWORD]
    _psapi.EmptyWorkingSet.argtypes = [ctypes.c_void_p]
    _k32.GetSystemTimes.argtypes = [ctypes.POINTER(_FT), ctypes.POINTER(_FT), ctypes.POINTER(_FT)]
    _k32.GetTickCount64.restype = ctypes.c_ulonglong


def mem_info():
    """(total_bytes, available_bytes) of physical RAM."""
    if IS_WIN:
        m = _MEMEX()
        m.dwLength = ctypes.sizeof(_MEMEX)
        _k32.GlobalMemoryStatusEx(ctypes.byref(m))
        return int(m.ullTotalPhys), int(m.ullAvailPhys)
    try:
        t = a = 0
        for ln in open('/proc/meminfo'):
            if ln.startswith('MemTotal:'):
                t = int(ln.split()[1]) * 1024
            elif ln.startswith('MemAvailable:'):
                a = int(ln.split()[1]) * 1024
        return t, a
    except Exception:
        return 0, 0


def _ft(x):
    return (x.hi << 32) | x.lo


_cpu_prev = {'t': None}


def cpu_percent():
    """CPU load since the previous call (first call returns 0.0)."""
    if IS_WIN:
        i, k, u = _FT(), _FT(), _FT()
        _k32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
        cur = (_ft(i), _ft(k), _ft(u))
    else:
        try:
            p = open('/proc/stat').readline().split()[1:]
            v = [int(x) for x in p]
            idle = v[3] + v[4]
            cur = (idle, sum(v) - idle, 0)
        except Exception:
            return 0.0
    prev = _cpu_prev['t']
    _cpu_prev['t'] = cur
    if not prev:
        return 0.0
    di = cur[0] - prev[0]
    if IS_WIN:
        tot = (cur[1] - prev[1]) + (cur[2] - prev[2])
        busy = tot - di
    else:
        busy = cur[1] - prev[1]
        tot = busy + di
    if tot <= 0:
        return 0.0
    return max(0.0, min(100.0, 100.0 * busy / tot))


def uptime_seconds():
    if IS_WIN:
        try:
            return int(_k32.GetTickCount64() // 1000)
        except Exception:
            return 0
    try:
        return int(float(open('/proc/uptime').read().split()[0]))
    except Exception:
        return 0


def fixed_drives():
    out = []
    if IS_WIN:
        mask = _k32.GetLogicalDrives()
        for i in range(26):
            if mask & (1 << i):
                root = '%s:\\' % chr(65 + i)
                try:
                    if _k32.GetDriveTypeW(ctypes.c_wchar_p(root)) == 3:
                        du = shutil.disk_usage(root)
                        out.append((root, du.total, du.used, du.free))
                except Exception:
                    pass
    else:
        du = shutil.disk_usage('/')
        out.append(('/', du.total, du.used, du.free))
    return out


def cpu_name():
    if IS_WIN:
        try:
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0')
            v = winreg.QueryValueEx(k, 'ProcessorNameString')[0]
            return ' '.join(str(v).split())
        except Exception:
            pass
    return platform.processor() or 'unknown'


def os_name():
    try:
        return platform.platform()
    except Exception:
        return 'Windows'


# ---------------------------------------------------------------- processes
PROTECTED = {'system', 'system idle process', 'registry', 'smss.exe', 'csrss.exe', 'wininit.exe',
             'winlogon.exe', 'services.exe', 'lsass.exe', 'lsm.exe', 'svchost.exe', 'dwm.exe',
             'spoolsv.exe', 'explorer.exe', 'taskhost.exe', 'taskhostw.exe', 'audiodg.exe',
             'conhost.exe', 'sihost.exe', 'fontdrvhost.exe', 'memory compression', 'wudfhost.exe'}


def is_protected(name, pid):
    return pid in (0, 4, os.getpid()) or name.lower() in PROTECTED


def _proc_mem(pid):
    if not IS_WIN:
        try:
            for ln in open('/proc/%d/status' % pid):
                if ln.startswith('VmRSS:'):
                    return int(ln.split()[1]) * 1024
        except Exception:
            pass
        return 0
    h = _k32.OpenProcess(0x1000 | 0x0010, False, pid)
    if not h:
        h = _k32.OpenProcess(0x0400 | 0x0010, False, pid)
    if not h:
        return 0
    try:
        pmc = _PMC()
        pmc.cb = ctypes.sizeof(_PMC)
        if _psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return int(pmc.WorkingSetSize)
    finally:
        _k32.CloseHandle(h)
    return 0


def list_processes():
    """[(pid, name, working_set_bytes)] sorted by memory desc."""
    out = []
    if IS_WIN:
        snap = _k32.CreateToolhelp32Snapshot(0x2, 0)
        if not snap or snap == ctypes.c_void_p(-1).value:
            return out
        try:
            pe = _PE32()
            pe.dwSize = ctypes.sizeof(_PE32)
            ok = _k32.Process32FirstW(snap, ctypes.byref(pe))
            while ok:
                out.append((int(pe.th32ProcessID), pe.szExeFile, _proc_mem(int(pe.th32ProcessID))))
                ok = _k32.Process32NextW(snap, ctypes.byref(pe))
        finally:
            _k32.CloseHandle(snap)
    else:
        for d in os.listdir('/proc'):
            if d.isdigit():
                try:
                    nm = open('/proc/%s/comm' % d).read().strip()
                    out.append((int(d), nm, _proc_mem(int(d))))
                except Exception:
                    pass
    out.sort(key=lambda r: -r[2])
    return out


def kill_process(pid, name=''):
    """Returns (ok, message). Refuses protected processes."""
    if is_protected(name, pid):
        return False, 'protected'
    if IS_WIN:
        h = _k32.OpenProcess(0x0001, False, pid)
        if not h:
            return False, 'access denied'
        try:
            ok = bool(_k32.TerminateProcess(h, 1))
        finally:
            _k32.CloseHandle(h)
        return ok, 'ok' if ok else 'failed'
    try:
        os.kill(pid, 9)
        return True, 'ok'
    except Exception as e:
        return False, str(e)


def trim_ram():
    """Ask Windows to trim the working set of every process we may touch.
    Returns (trimmed_count, skipped_count, free_before, free_after)."""
    before = mem_info()[1]
    n = s = 0
    if IS_WIN:
        for pid, name, _m in list_processes():
            if pid in (0, 4):
                continue
            h = _k32.OpenProcess(0x0400 | 0x0100, False, pid)
            if not h:
                s += 1
                continue
            try:
                if _psapi.EmptyWorkingSet(h):
                    n += 1
                else:
                    s += 1
            finally:
                _k32.CloseHandle(h)
        time.sleep(0.6)
    after = mem_info()[1]
    return n, s, before, after


# ---------------------------------------------------------------- junk cleaner
def _is_reparse(path):
    try:
        st = os.lstat(path)
        if os.path.islink(path):
            return True
        return bool(getattr(st, 'st_file_attributes', 0) & 0x400)
    except Exception:
        return True


def walk_files(root):
    """Yield file paths under root, never following links/junctions."""
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except Exception:
            continue
        with it:
            for e in it:
                try:
                    p = e.path
                    if _is_reparse(p):
                        continue
                    if e.is_dir(follow_symlinks=False):
                        stack.append(p)
                    elif e.is_file(follow_symlinks=False):
                        yield p
                except Exception:
                    continue


def junk_targets():
    """[(key, arabic_label, [paths])] only existing locations."""
    la = os.environ.get('LOCALAPPDATA', '')
    win = os.environ.get('WINDIR', r'C:\Windows')
    t = []
    t.append(('tmp', 'ملفات مؤقتة للمستخدم', [tempfile.gettempdir()]))
    if IS_WIN:
        t.append(('wtmp', 'ملفات ويندوز المؤقتة', [os.path.join(win, 'Temp')]))
        t.append(('thumb', 'ذاكرة الصور المصغرة', [os.path.join(la, r'Microsoft\Windows\Explorer')]))
        t.append(('chrome', 'كاش جوجل كروم', [os.path.join(la, r'Google\Chrome\User Data\Default\Cache'),
                                              os.path.join(la, r'Google\Chrome\User Data\Default\Code Cache')]))
        t.append(('wer', 'تقارير أعطال ويندوز', [os.path.join(os.environ.get('PROGRAMDATA', ''), r'Microsoft\Windows\WER\ReportArchive'),
                                                 os.path.join(la, r'Microsoft\Windows\WER\ReportArchive')]))
    return [(k, lbl, [p for p in ps if p and os.path.isdir(p)]) for k, lbl, ps in t]


def _only_thumbs(path):
    b = os.path.basename(path).lower()
    return b.startswith('thumbcache_') and b.endswith('.db')


def scan_junk(key, paths):
    n = size = 0
    for root in paths:
        for p in walk_files(root):
            if key == 'thumb' and not _only_thumbs(p):
                continue
            try:
                size += os.path.getsize(p)
                n += 1
            except Exception:
                pass
    return n, size


def clean_junk(key, paths):
    """Delete files (skip anything in use). Returns (deleted_count, freed_bytes, failed_count)."""
    d = freed = f = 0
    for root in paths:
        for p in list(walk_files(root)):
            if key == 'thumb' and not _only_thumbs(p):
                continue
            try:
                sz = os.path.getsize(p)
                os.remove(p)
                d += 1
                freed += sz
            except Exception:
                f += 1
        # remove emptied sub folders (never the root itself, never for thumbs)
        if key != 'thumb':
            for dp, dns, fns in os.walk(root, topdown=False):
                if dp == root or _is_reparse(dp):
                    continue
                try:
                    os.rmdir(dp)
                except Exception:
                    pass
    return d, freed, f


# ---------------------------------------------------------------- organizer
CATS = [
    ('صور', {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.ico', '.tif', '.tiff', '.heic'}),
    ('فيديو', {'.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.3gp', '.webm', '.m4v', '.ts'}),
    ('صوت', {'.mp3', '.wav', '.ogg', '.m4a', '.flac', '.aac', '.wma', '.opus'}),
    ('مستندات', {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.rtf', '.odt', '.csv', '.epub'}),
    ('مضغوط', {'.zip', '.rar', '.7z', '.tar', '.gz', '.iso'}),
    ('برامج', {'.exe', '.msi', '.apk', '.bat', '.cmd', '.jar'}),
]
OTHER = 'أخرى'
SKIP_EXT = {'.part', '.crdownload', '.tmp', '.opdownload', '.download', '.partial'}
SKIP_NAMES = {'desktop.ini', 'thumbs.db'}


def category_of(name):
    ext = os.path.splitext(name)[1].lower()
    for lbl, exts in CATS:
        if ext in exts:
            return lbl
    return OTHER


def plan_organize(folder, min_age=60):
    """[(src, dest_folder_name)] for files directly inside folder."""
    plan = []
    now = time.time()
    try:
        names = os.listdir(folder)
    except Exception:
        return plan
    cat_names = set(l for l, _ in CATS) | {OTHER}
    for n in names:
        p = os.path.join(folder, n)
        try:
            if not os.path.isfile(p) or _is_reparse(p):
                continue
            if n.lower() in SKIP_NAMES or os.path.splitext(n)[1].lower() in SKIP_EXT:
                continue
            if now - os.path.getmtime(p) < min_age:
                continue
        except Exception:
            continue
        plan.append((p, category_of(n)))
    return plan


def _unique(path):
    if not os.path.exists(path):
        return path
    b, e = os.path.splitext(path)
    i = 2
    while os.path.exists('%s (%d)%s' % (b, i, e)):
        i += 1
    return '%s (%d)%s' % (b, i, e)


def apply_organize(folder, plan):
    """Move files. Returns (moves=[(src,dst)], failed_count)."""
    moves = []
    failed = 0
    for src, cat in plan:
        try:
            dd = os.path.join(folder, cat)
            os.makedirs(dd, exist_ok=True)
            dst = _unique(os.path.join(dd, os.path.basename(src)))
            shutil.move(src, dst)
            moves.append((src, dst))
        except Exception:
            failed += 1
    return moves, failed


def undo_organize(moves):
    """Move files back. Returns (restored, failed)."""
    ok = bad = 0
    for src, dst in reversed(moves):
        try:
            if os.path.exists(dst) and not os.path.exists(src):
                shutil.move(dst, src)
                ok += 1
            else:
                bad += 1
        except Exception:
            bad += 1
    folder_set = set(os.path.dirname(d) for _s, d in moves)
    for fd in folder_set:
        try:
            os.rmdir(fd)
        except Exception:
            pass
    return ok, bad


# ---------------------------------------------------------------- big files
def find_big(root, top=50, cancel=None, progress=None):
    """Top-N largest files under root. cancel: callable -> bool."""
    heap = []
    cnt = 0
    for p in walk_files(root):
        if cancel and cancel():
            break
        cnt += 1
        try:
            sz = os.path.getsize(p)
        except Exception:
            continue
        if len(heap) < top:
            heapq.heappush(heap, (sz, p))
        elif sz > heap[0][0]:
            heapq.heapreplace(heap, (sz, p))
        if progress and cnt % 500 == 0:
            progress(cnt)
    if progress:
        progress(cnt)
    return sorted(heap, reverse=True)


# ---------------------------------------------------------------- startup apps
RUN_PATH = r'Software\Microsoft\Windows\CurrentVersion\Run'


def startup_items():
    """[(scope, name, command, can_toggle)] scope: 'HKCU' or 'HKLM'."""
    out = []
    if not IS_WIN:
        return out
    for scope, hive, extra in (('HKCU', winreg.HKEY_CURRENT_USER, 0), ('HKLM', winreg.HKEY_LOCAL_MACHINE, 0),
                               ('HKLM', winreg.HKEY_LOCAL_MACHINE, 0x0100)):
        try:
            k = winreg.OpenKey(hive, RUN_PATH, 0, winreg.KEY_READ | extra)
        except Exception:
            continue
        try:
            i = 0
            while True:
                try:
                    n, v, _t = winreg.EnumValue(k, i)
                except OSError:
                    break
                out.append((scope, n, str(v), scope == 'HKCU'))
                i += 1
        finally:
            winreg.CloseKey(k)
    return out


def startup_disable(name, command):
    if not IS_WIN:
        return False
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_PATH, 0, winreg.KEY_SET_VALUE)
        try:
            winreg.DeleteValue(k, name)
        finally:
            winreg.CloseKey(k)
        return True
    except Exception:
        return False


def startup_enable(name, command):
    if not IS_WIN:
        return False
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_PATH, 0, winreg.KEY_SET_VALUE)
        try:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, command)
        finally:
            winreg.CloseKey(k)
        return True
    except Exception:
        return False


def user_downloads():
    p = os.path.join(os.path.expanduser('~'), 'Downloads')
    return p if os.path.isdir(p) else os.path.expanduser('~')


# ================================================================ v2 additions
import hashlib
import secrets
import string
import subprocess
import ast
import operator
import math
import datetime
import calendar
import getpass

NOWIN = 0x08000000 if IS_WIN else 0


def file_hash(path, algos=('md5', 'sha1', 'sha256'), cancel=None):
    hs = dict((a, hashlib.new(a)) for a in algos)
    with open(path, 'rb') as f:
        while True:
            if cancel and cancel():
                return None
            b = f.read(1 << 20)
            if not b:
                break
            for h in hs.values():
                h.update(b)
    return dict((a, h.hexdigest()) for a, h in hs.items())


def find_duplicates(root, min_size=102400, cancel=None, progress=None):
    """[(size, [paths])] groups of byte-identical files (size, then 64KB prefix, then full SHA-1)."""
    by = {}
    n = 0
    for p in walk_files(root):
        if cancel and cancel():
            return []
        n += 1
        try:
            sz = os.path.getsize(p)
        except Exception:
            continue
        if sz >= min_size:
            by.setdefault(sz, []).append(p)
        if progress and n % 200 == 0:
            progress(n)
    if progress:
        progress(n)
    groups = []
    for s, ps in by.items():
        if len(ps) < 2:
            continue
        part = {}
        for p in ps:
            if cancel and cancel():
                return groups
            try:
                with open(p, 'rb') as f:
                    k = hashlib.sha1(f.read(65536)).hexdigest()
            except Exception:
                continue
            part.setdefault(k, []).append(p)
        for k, qs in part.items():
            if len(qs) < 2:
                continue
            full = {}
            for p in qs:
                try:
                    h = file_hash(p, ('sha1',), cancel)
                except Exception:
                    continue
                if h is None:
                    return groups
                full.setdefault(h['sha1'], []).append(p)
            for h, rs in full.items():
                if len(rs) > 1:
                    groups.append((s, sorted(rs)))
    groups.sort(key=lambda g: -g[0] * (len(g[1]) - 1))
    return groups


def folder_sizes(root, cancel=None, progress=None):
    """([(size, name, is_dir)] desc, total). Direct children of root."""
    res = []
    n = 0
    try:
        names = os.listdir(root)
    except Exception:
        return [], 0
    for nm in names:
        if cancel and cancel():
            break
        p = os.path.join(root, nm)
        try:
            if _is_reparse(p):
                continue
            if os.path.isdir(p):
                sz = 0
                for f in walk_files(p):
                    if cancel and cancel():
                        break
                    try:
                        sz += os.path.getsize(f)
                    except Exception:
                        pass
                    n += 1
                    if progress and n % 300 == 0:
                        progress(n)
                res.append((sz, nm, True))
            elif os.path.isfile(p):
                res.append((os.path.getsize(p), nm, False))
        except Exception:
            continue
    res.sort(key=lambda r: -r[0])
    return res, sum(r[0] for r in res)


def find_empty_dirs(root, cancel=None):
    empties = []

    def rec(d):
        if cancel and cancel():
            return False
        try:
            entries = os.listdir(d)
        except Exception:
            return False
        empty = True
        for e in entries:
            p = os.path.join(d, e)
            if _is_reparse(p):
                empty = False
            elif os.path.isdir(p):
                if not rec(p):
                    empty = False
            else:
                empty = False
        if empty:
            empties.append(d)
        return empty
    try:
        for e in os.listdir(root):
            p = os.path.join(root, e)
            if os.path.isdir(p) and not _is_reparse(p):
                rec(p)
    except Exception:
        pass
    return empties


def remove_dirs(dirs):
    ok = bad = 0
    for d in sorted(dirs, key=lambda x: -len(x)):
        try:
            os.rmdir(d)
            ok += 1
        except Exception:
            bad += 1
    return ok, bad


BAD_NAME = '<>:"/\\|?*'


def plan_rename(paths, find='', repl='', prefix='', suffix='', number=None, case=None):
    out = []
    for i, p in enumerate(paths):
        d, n = os.path.split(p)
        b, e = os.path.splitext(n)
        nb = b
        if find:
            nb = nb.replace(find, repl)
        if case == 'lower':
            nb = nb.lower()
        elif case == 'upper':
            nb = nb.upper()
        nb = prefix + nb + suffix
        if number is not None:
            nb = '%s %02d' % (nb, number + i)
        out.append((p, os.path.join(d, nb + e)))
    return out


def apply_rename(pairs):
    done = []
    bad = 0
    used = set()
    for s, d in pairs:
        if s == d:
            continue
        nn = os.path.basename(d)
        stem = os.path.splitext(nn)[0]
        if not stem.strip() or any(c in nn for c in BAD_NAME) or d.lower() in used:
            bad += 1
            continue
        if os.path.exists(d) and d.lower() != s.lower():
            bad += 1
            continue
        try:
            os.rename(s, d)
            done.append((s, d))
            used.add(d.lower())
        except Exception:
            bad += 1
    return done, bad


def undo_rename(done):
    ok = bad = 0
    for s, d in reversed(done):
        try:
            if os.path.exists(d) and not os.path.exists(s):
                os.rename(d, s)
                ok += 1
            else:
                bad += 1
        except Exception:
            bad += 1
    return ok, bad


def gen_password(n=16, upper=True, lower=True, digits=True, symbols=True):
    pools = []
    if lower:
        pools.append(string.ascii_lowercase)
    if upper:
        pools.append(string.ascii_uppercase)
    if digits:
        pools.append(string.digits)
    if symbols:
        pools.append('!@#$%^&*()-_=+[]{};:,.?')
    if not pools:
        pools = [string.ascii_lowercase]
    n = max(n, len(pools))
    pw = [secrets.choice(p) for p in pools]
    allc = ''.join(pools)
    pw += [secrets.choice(allc) for _ in range(n - len(pw))]
    secrets.SystemRandom().shuffle(pw)
    return ''.join(pw), n * math.log(len(allc), 2)


def shutdown_cmd(action, seconds):
    flag = '/r' if action == 'restart' else '/s'
    return ['shutdown', flag, '/t', str(int(seconds))]


def _run(args):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=NOWIN)
    return r.returncode


def shutdown_schedule(action, seconds):
    if not IS_WIN:
        return None
    return _run(shutdown_cmd(action, seconds))


def shutdown_abort():
    if not IS_WIN:
        return None
    return _run(['shutdown', '/a'])


if IS_WIN:
    class _RBI(ctypes.Structure):
        _fields_ = [('cbSize', wintypes.DWORD), ('i64Size', ctypes.c_longlong), ('i64NumItems', ctypes.c_longlong)]


def recycle_info():
    """(size_bytes, items) or None when unavailable."""
    if not IS_WIN:
        return None
    try:
        i = _RBI()
        i.cbSize = ctypes.sizeof(_RBI)
        r = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(i))
        if r != 0:
            return None
        return int(i.i64Size), int(i.i64NumItems)
    except Exception:
        return None


def recycle_empty():
    if not IS_WIN:
        return False
    try:
        return ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7) == 0
    except Exception:
        return False


# ---- calculator (safe: no eval) ----
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_FUN = {'sqrt': math.sqrt, 'sin': lambda x: math.sin(math.radians(x)), 'cos': lambda x: math.cos(math.radians(x)),
        'tan': lambda x: math.tan(math.radians(x)), 'log': math.log10, 'ln': math.log, 'abs': abs, 'round': round}
_CONST = {'pi': math.pi, 'e': math.e}
_AR = {ord(c): str(i) for i, c in enumerate('٠١٢٣٤٥٦٧٨٩')}
_AR.update({ord('×'): '*', ord('÷'): '/', ord('٫'): '.', ord('،'): ',', ord('^'): '**'})
_FA = {ord(c): str(i) for i, c in enumerate('۰۱۲۳۴۵۶۷۸۹')}


def to_western(s):
    return s.translate(_AR).translate(_FA)


def to_hindi(s):
    m = dict((ord(str(i)), c) for i, c in enumerate('٠١٢٣٤٥٦٧٨٩'))
    return s.translate(m)


def calc_eval(expr):
    expr = to_western(expr).replace('%', '/100').strip()
    if not expr or len(expr) > 200:
        raise ValueError('empty')
    tree = ast.parse(expr, mode='eval')

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Num):
            return n.n
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) > 1000:
                raise ValueError('big')
            return _OPS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        if isinstance(n, ast.Name) and n.id in _CONST:
            return _CONST[n.id]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUN and len(n.args) == 1 and not n.keywords:
            return _FUN[n.func.id](ev(n.args[0]))
        raise ValueError('bad')
    v = ev(tree)
    if isinstance(v, float) and (v != v or v in (float('inf'), float('-inf'))):
        raise ValueError('nan')
    return v


def fmt_num(v):
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return ('%.10g' % v)
    return str(v)


UNITS = {
    'الطول': [('مللي (mm)', 0.001), ('سنتي (cm)', 0.01), ('متر (m)', 1.0), ('كيلومتر (km)', 1000.0), ('بوصة (inch)', 0.0254),
              ('قدم (ft)', 0.3048), ('ياردة (yd)', 0.9144), ('ميل (mile)', 1609.344)],
    'الوزن': [('جرام (g)', 0.001), ('كيلو (kg)', 1.0), ('طن (ton)', 1000.0), ('رطل (lb)', 0.45359237), ('أونصة (oz)', 0.028349523125)],
    'حجم البيانات': [('بايت (B)', 1.0), ('KB', 1024.0), ('MB', 1024.0 ** 2), ('GB', 1024.0 ** 3), ('TB', 1024.0 ** 4)],
    'الوقت': [('ثانية', 1.0), ('دقيقة', 60.0), ('ساعة', 3600.0), ('يوم', 86400.0), ('أسبوع', 604800.0)],
    'السرعة': [('متر/ثانية', 1.0), ('كم/ساعة', 1 / 3.6), ('ميل/ساعة', 0.44704), ('عقدة', 0.514444)],
    'المساحة': [('سم مربع', 0.0001), ('متر مربع', 1.0), ('كم مربع', 1e6), ('هكتار', 1e4), ('فدان', 4200.83), ('قدم مربع', 0.09290304)],
    'الحرارة': [('مئوية C', None), ('فهرنهايت F', None), ('كلفن K', None)],
}


def convert(cat, fr, to, v):
    if cat == 'الحرارة':
        c = v if fr.startswith('مئوية') else (v - 32) * 5 / 9.0 if fr.startswith('فهر') else v - 273.15
        return c if to.startswith('مئوية') else c * 9 / 5.0 + 32 if to.startswith('فهر') else c + 273.15
    f = dict(UNITS[cat])
    return v * f[fr] / f[to]


# ---- text tools ----
def text_stats(t):
    words = len(t.split())
    return {'chars': len(t), 'nospace': len(''.join(t.split())), 'words': words,
            'lines': len(t.splitlines()) if t else 0, 'minutes': words / 200.0}


def strip_tashkeel(t):
    return ''.join(c for c in t if not (0x064B <= ord(c) <= 0x065F or ord(c) in (0x0670, 0x0640)))


def dedupe_lines(t):
    seen = set()
    out = []
    for ln in t.split('\n'):
        k = ln.strip()
        if k in seen:
            continue
        seen.add(k)
        out.append(ln)
    return '\n'.join(out)


# ---- dates ----
AR_DAYS = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']


def parse_date(s):
    s = to_western(s).strip().replace('/', '-').replace('.', '-')
    p = [x for x in s.split('-') if x]
    if len(p) != 3:
        raise ValueError('fmt')
    a, b, c = [int(x) for x in p]
    if a > 31:
        return datetime.date(a, b, c)
    return datetime.date(c, b, a)


def ymd_diff(a, b):
    if a > b:
        a, b = b, a
    y = b.year - a.year
    m = b.month - a.month
    d = b.day - a.day
    if d < 0:
        m -= 1
        pm = b.month - 1 or 12
        py = b.year if b.month > 1 else b.year - 1
        d += calendar.monthrange(py, pm)[1]
    if m < 0:
        y -= 1
        m += 12
    return y, m, d


# ---- system info ----
def power_status():
    if not IS_WIN:
        return 'غير متاح'
    try:
        class SPS(ctypes.Structure):
            _fields_ = [('ac', ctypes.c_ubyte), ('flag', ctypes.c_ubyte), ('pct', ctypes.c_ubyte), ('sf', ctypes.c_ubyte),
                        ('life', wintypes.DWORD), ('full', wintypes.DWORD)]
        s = SPS()
        _k32.GetSystemPowerStatus(ctypes.byref(s))
        if s.flag == 128:
            return 'كمبيوتر مكتبي (مفيش بطارية)'
        ac = 'موصل بالكهرباء' if s.ac == 1 else 'على البطارية'
        return '%s، %s%%' % (ac, s.pct if s.pct <= 100 else '?')
    except Exception:
        return 'غير متاح'


def sysinfo(screen=None):
    t, a = mem_info()
    out = []
    try:
        out.append(('اسم الجهاز', platform.node()))
    except Exception:
        pass
    try:
        out.append(('المستخدم', getpass.getuser()))
    except Exception:
        pass
    ver = os_name()
    if IS_WIN:
        try:
            v = sys.getwindowsversion()
            ver = 'Windows %d.%d (build %d) %s' % (v.major, v.minor, v.build, v.service_pack or '')
        except Exception:
            pass
    out.append(('النظام', ver.strip()))
    out.append(('المعالج', cpu_name()))
    out.append(('عدد الأنوية', str(os.cpu_count() or 1)))
    out.append(('الرام', '%s (متاح %s)' % (fmt_size(t), fmt_size(a))))
    if screen:
        out.append(('الشاشة', '%d x %d' % screen))
    out.append(('الكهرباء', power_status()))
    s = uptime_seconds()
    out.append(('مدة التشغيل', '%d س %d د' % (s // 3600, s % 3600 // 60)))
    for r, tot, used, free in fixed_drives():
        out.append(('قرص ' + r, 'حر %s من %s' % (fmt_size(free), fmt_size(tot))))
    out.append(('مجلد المستخدم', os.path.expanduser('~')))
    return out


# ---- zip ----
import zipfile
import re


def zip_folder(src, dst, cancel=None):
    """Zip a folder (or one file). Returns (files, bytes_in). Never includes dst itself."""
    n = tot = 0
    dst_abs = os.path.abspath(dst).lower()
    base = os.path.basename(os.path.abspath(src).rstrip('\\/')) or 'files'
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as z:
        if os.path.isfile(src):
            z.write(src, os.path.basename(src))
            return 1, os.path.getsize(src)
        for p in walk_files(src):
            if cancel and cancel():
                break
            if os.path.abspath(p).lower() == dst_abs:
                continue
            try:
                z.write(p, os.path.join(base, os.path.relpath(p, src)))
                n += 1
                tot += os.path.getsize(p)
            except Exception:
                pass
    return n, tot


def zip_list(path):
    with zipfile.ZipFile(path) as z:
        return [(i.filename, i.file_size) for i in z.infolist() if not i.filename.endswith('/')]


def unzip_to(path, dest, cancel=None):
    """Safe extraction (blocks paths escaping dest). Returns (extracted, skipped)."""
    ok = bad = 0
    root = os.path.realpath(dest)
    os.makedirs(root, exist_ok=True)
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            if cancel and cancel():
                break
            tgt = os.path.realpath(os.path.join(root, i.filename))
            if not (tgt == root or tgt.startswith(root + os.sep)):
                bad += 1
                continue
            try:
                if i.filename.endswith('/'):
                    os.makedirs(tgt, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(tgt), exist_ok=True)
                with z.open(i) as s, open(tgt, 'wb') as d:
                    shutil.copyfileobj(s, d)
                ok += 1
            except Exception:
                bad += 1
    return ok, bad


# ---- services (read only) ----
def list_services():
    """[(name, display, state, start)] state: running/stopped/other, start: auto/manual/disabled/other."""
    if not IS_WIN:
        return []
    r = subprocess.run(['sc', 'query', 'type=', 'service', 'state=', 'all'], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, creationflags=NOWIN)
    txt = r.stdout.decode('mbcs', 'replace') if r.stdout else ''
    out = []
    for blk in re.split(r'\r?\n\r?\n', txt):
        m = re.search(r'SERVICE_NAME:\s*(\S+)', blk)
        if not m:
            continue
        name = m.group(1)
        d = re.search(r'DISPLAY_NAME:\s*(.+)', blk)
        s = re.search(r'STATE\s*:\s*(\d+)', blk)
        st = 'other'
        if s:
            st = 'running' if s.group(1) == '4' else 'stopped' if s.group(1) == '1' else 'other'
        start = 'other'
        try:
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Services\%s' % name)
            v = winreg.QueryValueEx(k, 'Start')[0]
            start = {2: 'auto', 3: 'manual', 4: 'disabled', 0: 'boot', 1: 'system'}.get(v, 'other')
            winreg.CloseKey(k)
        except Exception:
            pass
        out.append((name, d.group(1).strip() if d else name, st, start))
    return out


# ---- file search ----
def search_files(root, name='', ext='', min_size=0, days=0, cancel=None, limit=500, progress=None):
    res = []
    name = name.lower()
    exts = set(('.' + e.strip().lstrip('.').lower()) for e in ext.replace(';', ',').split(',') if e.strip())
    now = time.time()
    n = 0
    for p in walk_files(root):
        if cancel and cancel():
            break
        n += 1
        if progress and n % 500 == 0:
            progress(n)
        b = os.path.basename(p)
        if name and name not in b.lower():
            continue
        if exts and os.path.splitext(b)[1].lower() not in exts:
            continue
        try:
            st = os.stat(p)
        except Exception:
            continue
        if st.st_size < min_size:
            continue
        if days and now - st.st_mtime > days * 86400:
            continue
        res.append((st.st_size, st.st_mtime, p))
        if len(res) >= limit:
            break
    return res, n


# ---- prayer times (astronomical, approximate) ----
CITIES = [('القاهرة', 30.0444, 31.2357), ('الجيزة', 30.0131, 31.2089), ('الإسكندرية', 31.2001, 29.9187),
          ('المنصورة', 31.0409, 31.3785), ('طنطا', 30.7865, 31.0004), ('بورسعيد', 31.2653, 32.3019),
          ('السويس', 29.9668, 32.5498), ('أسيوط', 27.1783, 31.1859), ('الأقصر', 25.6872, 32.6396),
          ('أسوان', 24.0889, 32.8998)]


def _fix(a, b):
    a = a - b * math.floor(a / b)
    return a + b if a < 0 else a


def _julian(y, m, d):
    if m <= 2:
        y -= 1
        m += 12
    A = math.floor(y / 100.0)
    B = 2 - A + math.floor(A / 4.0)
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + B - 1524.5


def prayer_times(date, lat, lon, tz, fajr=19.5, isha=17.5):
    sin = lambda x: math.sin(math.radians(x))
    cos = lambda x: math.cos(math.radians(x))
    tan = lambda x: math.tan(math.radians(x))
    asin = lambda x: math.degrees(math.asin(x))
    acos = lambda x: math.degrees(math.acos(x))
    atan2 = lambda y, x: math.degrees(math.atan2(y, x))
    jd0 = _julian(date.year, date.month, date.day) - lon / 360.0

    def sunpos(jd):
        D = jd - 2451545.0
        g = _fix(357.529 + 0.98560028 * D, 360)
        q = _fix(280.459 + 0.98564736 * D, 360)
        L = _fix(q + 1.915 * sin(g) + 0.020 * sin(2 * g), 360)
        e = 23.439 - 0.00000036 * D
        RA = _fix(atan2(cos(e) * sin(L), cos(L)) / 15.0, 24)
        return asin(sin(e) * sin(L)), q / 15.0 - RA

    def mid(t):
        return _fix(12 - sunpos(jd0 + t)[1], 24)

    def at(angle, t, ccw=False):
        decl = sunpos(jd0 + t)[0]
        x = (-sin(angle) - sin(decl) * sin(lat)) / (cos(decl) * cos(lat))
        x = max(-1.0, min(1.0, x))
        v = acos(x) / 15.0
        return mid(t) + (-v if ccw else v)

    def asr(t):
        decl = sunpos(jd0 + t)[0]
        ang = -math.degrees(math.atan(1.0 / (1 + tan(abs(lat - decl)))))
        return at(-ang, t)
    # one refinement pass using the first estimates (same scheme as the PrayTimes library)
    est = dict(fajr=5, sunrise=6, dhuhr=12, asr=13, sunset=18, isha=18)
    t = dict((k, v / 24.0) for k, v in est.items())
    r = {}
    r['fajr'] = at(fajr, t['fajr'], True)
    r['sunrise'] = at(0.833, t['sunrise'], True)
    r['dhuhr'] = mid(t['dhuhr'])
    r['asr'] = at(-math.degrees(math.atan(1.0 / (1 + tan(abs(lat - sunpos(jd0 + t['asr'])[0]))))), t['asr'])
    r['sunset'] = at(0.833, t['sunset'])
    r['isha'] = at(isha, t['isha'])
    off = tz - lon / 15.0
    return dict((k, _fix(v + off, 24)) for k, v in r.items())


def hm(h):
    m = int(round(h * 60))
    return '%02d:%02d' % ((m // 60) % 24, m % 60)


def local_tz_hours(d=None):
    d = d or datetime.date.today()
    t = time.mktime(datetime.datetime(d.year, d.month, d.day, 12).timetuple())
    lt = time.localtime(t)
    off = -(time.altzone if lt.tm_isdst > 0 else time.timezone)
    return off / 3600.0


# ---- v2: process names, MCI recording ----
def find_pids(names):
    """[(pid, name)] for running processes whose lowercase exe name is in names (protected ones excluded)."""
    names = set(n.lower() for n in names)
    out = []
    if not IS_WIN:
        for d in os.listdir('/proc'):
            if d.isdigit():
                try:
                    nm = open('/proc/%s/comm' % d).read().strip()
                    if nm.lower() in names:
                        out.append((int(d), nm))
                except Exception:
                    pass
        return out
    snap = _k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return out
    try:
        pe = _PE32()
        pe.dwSize = ctypes.sizeof(_PE32)
        ok = _k32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            if pe.szExeFile.lower() in names and not is_protected(pe.szExeFile, int(pe.th32ProcessID)):
                out.append((int(pe.th32ProcessID), pe.szExeFile))
            ok = _k32.Process32NextW(snap, ctypes.byref(pe))
    finally:
        _k32.CloseHandle(snap)
    return out


def running_names():
    names = set()
    if not IS_WIN:
        return sorted(set(n for _p, n, _m in list_processes()))
    snap = _k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return []
    try:
        pe = _PE32()
        pe.dwSize = ctypes.sizeof(_PE32)
        ok = _k32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            names.add(pe.szExeFile)
            ok = _k32.Process32NextW(snap, ctypes.byref(pe))
    finally:
        _k32.CloseHandle(snap)
    return sorted(names, key=lambda s: s.lower())


def mci(cmd):
    """(error_code, text). Windows only."""
    if not IS_WIN:
        return -1, 'not windows'
    try:
        buf = ctypes.create_unicode_buffer(256)
        r = ctypes.windll.winmm.mciSendStringW(cmd, buf, 255, 0)
        return r, buf.value
    except Exception as e:
        return -1, str(e)


def rec_start():
    mci('close goorec')
    r, t = mci('open new type waveaudio alias goorec')
    if r:
        return False
    r, t = mci('record goorec')
    return r == 0


def rec_stop(path):
    mci('stop goorec')
    r, t = mci('save goorec "%s"' % path)
    mci('close goorec')
    return r == 0 and os.path.exists(path)


def play_wav(path):
    try:
        import winsound
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        return True
    except Exception:
        return False
