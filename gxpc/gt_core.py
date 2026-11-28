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
