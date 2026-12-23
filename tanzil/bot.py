#!/usr/bin/env python3
"""تنزيل بوت: Telegram long-polling bot. Stdlib only. Token read from TOKEN_FILE, never printed."""
import uuid
import difflib
import tempfile, json, os, re, subprocess, sys, threading, time, uuid, hashlib, ipaddress, socket, urllib.parse, urllib.request, urllib.error, mimetypes, shutil
from concurrent.futures import ThreadPoolExecutor

TOKEN = open(os.environ['TOKEN_FILE']).read().strip()
SB = 'https://dinlporwlqeoyvllhapo.supabase.co/rest/v1/rpc/'
SB_ANON = open('/home/sandbox/.sb_anon').read().strip()
SB_BOT = open('/home/sandbox/tnzl-bot/.bot_secret').read().strip()
LOCAL = os.path.exists('/home/sandbox/tnzl-bot/local_mode')   # self-hosted Bot API server: 2000 MB uploads
API = f'http://127.0.0.1:8081/bot{TOKEN}/' if LOCAL else f'https://api.telegram.org/bot{TOKEN}/'
LIMIT = (1990 if LOCAL else 49) * 1024 * 1024
LIMIT_M = '1990M' if LOCAL else '49M'
LIMIT_TXT = '2 جيجا' if LOCAL else '50 ميجا'
WORK = '/tmp/tnzlbot'
os.makedirs(WORK, exist_ok=True)
POOL = ThreadPoolExecutor(max_workers=4)
JOBS = {}          # job id -> dict(url, options, chat, title)
BUSY = set()
QUEUED = {}
CHAT_LOCKS = {}       # chats with an active download
URL_RE = re.compile(r'https?://[^\s<>"]+')
UA = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'


def sb(fn, **a):
    """Call a mailbox function. Returns parsed JSON or raises RuntimeError with a short code (never the payload)."""
    r = urllib.request.Request(SB + fn, json.dumps(a).encode(), {'apikey': SB_ANON, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=20) as f:
            b = f.read().decode()
            return json.loads(b) if b else None
    except urllib.error.HTTPError as e:
        raise RuntimeError('rate' if 'rate_limited' in e.read().decode() else f'http{e.code}')
    except Exception:
        raise RuntimeError('net')


USERS = {}     # chat -> {'name':..., 'skipped':bool} cache; durable copy lives in Supabase tnzl_users
PENDING = set()  # chats we asked "اسمك إيه" and wait for a reply
YT_RE = re.compile(r'^https?://([\w-]+\.)*(youtube\.com|youtu\.be|youtube-nocookie\.com)(/|$)', re.I)


def get_user(chat):
    k = str(chat)
    if k in USERS:
        return USERS[k]
    try:
        r = sb('tnzl_user_get', p_bot=SB_BOT, p_chat=chat)
    except RuntimeError:
        return {'net': True}
    if r:
        USERS[k] = {'name': r.get('name'), 'skipped': bool(r.get('skipped'))}
        return USERS[k]
    return None


def set_user(chat, name, skipped=False):
    try:
        sb('tnzl_user_set', p_bot=SB_BOT, p_chat=chat, p_name=name, p_skipped=skipped)
    except RuntimeError:
        return False
    USERS[str(chat)] = {'name': name, 'skipped': skipped}
    return True


def uname(chat):
    u = get_user(chat) or {}
    return u.get('name') or ''


STATE = '/home/sandbox/tnzl-bot/state.json'
START = time.time()
HIST = {}   # chat -> [{'t': title, 'u': url}]
_lock = threading.Lock()


_PUSHED = {}


def push_state():
    """Mirror per-chat history/stats to Supabase (durable across sandbox resets). Only changed chats are sent."""
    for ch in set(list(HIST) + list(STATS)):
        snap = json.dumps([HIST.get(ch, []), STATS.get(ch, {})], sort_keys=True)
        if _PUSHED.get(ch) == snap:
            continue
        try:
            sb('tnzl_state_set', p_bot=SB_BOT, p_chat=int(ch), p_hist=HIST.get(ch, []), p_stats=STATS.get(ch, {}))
            _PUSHED[ch] = snap
        except Exception:
            pass


def pull_state():
    try:
        rows = sb('tnzl_state_all', p_bot=SB_BOT) or []
    except Exception:
        return
    for r in rows:
        ch = str(r['chat'])
        st = r.get('stats') or {}
        if ch not in STATS or (st.get('ok', 0) + st.get('fail', 0)) > (STATS[ch].get('ok', 0) + STATS[ch].get('fail', 0)):
            STATS[ch] = st
            HIST[ch] = r.get('hist') or []
        _PUSHED[ch] = json.dumps([HIST.get(ch, []), STATS.get(ch, {})], sort_keys=True)


def save_state():
    threading.Thread(target=push_state, daemon=True).start()
    with _lock:
        try:
            jobs = dict(list(JOBS.items())[-100:])
            tmp = STATE + '.tmp'
            with open(tmp, 'w') as f:
                json.dump({'jobs': jobs, 'hist': HIST, 'stats': STATS}, f)
            os.replace(tmp, STATE)
        except Exception:
            pass


def load_state():
    try:
        d = json.load(open(STATE))
        JOBS.update(d.get('jobs', {}))
        HIST.update(d.get('hist', {}))
        STATS.update(d.get('stats', {}))
    except Exception:
        pass


def safe_name(t):
    t = re.sub(r'[\\/:*?"<>|\n\r\t#]+', ' ', t or 'video').strip()
    t = re.sub(r'\s+', ' ', t)[:60].strip(' .')
    return t or 'video'


def _scrub(s):
    try:
        return str(s).replace(TOKEN, '***')
    except Exception:
        return str(s)


def log(*a):
    print(time.strftime('%H:%M:%S'), *[_scrub(x) for x in a], flush=True)


def api(method, params=None, timeout=60):
    data = json.dumps(params or {}).encode()
    req = urllib.request.Request(API + method, data, {'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {'ok': False, 'description': str(e.code)}
    except Exception as e:
        return {'ok': False, 'description': type(e).__name__}


def send(chat, text, markup=None):
    p = {'chat_id': chat, 'text': text, 'disable_web_page_preview': True}
    if markup:
        p['reply_markup'] = markup
    r = api('sendMessage', p)
    if not r.get('ok'):
        log('sendMessage failed', r.get('description'))
    return r


def edit(chat, mid, text, markup=None):
    p = {'chat_id': chat, 'message_id': mid, 'text': text}
    if markup:
        p['reply_markup'] = markup
    r = api('editMessageText', p)
    if not r.get('ok') and 'no text' in str(r.get('description', '')):
        p2 = {'chat_id': chat, 'message_id': mid, 'caption': text[:1000]}
        if markup:
            p2['reply_markup'] = markup
        r = api('editMessageCaption', p2)
    return r


def upload(method, field, chat, path, extra=None):
    if LOCAL:
        p = {'chat_id': chat, field: 'file://' + os.path.abspath(path), **(extra or {})}
        return api(method, p, 3600)
    b = '----tnzl' + uuid.uuid4().hex
    parts = []
    for k, v in {'chat_id': str(chat), **(extra or {})}.items():
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    name = os.path.basename(path)
    mime = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{field}"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode())
    body_head = b''.join(parts)
    tail = f'\r\n--{b}--\r\n'.encode()
    size = os.path.getsize(path)

    class Body:
        def __init__(s):
            s.f = open(path, 'rb'); s.stage = 0; s.pos = 0
        def read(s, n=-1):
            if s.stage == 0:
                s.stage = 1; return body_head
            if s.stage == 1:
                d = s.f.read(1 << 16)
                if d: return d
                s.stage = 2; s.f.close(); return tail
            return b''
    req = urllib.request.Request(API + method, Body(), {'Content-Type': f'multipart/form-data; boundary={b}', 'Content-Length': str(len(body_head) + size + len(tail))})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {'ok': False, 'description': str(e.code)}
    except Exception as e:
        return {'ok': False, 'description': type(e).__name__}


def mb(n):
    if not n:
        return 'الحجم يظهر بعد البدء'
    if n < 1048576:
        return f'{max(1, round(n/1024))} كيلوبايت'
    return f'{n/1048576:.1f} ميجا'


def est(f, d):
    n = f.get('filesize') or f.get('filesize_approx') or 0
    if not n:
        br = f.get('tbr') or f.get('abr') or 0
        du = d.get('duration') or 0
        if br and du:
            n = int(br * 1000 / 8 * du)
    return n


def head_size(url):
    # actual size from the server (Content-Length), 0 if not available
    try:
        r = urllib.request.Request(url, method='HEAD', headers={'User-Agent': UA})
        with urllib.request.urlopen(r, timeout=8) as x:
            return int(x.headers.get('Content-Length') or 0)
    except Exception:
        try:
            r = urllib.request.Request(url, headers={'User-Agent': UA, 'Range': 'bytes=0-0'})
            with urllib.request.urlopen(r, timeout=8) as x:
                cr = x.headers.get('Content-Range') or ''
                return int(cr.split('/')[-1]) if '/' in cr and cr.split('/')[-1].isdigit() else 0
        except Exception:
            return 0


def http_json(url, data=None, timeout=25):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


# ---------- extractors ----------
def probe_tiktok(url):
    d = http_json('https://www.tikwm.com/api/', {'url': url, 'hd': 1})
    if d.get('code') != 0:
        raise RuntimeError('tiktok')
    x = d['data']
    META[url] = {'thumb': x.get('cover') or x.get('origin_cover'), 'dur': x.get('duration'), 'by': (x.get('author') or {}).get('nickname')}
    opts = []
    if x.get('hdplay'):
        opts.append({'key': 'hd', 'label': 'جودة عالية بدون علامة مائية', 'size': x.get('hd_size') or 0, 'kind': 'video', 'src': x['hdplay']})
    if x.get('play'):
        opts.append({'key': 'sd', 'label': 'جودة عادية بدون علامة مائية', 'size': x.get('size') or 0, 'kind': 'video', 'src': x['play']})
    if x.get('music'):
        opts.append({'key': 'au', 'label': 'الصوت فقط', 'size': 0, 'kind': 'audio', 'src': x['music']})
    for o in opts:
        real = head_size(o['src'])
        if real > 50000:
            o['size'] = real
        elif o['size'] and o['size'] < 50000:
            o['size'] = 0
    return (x.get('title') or 'TikTok')[:80], opts


def ytdlp(args, timeout=120):
    return subprocess.run(['yt-dlp', '--no-warnings', '--no-playlist', *args], capture_output=True, text=True, timeout=timeout)


def ytdlp_progress(args, timeout, cb):
    p = subprocess.Popen(['yt-dlp', '--no-warnings', '--no-playlist', '--newline', '--progress-template', 'PR %(progress.downloaded_bytes)s %(progress.total_bytes)s %(progress.total_bytes_estimate)s', *args],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    out = []
    t0 = time.time()
    try:
        for line in p.stdout:
            if line.startswith('PR '):
                try:
                    _, d, t1, t2 = line.split()
                    tot = int(t1) if t1.isdigit() else (int(float(t2)) if t2.replace('.', '').isdigit() else 0)
                    cb(int(float(d)), tot)
                except Exception:
                    pass
            else:
                out.append(line)
            if time.time() - t0 > timeout:
                p.kill()
                break
    finally:
        p.wait()
    return p.returncode, ''.join(out)


def probe_ytdlp(url):
    r = ytdlp(['-J', url], 90)
    if r.returncode != 0 and re.search(r'instagram\.com/(?:reels?|tv)/([\w-]+)', url):
        m = re.search(r'instagram\.com/(?:reels?|tv)/([\w-]+)', url)
        r = ytdlp(['-J', f'https://www.instagram.com/p/{m.group(1)}/'], 90)
    if r.returncode != 0:
        err = (r.stderr or '')
        if 'Sign in' in err or 'bot' in err:
            raise RuntimeError('yt-blocked')
        if 'login' in err.lower() or 'cookies' in err.lower():
            raise RuntimeError('login')
        raise RuntimeError('fail')
    d = json.loads(r.stdout)
    META[url] = {'thumb': d.get('thumbnail'), 'dur': d.get('duration'), 'by': d.get('uploader') or d.get('channel')}
    fm = d.get('formats') or []
    aud = max([est(f, d) for f in fm if f.get('vcodec') == 'none'] or [0])
    best = {}
    for f in fm:
        h = f.get('height')
        if not h or f.get('vcodec') in (None, 'none') or h > 1080:
            continue
        sz = est(f, d)
        has_a = f.get('acodec') not in (None, 'none')
        tot = sz + (0 if has_a else aud) if sz else 0
        if h not in best or (tot and tot < best[h]) or not best[h]:
            best[h] = tot
    opts = [{'key': f'h{h}', 'label': f'{h}p', 'size': s, 'kind': 'video', 'h': h} for h, s in sorted(best.items())][-4:]
    if not opts:
        seen = set()
        for f in fm:
            fid = str(f.get('format_id'))
            if f.get('vcodec') == 'none' or f.get('acodec') == 'none' and not f.get('vcodec') or f.get('ext') not in ('mp4', 'webm', 'mov') or fid in seen:
                continue
            if f.get('protocol') in ('mhtml',):
                continue
            seen.add(fid)
            lab = {'hd': 'جودة عالية', 'sd': 'جودة عادية'}.get(fid.lower(), fid)
            opts.append({'key': 'f' + fid[:20], 'label': lab, 'size': est(f, d), 'kind': 'video', 'fid': fid})
        opts = opts[-3:]
    if any(f.get('vcodec') == 'none' for f in fm):
        opts.append({'key': 'au', 'label': 'الصوت فقط (MP3)', 'size': aud, 'kind': 'audio'})
    return (d.get('title') or 'video')[:80], opts


META = {}        # url -> {'thumb','dur','by'}
PCACHE = {}      # url -> (time, title, opts)
STATS = {}       # chat -> {'ok': n, 'fail': n}

# ---------- system layer: prefs, daily quota, owner panel, metrics ----------
OWNER_ID = int(os.environ.get('OWNER_ID') or 0)
QUOTA_FREE = 30          # downloads per user per day
QUOTA_MB = 400           # megabytes per user per day
MAXQ = 5                 # downloads one user may keep waiting at once
MAX_GLOBAL = 2           # downloads running at the same time for everyone
COOLDOWN = 8             # seconds between two requests from one user
DUP_WINDOW = 900         # same link twice inside this window gets a heads-up
GLOBAL_SLOTS = threading.Semaphore(MAX_GLOBAL)
CANCEL = {}              # chat -> time of the last cancel request
REQ = {}                 # short ref -> url, for re-download buttons
ERRORS = []              # recent errors, memory only (owner panel)
CANCEL_ALL = {}          # chat -> time of the last 'cancel everything'
ACTIVITY = []            # (ts, chat, ok, domain) recent events for the owner panel
RATE = {}                # chat -> [timestamps] spam guard
ALERT = {'t': 0}         # last owner alert about a failure spike


def _day():
    return time.strftime('%Y-%m-%d')


def is_owner(chat):
    return bool(OWNER_ID) and str(chat) == str(OWNER_ID)


def st(chat):
    d = STATS.setdefault(str(chat), {'ok': 0, 'fail': 0})
    if 'prefs' not in d:
        d['prefs'] = {'q': 'ask', 'doc': False, 'lang': 'ar'}
    return d


def pref(chat, k, default=None):
    return (st(chat).get('prefs') or {}).get(k, default)


def set_pref(chat, k, v):
    st(chat).setdefault('prefs', {})[k] = v
    save_state()


def tr(chat, ar, en):
    return en if pref(chat, 'lang', 'ar') == 'en' else ar


def user_limit(chat):
    try:
        return int(st(chat).get('lim') or QUOTA_FREE)
    except Exception:
        return QUOTA_FREE


def quota_left(chat):
    if is_owner(chat):
        return 10 ** 6
    d = st(chat)
    lim = user_limit(chat)
    if d.get('day') != _day():
        return lim
    return max(0, lim - int(d.get('n') or 0))


def quota_take(chat):
    d = st(chat)
    if d.get('day') != _day():
        d['day'] = _day()
        d['n'] = 0
    d['n'] = int(d.get('n') or 0) + 1
    save_state()


def plat(u):
    try:
        h = urllib.parse.urlparse(u).netloc.lower()
    except Exception:
        return 'عام'
    for k, v in (('tiktok', 'تيك توك'), ('instagram', 'إنستجرام'), ('youtube', 'يوتيوب'), ('youtu.be', 'يوتيوب'),
                 ('facebook', 'فيسبوك'), ('fb.watch', 'فيسبوك'), ('twitter', 'إكس'), ('x.com', 'إكس'),
                 ('reddit', 'ريديت')):
        if k in h:
            return v
    return 'عام'


def mb_used(chat):
    d = st(chat)
    if d.get('mbday') != _day():
        return 0
    return int(d.get('mb') or 0)


def mb_add(chat, size):
    d = st(chat)
    if d.get('mbday') != _day():
        d['mbday'] = _day()
        d['mb'] = 0
    d['mb'] = int(d.get('mb') or 0) + int(size or 0)
    dd = d.setdefault('dd', {})
    day = dd.setdefault(_day(), {'ok': 0, 'fail': 0, 'mb': 0})
    day['mb'] = int(day.get('mb') or 0) + int(size or 0)
    save_state()


def dom_of(u):
    try:
        return urllib.parse.urlparse(u).netloc.lower().replace('www.', '')[:40] or '?'
    except Exception:
        return '?'


def gstats():
    return STATS.setdefault('0', {'ok': 0, 'fail': 0, 'dom': {}, 'users': []})


def met(ok, chat, url):
    g = gstats()
    k = 'ok' if ok else 'fail'
    g[k] = int(g.get(k) or 0) + 1
    dd = g.setdefault('dd', {})
    today = dd.setdefault(_day(), {'ok': 0, 'fail': 0})
    today[k] = int(today.get(k) or 0) + 1
    for old in sorted(dd)[:-7]:
        dd.pop(old, None)
    d0 = dom_of(url)
    if ok:
        g.setdefault('dom', {})[d0] = int(g['dom'].get(d0) or 0) + 1
        u = str(chat)
        if u not in g.setdefault('users', []):
            g['users'].append(u)
            del g['users'][:-3000]
    if ok:
        sd = st(chat).setdefault('dom', {})
        sd[d0] = int(sd.get(d0) or 0) + 1
        rp = st(chat).setdefault('rep', {})
        rk = ck(url or '', '', False)
        rp[rk] = int(rp.get(rk) or 0) + 1
        if rp[rk] == 3:
            try:
                send(chat, tr(chat, 'نزّلت الرابط ده 3 مرات. تحب أحفظه في المحفوظات؟ /save',
                              'You downloaded that link 3 times. Want it in your bookmarks? /save'))
            except Exception:
                pass
        if len(rp) > 50:
            for k4 in list(rp)[:20]:
                rp.pop(k4, None)
    dd = st(chat).setdefault('dd', {})
    day = dd.setdefault(_day(), {'ok': 0, 'fail': 0, 'mb': 0})
    day[k] = int(day.get(k) or 0) + 1
    for old in sorted(dd)[:-10]:
        dd.pop(old, None)
    ACTIVITY.append((time.time(), str(chat), bool(ok), d0))
    del ACTIVITY[:-60]
    if not ok:
        fk = st(chat).setdefault('failurl', {})
        k2 = ck(url or '', '', False)
        fk[k2] = int(fk.get(k2) or 0) + 1
        if fk[k2] == 2:
            try:
                send(chat, tr(chat, 'الرابط ده فشل مرتين. لو المشكلة بتتكرر ابعت /report وهشوفها بنفسي.',
                              'That link failed twice. If it keeps happening send /report and I will look into it.'))
            except Exception:
                pass
        if len(fk) > 40:
            for k3 in list(fk)[:20]:
                fk.pop(k3, None)
    if not ok and OWNER_ID:
        recent = [a for a in ACTIVITY if not a[2] and time.time() - a[0] < 300]
        if len(recent) >= 3 and time.time() - ALERT['t'] > 900:
            ALERT['t'] = time.time()
            try:
                send(OWNER_ID, '⚠️ تنبيه تلقائي: ' + str(len(recent)) + ' أخطاء في آخر 5 دقايق.\nآخر المواقع: '
                     + '، '.join(sorted({a[3] for a in recent}))[:200] + '\n/admin errors للتفاصيل')
            except Exception:
                pass
    save_state()


def ck(url, key, as_doc):
    return hashlib.md5((str(url) + '|' + str(key) + ('|d' if as_doc else '')).encode()).hexdigest()[:16]


def fc_get(chat, url, key, as_doc):
    return (st(chat).get('fc') or {}).get(ck(url, key, as_doc))


def fc_put(chat, url, key, as_doc, kind, fid, title, size):
    d = st(chat).setdefault('fc', {})
    d[ck(url, key, as_doc)] = {'fid': fid, 'k': kind, 't': (title or '')[:60], 's': int(size or 0)}
    while len(d) > 80:
        d.pop(next(iter(d)), None)
    save_state()


def fc_del(chat, url, key, as_doc):
    (st(chat).setdefault('fc', {})).pop(ck(url, key, as_doc), None)


def saved_of(chat):
    return st(chat).setdefault('saved', [])


def folders_of(chat):
    d = {}
    for x in saved_of(chat):
        g = x.get('g') or 'عام'
        d[g] = d.get(g, 0) + 1
    return d


def saved_items_kb(chat, folder=None):
    sv = list(reversed(saved_of(chat)))
    if folder:
        sv = [x for x in sv if (x.get('g') or 'عام') == folder]
    sv = [x for x in sv if x.get('p')] + [x for x in sv if not x.get('p')]
    return [[{'text': ('📌 ' if x.get('p') else '🔁 ') + x['t'][:32], 'callback_data': 'r|' + ref(x['u'])}] for x in sv[:12]]


BADGES = ((10, '🎬 محترف تنزيل'), (50, '🚀 ملك التنزيل'), (200, '👑 أسطورة تنزيل'))


def badges_of(chat):
    ok = int(st(chat).get('ok') or 0)
    return [b for n, b in BADGES if ok >= n]


def check_badge(chat):
    ok = int(st(chat).get('ok') or 0)
    got = st(chat).setdefault('badges', [])
    for n, b in BADGES:
        if ok >= n and b not in got:
            got.append(b)
            send(chat, f'🏅 شارة جديدة: {b}\nوصلت لـ {ok} تنزيل ناجح. صلِّ على النبي 💚')
    save_state()


def saved_view(chat):
    fs = folders_of(chat)
    if not fs:
        return tr(chat, 'مفيش محفوظات لسه. بعد أي تنزيل ابعت /save عشان تحفظه ⭐️\nوتقدر تحفظه في مجلد: /save اسم-المجلد',
                      'No bookmarks yet. Send /save after a download ⭐️\nYou can also put it in a folder: /save folder-name'), None
    if len(fs) > 1:
        names = sorted(fs)
        rows = [[{'text': f'📁 {n} ({fs[n]})', 'callback_data': f'sg|{i}'}] for i, n in enumerate(names)]
        rows.append([{'text': tr(chat, '📥 كل المحفوظات', '📥 All bookmarks'), 'callback_data': 'sg|all'}])
        return tr(chat, f'⭐️ محفوظاتك في {len(fs)} مجلد. اختار مجلد:', f'⭐️ Your bookmarks in {len(fs)} folders. Pick one:'), {'inline_keyboard': rows}
    return tr(chat, '⭐️ محفوظاتك (اضغط عشان تنزّله تاني):', '⭐️ Your bookmarks (tap to download again):'), {'inline_keyboard': saved_items_kb(chat)}


def find_all(chat, q):
    q = (q or '').lower()
    out = []
    for x in list(reversed(HIST.get(str(chat)) or [])):
        if q in (x.get('t') or '').lower() or q in (x.get('u') or '').lower():
            out.append(x)
    for x in list(reversed(saved_of(chat))):
        if q in (x.get('t') or '').lower() or q in (x.get('u') or '').lower():
            out.append(x)
    seen, uniq = set(), []
    for x in out:
        if x.get('u') in seen:
            continue
        seen.add(x.get('u'))
        uniq.append(x)
    return uniq[:10]


def export_file(chat):
    d = {'chat': chat, 'name': uname(chat), 'saved': saved_of(chat),
         'history': HIST.get(str(chat)) or [],
         'stats': {k: st(chat).get(k) for k in ('ok', 'fail', 'day', 'n')},
         'settings': st(chat).get('prefs') or {}}
    p = os.path.join(WORK, 'tnzl-data-%s.json' % chat)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    return p


def export_send(chat):
    p = None
    try:
        p = export_file(chat)
        r = upload('sendDocument', 'document', chat, p, {'caption': tr(chat, '📤 نسخة من بياناتك في البوت', '📤 A copy of your bot data')})
        if not r.get('ok'):
            send(chat, tr(chat, 'مقدرتش أبعت الملف، جرّب تاني.', 'Could not send the file, try again.'))
    except Exception as e:
        log('export', type(e).__name__)
        send(chat, tr(chat, 'حصل خطأ وأنا بجهّز الملف.', 'Something went wrong preparing the file.'))
    finally:
        if p:
            try:
                os.remove(p)
            except Exception:
                pass


def qinfo_text(chat):
    busy = len(BUSY)
    q = sum(int(v or 0) for v in QUEUED.values())
    mine = int(QUEUED.get(chat) or 0)
    eta = max(0, q - mine) * 45
    return tr(chat,
              f'🚦 حالة الطابور\n\nشغال دلوقتي: {busy} من {MAX_GLOBAL}\nمستني في الطابور: {q}\nطلباتك المستنية: {mine}\n'
              f'متوقع تبدأ: {"دلوقتي" if mine == 0 else str(eta) + " ثانية تقريبًا"}',
              f'🚦 Queue status\n\nRunning now: {busy} of {MAX_GLOBAL}\nWaiting: {q}\nYour waiting requests: {mine}\n'
              f'Starts in: {"now" if mine == 0 else str(eta) + "s approx."}')


def users_list_text(n=15):
    g = gstats()
    us = list(reversed(g.get('users') or []))[:n]
    if not us:
        return 'مفيش مستخدمين مسجلين بعد.'
    lines = [f'👥 آخر {len(us)} مستخدم:']
    for u in us:
        d = STATS.get(str(u)) or {}
        nm = ''
        try:
            nm = (uname(u) or '')[:16]
        except Exception:
            nm = ''
        lines.append(f'• {u} {nm} · ✅{int(d.get("ok") or 0)} ⚠️{int(d.get("fail") or 0)}'
                     + (' 🚫 محظور' if d.get('ban') else '')
                     + (f' · حد {d.get("lim")}' if d.get('lim') else ''))
    return '\n'.join(lines)


def admin_week_text():
    g = gstats()
    dd = g.get('dd') or {}
    days = sorted(dd)[-7:]
    if not days:
        return 'مفيش بيانات أسبوع لسه.'
    out = ['🗓 آخر 7 أيام:']
    tot_ok = tot_fail = 0
    for d in days:
        v = dd.get(d) or {}
        ok, fa = int(v.get('ok') or 0), int(v.get('fail') or 0)
        tot_ok += ok
        tot_fail += fa
        bar = '█' * min(20, ok)
        out.append(f'{d[5:]} ✅{ok} ⚠️{fa} {bar}')
    out.append(f'\nالإجمالي: ✅{tot_ok} · ⚠️{tot_fail} · نسبة النجاح {(tot_ok * 100 // max(1, tot_ok + tot_fail))}%')
    doms = sorted((g.get('dom') or {}).items(), key=lambda x: -int(x[1] or 0))[:5]
    if doms:
        out.append('أكثر المواقع: ' + '، '.join(f'{d} {n}' for d, n in doms))
    return '\n'.join(out)


def admin_log_text(n=20):
    if not ACTIVITY:
        return 'مفيش نشاط متسجل في التشغيل الحالي.'
    out = ['🧾 آخر %d حدث:' % min(n, len(ACTIVITY))]
    for ts, ch, ok, dm in ACTIVITY[-n:]:
        out.append(('%s ' % time.strftime('%H:%M', time.localtime(ts))) + ('✅' if ok else '⚠️') + f' {ch} · {dm}')
    return '\n'.join(out)


def admin_top_text(n=10):
    rows = [(k, v) for k, v in STATS.items() if k != '0' and isinstance(v, dict)]
    rows.sort(key=lambda kv: -int(kv[1].get('ok') or 0))
    rows = rows[:n]
    if not rows:
        return 'مفيش بيانات لسه.'
    out = [f'🏆 أكثر {len(rows)} مستخدم بينزّل:']
    for i, (k, v) in enumerate(rows, 1):
        nm = ''
        try:
            nm = (uname(int(k)) or '')[:14]
        except Exception:
            nm = ''
        out.append(f'{i}. {k} {nm} · ✅{int(v.get("ok") or 0)} ⚠️{int(v.get("fail") or 0)} · 📦{int(v.get("mb") or 0) // (1024 * 1024)}ميجا')
    return '\n'.join(out)


def admin_errors_text(n=10):
    if not ERRORS:
        return 'مفيش أخطاء متسجلة في التشغيل الحالي ✅'
    return '🧯 آخر الأخطاء:\n' + '\n'.join(f'• {t} · {c} · {k}: {m}' for t, c, k, m in ERRORS[-n:])


def done_kb(url):
    r = ref(url)
    return {'inline_keyboard': [
        [{'text': '⭐️ احفظ', 'callback_data': 'v|save'}],
        [{'text': '🎧 صوت MP3', 'callback_data': 'q|mp3|' + r}, {'text': '🎬 GIF', 'callback_data': 'q|gif|' + r}],
        [{'text': '✂️ أول 30 ثانية', 'callback_data': 'q|t30|' + r}]]}


def ref(url):
    k = uuid.uuid4().hex[:8]
    REQ[k] = url
    if len(REQ) > 800:
        for x in list(REQ)[:300]:
            REQ.pop(x, None)
    return k


def hist_page(chat, page=0, per=5):
    h = list(reversed(HIST.get(str(chat)) or []))
    pages = max(1, (len(h) + per - 1) // per)
    page = max(0, min(page, pages - 1))
    part = h[page * per:(page + 1) * per]
    if not h:
        return tr(chat, 'لسه ما نزّلتش حاجة. ابعتلي رابط.', 'Nothing downloaded yet. Send me a link.'), None
    lines = [tr(chat, 'آخر ما نزّلته:', 'Your recent downloads:')]
    rows = []
    for i, x in enumerate(part):
        lines.append(f'{page * per + i + 1}. {x["t"]}')
        rows.append([{'text': f'🔁 {x["t"][:32]}', 'callback_data': 'r|' + ref(x['u'])},
                     {'text': '🎛', 'callback_data': 'pm|' + ref(x['u'])}])
    nav = []
    if page > 0:
        nav.append({'text': '◀️', 'callback_data': f'h|{page - 1}'})
    if page < pages - 1:
        nav.append({'text': '▶️', 'callback_data': f'h|{page + 1}'})
    if nav:
        rows.append(nav)
    return '\n'.join(lines), {'inline_keyboard': rows}


def settings_view(chat):
    q = pref(chat, 'q', 'ask')
    doc = bool(pref(chat, 'doc', False))
    lang = pref(chat, 'lang', 'ar')
    txt = tr(chat, '⚙️ إعداداتك\n\nالجودة الافتراضية والنظام وطريقة الإرسال واللغة. اختار من الأزرار:',
             '⚙️ Your settings\n\nDefault quality, delivery and language. Tap a button:')
    kb = {'inline_keyboard': [
        [{'text': ('✅ ' if q == 'ask' else '') + tr(chat, 'اسألني كل مرة', 'Ask every time'), 'callback_data': 's|q|ask'}],
        [{'text': ('✅ ' if q == 'best' else '') + tr(chat, 'أفضل جودة تلقائيًا', 'Best quality automatically'), 'callback_data': 's|q|best'},
         {'text': ('✅ ' if q == 'small' else '') + tr(chat, 'أصغر حجم', 'Smallest size'), 'callback_data': 's|q|small'}],
        [{'text': ('✅ ' if q == 'auto' else '') + tr(chat, 'تلقائي: أعلى جودة تحت 40 ميجا', 'Auto: best under 40 MB'), 'callback_data': 's|q|auto'}],
        [{'text': ('✅ ' if doc else '') + tr(chat, 'إرسال كملف أصلي دايمًا', 'Always send as a file'), 'callback_data': 's|doc|%d' % (0 if doc else 1)}],
        [{'text': ('✅ ' if lang == 'ar' else '') + 'العربية', 'callback_data': 's|lang|ar'},
         {'text': ('✅ ' if lang == 'en' else '') + 'English', 'callback_data': 's|lang|en'}]]}
    return txt, kb


def mystats_text(chat):
    d = st(chat)
    ok = int(d.get('ok') or 0)
    fail = int(d.get('fail') or 0)
    total = ok + fail
    rate = (ok * 100 // total) if total else 0
    saved = len(d.get('saved') or [])
    left = quota_left(chat)
    rank = 1 + sum(1 for k, v in STATS.items() if k not in ('0', str(chat)) and int((v or {}).get('ok') or 0) > ok)
    dd = st(chat).get('dd') or {}
    wk = []
    for i in range(6, -1, -1):
        day = time.strftime('%Y-%m-%d', time.localtime(time.time() - i * 86400))
        v = dd.get(day) or {}
        n = int(v.get('ok') or 0)
        wk.append(('▁▂▃▄▅▆▇█'[min(7, n)]) if n else '·')
    week = ''.join(wk)
    wtot = sum(int((dd.get(time.strftime('%Y-%m-%d', time.localtime(time.time() - i * 86400))) or {}).get('ok') or 0) for i in range(7))
    used = mb_used(chat)
    cap = ('بلا حد' if is_owner(chat) else f'{QUOTA_MB} ميجا')
    return tr(chat,
              f'📊 إحصائياتك\n\n✅ نجح: {ok}\n⚠️ فشل: {fail}\n📈 نسبة النجاح: {rate}%\n🏅 ترتيبك بين المستخدمين: {rank}\n⭐️ محفوظاتك: {saved}\n'
              f'🎯 باقي لك النهاردة: {"بلا حد" if is_owner(chat) else left}\n📦 استهلكت النهاردة: {used // (1024 * 1024)} ميجا من {cap}\n'
              f'🗓 آخر 7 أيام: {week} ({wtot} تنزيل)\n🏅 شاراتك: {" · ".join(badges_of(chat)) if badges_of(chat) else "لسه بدري، كمّل تنزيل"}\n'
              f'🌐 أكثر مواقعك: {" · ".join(f"{d} {n}" for d, n in sorted((st(chat).get("dom") or {}).items(), key=lambda x: -int(x[1] or 0))[:3]) or "لسه مفيش"}',
              f'📊 Your stats\n\n✅ Success: {ok}\n⚠️ Failed: {fail}\n📈 Success rate: {rate}%\n🏅 Rank: {rank}\n⭐️ Saved: {saved}\n'
              f'🎯 Left today: {"unlimited" if is_owner(chat) else left}\n📦 Used today: {used // (1024 * 1024)} MB of {cap}')


def admin_text():
    g = gstats()
    doms = sorted((g.get('dom') or {}).items(), key=lambda x: -int(x[1] or 0))[:5]
    up = int(time.time() - START)
    busy = len(BUSY)
    q = sum(int(v or 0) for v in QUEUED.values())
    dd = g.get('dd') or {}
    today = dd.get(_day()) or {'ok': 0, 'fail': 0}
    yest = dd.get(sorted(dd)[-2] if len(dd) > 1 else '') or {'ok': 0, 'fail': 0}
    banned = sum(1 for k, v in STATS.items() if k != '0' and (v or {}).get('ban'))
    return ('🛠 لوحة المالك\n\n'
            f'👥 مستخدمون: {len(g.get("users") or [])} · 🚫 محظور: {banned}\n'
            f'📅 النهاردة: ✅{int(today.get("ok") or 0)} ⚠️{int(today.get("fail") or 0)} · إمبارح: ✅{int(yest.get("ok") or 0)} ⚠️{int(yest.get("fail") or 0)}\n'
            f'📊 الإجمالي: ✅{int(g.get("ok") or 0)} · ⚠️{int(g.get("fail") or 0)}\n'
            f'⏱ مدة التشغيل: {up // 3600} س {up % 3600 // 60} د\n'
            f'🔧 شغال دلوقتي: {busy} · في الطابور: {q} · سعة متوازية: {MAX_GLOBAL}\n'
            f'🎯 حد المستخدم اليومي: {QUOTA_FREE} · تهدئة: {COOLDOWN} ثانية · 🧯 أخطاء: {len(ERRORS)}\n\n'
            'أكثر المواقع:\n' + ('\n'.join(f'• {d}: {n}' for d, n in doms) if doms else '• لا يوجد بعد') + '\n\n'
            'أوامر المالك:\n'
            '/admin users — آخر المستخدمين\n'
            '/admin ban ID · /admin unban ID\n'
            '/admin limit ID رقم — حد يومي مخصص\n'
            '/admin errors — آخر الأخطاء\n'
            '/admin top — أكثر المستخدمين تنزيلًا\n'
            '/admin log — آخر الأحداث\n'
            '/admin week — ملخص الأسبوع\n'
            '/admin find ID — تفاصيل مستخدم\n'
            '/admin broadcast نص — رسالة للكل (بتأكيد)')



def human_err(e):
    e = str(e)
    return {
        'yt-blocked': 'يوتيوب غير متاح في البوت حاليًا (بيحجب الخوادم). جرّب تيك توك أو إنستجرام أو إكس.',
        'login': 'الرابط ده خاص أو محتاج تسجيل دخول، والبوت بيشتغل مع الروابط العامة بس.',
        'tiktok': 'مقدرتش أجيب فيديو تيك توك ده. تأكد إنه عام وما اتحذفش.',
        'net': 'في مشكلة اتصال مؤقتة. جرّب بعد دقيقة.',
    }.get(e, 'مقدرتش أقرأ الرابط ده. تأكد إنه فيديو عام وجرّب تاني.')


def probe(url):
    c = PCACHE.get(url)
    if c and time.time() - c[0] < 1800:
        return c[1], c[2]
    t, o = _probe(url)
    PCACHE[url] = (time.time(), t, o)
    if len(PCACHE) > 100:
        for k in list(PCACHE)[:50]:
            PCACHE.pop(k, None)
    return t, o


def _probe(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    if 'tiktok.com' in host:
        return probe_tiktok(url)
    return probe_ytdlp(url)


# ---------- download ----------
def fetch(src, path, cb=None):
    if not safe_host(src):
        raise RuntimeError('blocked')
    req = urllib.request.Request(src, headers={'User-Agent': UA})
    n = 0
    with _SAFE_OPENER.open(req, timeout=40) as r, open(path, 'wb') as f:
        total = int(r.headers.get('Content-Length') or 0)
        while True:
            c = r.read(1 << 16)
            if not c:
                break
            n += len(c)
            if cb:
                cb(n, total)
            if n > LIMIT:
                raise RuntimeError('toobig')
            f.write(c)
    return path


DL_ARGS = ['--concurrent-fragments', '4', '--retries', '3', '--fragment-retries', '5']


def do_download(url, o, d, cb=None, maxm=None):
    base = os.path.join(d, 'f')
    if o.get('src'):
        return fetch(o['src'], base + ('.mp3' if o['kind'] == 'audio' else '.mp4'), cb)
    if o['kind'] == 'audio':
        args = ['-x', '--audio-format', 'mp3', '--audio-quality', '5', '--max-filesize', maxm or LIMIT_M, '-o', base + '.%(ext)s', url]
        timeout = 600
    else:
        if o.get('fid'):
            sel = f"{o['fid']}+ba/{o['fid']}/b"
        else:
            h = o['h']
            sel = f'bv*[height<={h}]+ba/b[height<={h}]/b'
        args = ['-f', sel, '--merge-output-format', 'mp4', '--max-filesize', maxm or LIMIT_M, '-o', base + '.%(ext)s', url]
        timeout = 900
    rc, so, fs = 1, '', []
    for attempt in range(2):
        rc, so = ytdlp_progress(DL_ARGS + args, timeout, cb or (lambda a, b: None))
        fs = [x for x in os.listdir(d) if x.startswith('f.')]
        if (rc == 0 and fs) or 'larger than' in so or 'max-filesize' in so:
            break
        if attempt == 0:
            log('retry', str(rc))
            time.sleep(2)
    if rc != 0 or not fs:
        if 'larger than' in so or 'max-filesize' in so:
            raise RuntimeError('toobig')
        raise RuntimeError('fail')
    return os.path.join(d, fs[0])


def ffmpeg(args, timeout=900):
    try:
        return subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', *args],
                              capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        log('ffmpeg', type(e).__name__)
        return None


def parse_t(s):
    s = str(s or '').strip()
    try:
        if ':' in s:
            a, b = s.split(':', 1)
            return int(a) * 60 + int(float(b))
        return int(float(s))
    except Exception:
        return 0


def apply_proc(path, proc):
    mode = (proc or {}).get('mode')
    d = os.path.dirname(path)
    if not mode:
        return path
    if mode == 'mp3':
        out = os.path.join(d, 'out.mp3')
        ffmpeg(['-i', path, '-vn', '-acodec', 'libmp3lame', '-q:a', '4', out])
        return out if os.path.exists(out) and os.path.getsize(out) > 0 else path
    if mode == 'gif':
        a = max(0, int(proc.get('a') or 0))
        ln = min(10, max(1, int(proc.get('b') or 6)))
        out = os.path.join(d, 'out.gif')
        ffmpeg(['-ss', str(a), '-t', str(ln), '-i', path, '-vf', 'fps=12,scale=480:-1:flags=lanczos', '-loop', '0', out])
        return out if os.path.exists(out) and os.path.getsize(out) > 0 else path
    if mode == 'trim':
        a = max(0, int(proc.get('a') or 0))
        b = max(a + 1, int(proc.get('b') or (a + 30)))
        out = os.path.join(d, 'out.mp4')
        ffmpeg(['-ss', str(a), '-to', str(b), '-i', path, '-c', 'copy', '-movflags', '+faststart', out])
        if not (os.path.exists(out) and os.path.getsize(out) > 0):
            ffmpeg(['-ss', str(a), '-to', str(b), '-i', path, '-c:v', 'libx264', '-preset', 'veryfast', '-c:a', 'aac', out])
        return out if os.path.exists(out) and os.path.getsize(out) > 0 else path
    if mode == 'compress':
        dur = float(proc.get('dur') or 0) or 60.0
        target = 42.0 * 1024 * 1024
        kbps = int((target * 8 / max(1.0, dur)) / 1000) - 96
        kbps = max(220, min(2600, kbps))
        out = os.path.join(d, 'out.mp4')
        ffmpeg(['-i', path, '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', f'{kbps}k',
                '-maxrate', f'{kbps}k', '-bufsize', f'{kbps * 2}k', '-c:a', 'aac', '-b:a', '96k',
                '-movflags', '+faststart', out])
        return out if os.path.exists(out) and os.path.getsize(out) > 0 else path
    return path


def sub_job(chat, url):
    d = os.path.join(WORK, uuid.uuid4().hex)
    os.makedirs(d)
    try:
        send(chat, tr(chat, 'بجيب الترجمة ...', 'Fetching subtitles ...'))
        ytdlp(['--skip-download', '--write-subs', '--write-auto-subs', '--sub-langs', 'ar.*,en.*,ar,en',
               '--convert-subs', 'srt', '-o', os.path.join(d, 's.%(ext)s'), url], 240)
        fs = [f for f in os.listdir(d) if f.endswith('.srt')]
        if not fs:
            send(chat, tr(chat, 'الفيديو ده مفيش له ترجمة متاحة.', 'No subtitles are available for that video.'))
            return
        p = os.path.join(d, fs[0])
        r = upload('sendDocument', 'document', chat, p, {'caption': tr(chat, '💬 الترجمة', '💬 Subtitles')})
        if not r.get('ok'):
            send(chat, tr(chat, 'مقدرتش أبعت ملف الترجمة.', 'Could not send the subtitle file.'))
    except Exception as e:
        log('sub', type(e).__name__)
        send(chat, tr(chat, 'حصل خطأ وأنا بجيب الترجمة.', 'Something went wrong fetching subtitles.'))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def quick_job(chat, url, mode, a=None, b=None):
    if not is_owner(chat) and quota_left(chat) <= 0:
        send(chat, tr(chat, 'وصلت لحدك اليومي. الحد بيتجدد بكرة، أو تقدر تتابع من التطبيق.', 'You reached your daily limit. It resets tomorrow.'))
        return
    r = send(chat, tr(chat, 'جارٍ فحص الرابط ...', 'Checking the link ...'))
    mid = ((r or {}).get('result') or {}).get('message_id')
    try:
        title, opts = probe(url)
    except Exception as e:
        send(chat, human_err(str(e)))
        return
    if mode == 'mp3':
        o = next((x for x in opts if x['kind'] == 'audio'), None) or \
            {'key': 'au', 'kind': 'audio', 'label': 'MP3', 'size': 0, 'h': None, 'fid': None, 'src': None}
    else:
        vids = [x for x in opts if x['kind'] == 'video' and (not x['size'] or x['size'] <= LIMIT)]
        if not vids:
            edit(chat, mid, tr(chat, 'مفيش نسخة من الرابط ده تناسب حد تليجرام.', 'No version of that link fits the Telegram limit.'))
            return
        o = vids[-1]
    jid = uuid.uuid4().hex[:10]
    JOBS[jid] = {'url': url, 'options': [o], 'chat': chat, 'title': title, 't': time.time()}
    proc = None if mode == 'auto' else {'mode': mode, 'a': a, 'b': b}
    if mode == 'compress':
        proc['dur'] = (META.get(url) or {}).get('dur') or 0
    safe_submit(run_job, chat, mid, jid, o['key'], False, proc)


def run_job(chat, mid, jid, key, as_doc=False, proc=None):
    job = JOBS.get(jid)
    o = next((x for x in (job or {}).get('options', []) if x['key'] == key), None)
    if not job or not o:
        log('job', 'stale')
        send(chat, 'انتهت صلاحية الطلب، ابعت الرابط من جديد.')
        return
    if CANCEL_ALL.get(chat, 0) >= float((job or {}).get('t') or 0):
        edit(chat, mid, tr(chat, 'اتلغى كل اللي في الطابور ✅', 'Everything queued was cancelled ✅'))
        return
    pkey = key + ('|%s:%s:%s' % ((proc or {}).get('mode'), (proc or {}).get('a'), (proc or {}).get('b')) if proc else '')
    c = fc_get(chat, job['url'], pkey, as_doc)
    if c and c.get('fid'):
        kk = c.get('k') if c.get('k') in ('video', 'audio', 'document', 'animation') else 'document'
        meth = {'video': 'sendVideo', 'audio': 'sendAudio', 'document': 'sendDocument', 'animation': 'sendAnimation'}[kk]
        p = {'chat_id': chat, kk: c['fid'], 'caption': job.get('title') or ''}
        if kk == 'video':
            p['supports_streaming'] = 'true'
        r = api(meth, p, 120)
        if r.get('ok'):
            log('cache hit', kk, mb(c.get('s') or 0))
            STATS.setdefault(str(chat), {'ok': 0, 'fail': 0})['ok'] += 1
            met(True, chat, job['url'])
            edit(chat, mid, tr(chat, f'تم ⚡ من الكاش · {mb(c.get("s") or 0)} (من غير تنزيل جديد)',
                               f'Done ⚡ from cache · {mb(c.get("s") or 0)} (no new download)'), done_kb(job['url']))
            h = HIST.setdefault(str(chat), [])
            h.append({'t': (job.get('title') or '')[:60], 'u': job['url']})
            del h[:-10]
            save_state()
            return
        fc_del(chat, job['url'], pkey, as_doc)
    if QUEUED.get(chat, 0) >= MAXQ:
        send(chat, f'عندك {MAXQ} تنزيلات في الطابور، استنى لما يخلصوا.')
        return
    QUEUED[chat] = QUEUED.get(chat, 0) + 1
    qpos = QUEUED.get(chat, 1)
    if qpos > 1 or chat in BUSY:
        waiting = max(0, sum(int(v or 0) for v in QUEUED.values()) - qpos)
        edit(chat, mid, tr(chat, f'في الطابور ⏳ أنت رقم {qpos} · شغال دلوقتي {len(BUSY)} من {MAX_GLOBAL} · متوقع تبدأ خلال ~{waiting * 45} ثانية',
                           f'Queued ⏳ position {qpos} · {len(BUSY)} of {MAX_GLOBAL} running · starts in ~{waiting * 45}s'))
    if not GLOBAL_SLOTS.acquire(timeout=240):
        edit(chat, mid, tr(chat, 'السيرفر مشغول جدًا دلوقتي، جرّب بعد دقيقة.', 'The server is very busy, try again in a minute.'))
        QUEUED[chat] = max(0, QUEUED.get(chat, 1) - 1)
        return
    lk = CHAT_LOCKS.setdefault(chat, threading.Lock())
    lk.acquire()
    BUSY.add(chat)
    d = os.path.join(WORK, uuid.uuid4().hex)
    os.makedirs(d)
    t0 = time.time()
    try:
        edit(chat, mid, f'جارٍ التنزيل: {o["label"]} ...')
        last = [0.0]

        prev = [0.0, 0.0]

        def cb(done, total):
            if time.time() - last[0] < 4:
                return
            dt = max(0.2, time.time() - prev[0]) if prev[0] else 0
            sp = ((done - prev[1]) / dt / (1024 * 1024)) if dt and done > prev[1] else 0
            prev[0], prev[1] = time.time(), done
            last[0] = time.time()
            pct = f' {done * 100 // total}%' if total else ''
            speed = f' · {sp:.1f} م/ث' if sp > 0 else ''
            edit(chat, mid, f'جارٍ التنزيل: {o["label"]}{pct} ({mb(done)}' + (f' من {mb(total)})' if total else ')') + speed)
        path = do_download(job['url'], o, d, cb)
        if proc:
            edit(chat, mid, tr(chat, 'بجهّز الملف ...', 'Processing the file ...'))
            path = apply_proc(path, proc)
        nm = os.path.join(d, safe_name(job['title']) + os.path.splitext(path)[1])
        if nm != path:
            os.replace(path, nm)
            path = nm
        size = os.path.getsize(path)
        if CANCEL.get(chat, 0) >= float((job or {}).get('t') or 0):
            raise RuntimeError('cancelled')
        if size > LIMIT and o.get('kind') == 'video' and not proc and os.environ.get('NO_AUTOCOMPRESS') != '1':
            edit(chat, mid, tr(chat, f'الملف {mb(size)} أكبر من حد تليجرام، بضغطهولك تلقائيًا ...',
                               f'The file is {mb(size)}, over the Telegram limit. Compressing it for you ...'))
            path = apply_proc(path, {'mode': 'compress', 'dur': (META.get(job['url']) or {}).get('dur') or 0})
            p2 = os.path.join(d, safe_name(job['title']) + os.path.splitext(path)[1])
            if path != p2:
                os.replace(path, p2)
                path = p2
            size = os.path.getsize(path)
        if size > LIMIT:
            raise RuntimeError('toobig')
        if not is_owner(chat) and mb_used(chat) + size > QUOTA_MB * 1024 * 1024:
            raise RuntimeError('mbquota')
        edit(chat, mid, f'جارٍ الرفع ({mb(size)}) ...')
        pk = (proc or {}).get('mode')
        if as_doc:
            r = upload('sendDocument', 'document', chat, path, {'caption': job['title']})
        elif pk == 'gif':
            r = upload('sendAnimation', 'animation', chat, path, {'caption': job['title']})
        elif pk == 'mp3':
            r = upload('sendAudio', 'audio', chat, path, {'title': job['title']})
        elif o['kind'] == 'audio':
            r = upload('sendAudio', 'audio', chat, path, {'title': job['title']})
        else:
            r = upload('sendVideo', 'video', chat, path, {'caption': job['title'], 'supports_streaming': 'true'})
        if not r.get('ok'):
            r = upload('sendDocument', 'document', chat, path, {'caption': job['title']})
        if r.get('ok'):
            try:
                res = r.get('result') or {}
                for kk in ('video', 'audio', 'document', 'animation'):
                    v = res.get(kk)
                    if isinstance(v, dict) and v.get('file_id'):
                        fc_put(chat, job['url'], pkey, as_doc, kk, v['file_id'], job.get('title'), size)
                        break
            except Exception:
                pass
            log('job ok', o['kind'], mb(size))
            STATS.setdefault(str(chat), {'ok': 0, 'fail': 0})['ok'] += 1
            met(True, chat, job['url'])
            quota_take(chat)
            took = int(time.time() - t0)
            edit(chat, mid, (('تم يا ' + uname(chat)) if uname(chat) else 'تم') + f' ✅ في {took} ثانية · {mb(size)} · صلِّ على النبي', done_kb(job['url']))
            pk = st(chat).setdefault('pick', {})
            lab = str(o.get('label') or '')
            if lab:
                pk[lab] = int(pk.get(lab) or 0) + 1
                for k2 in list(pk):
                    if k2 != lab:
                        pk[k2] = 0
            h = HIST.setdefault(str(chat), [])
            h.append({'t': job['title'][:60], 'u': job['url'], 's': int(size), 'q': lab, 'd': _day()})
            del h[:-10]
            mb_add(chat, size)
            check_badge(chat)
            save_state()
        else:
            edit(chat, mid, 'تعذر رفع الملف إلى تليجرام. جرّب جودة أقل.')
    except RuntimeError as e:
        log('job fail', str(e))
        STATS.setdefault(str(chat), {'ok': 0, 'fail': 0})['fail'] += 1
        met(False, chat, (job or {}).get('url') or '')
        if str(e) == 'cancelled':
            edit(chat, mid, tr(chat, 'تم إلغاء التنزيل ✅', 'Download cancelled ✅'))
            return
        if str(e) == 'toobig':
            alt = next((x for x in (job or {}).get('options', []) if x['key'] != o['key'] and x['kind'] == o['kind']
                        and (x.get('size') or 0) and (x.get('size') or 0) < (o.get('size') or 10 ** 12)), None)
            if alt:
                edit(chat, mid, tr(chat, 'الملف كبير على تيليجرام، بجرّب %s ...' % alt['label'],
                                   'That file is too big for Telegram, trying %s ...' % alt['label']))
                safe_submit(run_job, chat, mid, jid, alt['key'], as_doc)
                return
        why = ''
        try:
            why = str(e)
        except Exception:
            why = ''
        m = {'toobig': f'الملف أكبر من حد تليجرام للبوتات ({LIMIT_TXT}). اختار جودة أقل، أو دوس زرار أرسل للتطبيق وانزّله من التطبيق مباشرة.',
             'mbquota': f'وصلت لحد الحجم اليومي ({QUOTA_MB} ميجا). الحد بيتجدد بكرة، وتقدر تكمل من التطبيق.'}.get(str(e), 'تعذر تنزيل الفيديو. جرّب جودة أخرى أو رابطًا آخر.')
        edit(chat, mid, m)
    except Exception as e:
        log('job error', type(e).__name__)
        ERRORS.append((time.strftime('%H:%M'), str(chat), type(e).__name__, str(e)[:120]))
        del ERRORS[:-40]
        edit(chat, mid, 'حصل خطأ أثناء التنزيل. جرّب مرة ثانية.')
    finally:
        BUSY.discard(chat)
        QUEUED[chat] = max(0, QUEUED.get(chat, 1) - 1)
        try:
            lk.release()
        except Exception:
            pass
        GLOBAL_SLOTS.release()
        shutil.rmtree(d, ignore_errors=True)
        JOBS.pop(jid, None) if False else None


def dur_txt(d):
    try:
        d = int(d)
        return f'{d // 60}:{d % 60:02d}'
    except Exception:
        return ''


PROBES = {}  # chat -> [timestamps]


# ---------- app distribution (always the latest release) ----------
GH_REPO = 'eslamahmedyosef12-cyber/Gooo'
APPC = {'t': 0, 'tag': None, 'n': 0, 'ver': '', 'url': '', 'size': 0, 'fid': {}}
APP_LOCK = threading.Lock()
APP_LAST = {}
APP_DIR = '/home/sandbox/tnzl-bot/appcache'


def _gh_headers():
    h = {'User-Agent': UA, 'Accept': 'application/vnd.github+json'}
    try:
        h['Authorization'] = 'token ' + open(GH_TOK_F).read().strip()
    except Exception:
        pass
    return h


def latest_app(force=False):
    """Newest tnzl-wswr-vN release on GitHub (checked at most every 5 min), so a new ship is picked up automatically."""
    if not force and APPC['tag'] and time.time() - APPC['t'] < 300:
        return APPC
    best = None
    for page in (1, 2, 3, 4, 5):
        try:
            req = urllib.request.Request(f'https://api.github.com/repos/{GH_REPO}/releases?per_page=100&page={page}', headers=_gh_headers())
            with urllib.request.urlopen(req, timeout=20) as r:
                rels = json.load(r)
        except Exception:
            break
        if not rels:
            break
        for r in rels:
            m = re.fullmatch(r'tnzl-wswr-v(\d+)', r.get('tag_name') or '')
            a = next((x for x in r.get('assets', []) if x['name'].endswith('.apk')), None)
            if m and a and (best is None or int(m.group(1)) > best[0]):
                best = (int(m.group(1)), r, a)
        if best or len(rels) < 100:
            break
    if not best:
        return APPC if APPC['tag'] else None
    n, r, a = best
    APPC.update(t=time.time(), tag=r['tag_name'], n=n, ver=(r.get('name') or '').replace('تنزيل', '').strip(), url=a['browser_download_url'], size=a['size'])
    return APPC


def send_app(chat):
    now = time.time()
    if now - APP_LAST.get(chat, 0) < 30:
        send(chat, 'استنى شوية، التطبيق جاي.')
        return
    APP_LAST[chat] = now
    a = latest_app()
    if not a:
        send(chat, 'مقدرتش أجيب نسخة التطبيق دلوقتي، جرّب بعد شوية.')
        return
    cap = f'تطبيق تنزيل، آخر نسخة {a["ver"]} ({mb(a["size"])})\nلو عندك نسخة قديمة، ثبّت دي فوقها وبياناتك هتفضل زي ما هي. صلِّ على النبي 💚'
    with APP_LOCK:
        fid = a['fid'].get(a['tag'])
        if fid:
            r = api('sendDocument', {'chat_id': chat, 'document': fid, 'caption': cap})
            if r.get('ok'):
                log('app', 'sent-cached', a['tag'])
                return
        m = send(chat, f'جارٍ تجهيز التطبيق ({mb(a["size"])}) ...')
        os.makedirs(APP_DIR, exist_ok=True)
        path = f'{APP_DIR}/{a["tag"]}.apk'
        try:
            if not (os.path.exists(path) and os.path.getsize(path) == a['size']):
                req = urllib.request.Request(a['url'], headers={'User-Agent': UA})
                with urllib.request.urlopen(req, timeout=120) as f, open(path + '.part', 'wb') as o:
                    shutil.copyfileobj(f, o)
                if os.path.getsize(path + '.part') != a['size']:
                    raise RuntimeError('size')
                os.replace(path + '.part', path)
            for old in os.listdir(APP_DIR):
                if old != a['tag'] + '.apk':
                    try:
                        os.remove(f'{APP_DIR}/{old}')
                    except Exception:
                        pass
        except Exception as e:
            log('app', 'fetch fail', type(e).__name__)
            send(chat, 'مقدرتش أجهّز التطبيق دلوقتي، جرّب بعد شوية.')
            return
        r = upload('sendDocument', 'document', chat, path, {'caption': cap})
        if r.get('ok'):
            a['fid'][a['tag']] = (r['result'].get('document') or {}).get('file_id')
            log('app', 'sent', a['tag'])
        else:
            log('app', 'upload fail', str(r.get('description'))[:40])
            send(chat, 'مقدرتش أبعت الملف دلوقتي، جرّب بعد شوية.')


def handle_link(chat, url):
    now = time.time()
    d0 = st(chat)
    if not is_owner(chat) and now - float(d0.get('last') or 0) < COOLDOWN:
        send(chat, tr(chat, 'استنى ثواني بين كل طلب والتاني 🙏', 'Please wait a few seconds between requests 🙏'))
        return
    d0['last'] = now
    seen = d0.get('seen') or {}
    if seen.get(url) and now - float(seen[url]) < DUP_WINDOW:
        send(chat, tr(chat, 'الرابط ده بعتهولي قبل شوية، هجيبهولك تاني 👇', 'You sent this link a moment ago, fetching it again 👇'))
    seen[url] = now
    d0['seen'] = {k: v for k, v in list(seen.items())[-25:]}
    if not is_owner(chat) and quota_left(chat) <= 0:
        send(chat, tr(chat, 'وصلت لحد التنزيلات النهاردة (%d). الحد بيتجدد بعد نص الليل بتوقيت القاهرة.' % QUOTA_FREE,
                      'You reached today\'s download limit (%d). It resets after midnight Cairo time.' % QUOTA_FREE))
        return
    ts = [x for x in PROBES.get(chat, []) if now - x < 60]
    if len(ts) >= 8:
        send(chat, 'بتبعت روابط كتير بسرعة، استنى دقيقة وكمّل.')
        return
    ts.append(now)
    PROBES[chat] = ts
    if YT_RE.match(url):
        jid = uuid.uuid4().hex[:8]
        JOBS[jid] = {'url': url, 't': time.time(), 'options': [{'label': 'YouTube', 'size': None, 'key': 'yt', 'kind': 'video'}], 'title': 'YouTube'}
        save_state()
        log('youtube', 'offer')
        deep = 'https://eslamahmedyosef12-cyber.github.io/Gooo/o.html#u=' + urllib.parse.quote(url, safe='')
        send(chat, '▶️ يوتيوب بيمنع السيرفرات، فالتنزيل بيتم من موبايلك أنت.\nاضغط "أرسل للتطبيق" وافتح تنزيل، هتلاقي الرابط في صندوق البوت 👇\n\nأو انسخ الرابط والصقه في التطبيق:\n' + url,
             {'inline_keyboard': [[{'text': '📲 أرسل للتطبيق', 'callback_data': f'a|{jid}'}],
                                  [{'text': '⚡ فتح مباشر (يحتاج نسخة 1.53 أو أحدث)', 'url': deep}]]})
        return
    r = send(chat, 'جارٍ فحص الرابط ...')
    mid = ((r or {}).get('result') or {}).get('message_id')
    try:
        title, opts = probe(url)
    except RuntimeError as e:
        log('probe fail', str(e))
        edit(chat, mid, human_err(e))
        return
    except subprocess.TimeoutExpired:
        log('probe fail', 'timeout')
        edit(chat, mid, 'الفحص أخد وقت طويل. جرّب تاني بعد شوية.')
        return
    except Exception as e:
        log('probe fail', type(e).__name__)
        edit(chat, mid, human_err('x'))
        return
    if not opts:
        edit(chat, mid, 'مفيش جودات متاحة للتنزيل في الرابط ده.')
        return
    jid = uuid.uuid4().hex[:8]
    JOBS[jid] = {'url': url, 't': time.time(), 'options': opts, 'title': title}
    save_state()
    meta = META.get(url) or {}
    info = [x for x in (meta.get('by'), dur_txt(meta.get('dur'))) if x]
    fit = [o for o in opts if o['kind'] == 'video' and (not o['size'] or o['size'] <= LIMIT)]
    pq = pref(chat, 'q', 'ask')
    if pq in ('best', 'small', 'auto') and fit:
        if pq == 'best':
            pick = fit[-1]
        elif pq == 'small':
            pick = sorted(fit, key=lambda x: (x['size'] or 0))[0]
        else:
            under = [x for x in fit if (x['size'] or 0) and x['size'] <= 40 * 1024 * 1024]
            pick = under[-1] if under else sorted(fit, key=lambda x: (x['size'] or 0))[0]
        as_doc = bool(pref(chat, 'doc', False))
        edit(chat, mid, tr(chat, 'بجيب %s تلقائيًا حسب إعداداتك (تقدر تغيّرها من /settings) ...' % pick['label'],
                           'Fetching %s automatically per your settings (change it in /settings) ...' % pick['label']))
        safe_submit(run_job, chat, mid, jid, pick['key'], as_doc)
        return
    lines = [title] + ([' · '.join(info)] if info else []) + ['', f'اختار الجودة (حد تليجرام للبوتات {LIMIT_TXT}):']
    pk = (st(chat).get('pick') or {})
    top = max(pk, key=lambda x: pk[x]) if pk else None
    hint = False
    if top and pk.get(top, 0) >= 3 and not st(chat).get('hinted') and pref(chat, 'q', 'ask') == 'ask':
        hint = True
        lines.append(tr(chat, f'ملاحظة: بتختار {top} على طول. تحب يبقى الافتراضي؟ /settings',
                        f'Note: you always pick {top}. Want it as default? /settings'))
        st(chat)['hinted'] = True
    rows = []
    if fit:
        best = fit[-1] if all(o['size'] for o in fit) else fit[len(fit) - 1]
        rows.append([{'text': f'⚡ أفضل جودة تناسب تليجرام ({best["label"]})', 'callback_data': f'd|{jid}|{best["key"]}'}])
    for o in opts:
        big = o['size'] and o['size'] > LIMIT
        lab = f'{o["label"]} · {mb(o["size"])}' + (' ⚠️ كبير' if big else '')
        rows.append([{'text': lab, 'callback_data': f'd|{jid}|{o["key"]}'}])
    if fit:
        rows.append([{'text': '📄 إرسال كملف أصلي (بدون ضغط)', 'callback_data': f'f|{jid}|{best["key"]}'}])
    rows.append([{'text': '📲 أرسل للتطبيق (للملفات الكبيرة)', 'callback_data': f'a|{jid}'}])
    if hint:
        rows.append([{'text': '⚙️ خليها تلقائي (أعلى جودة تحت 40 ميجا)', 'callback_data': 's|q|auto'}])
    kb = {'inline_keyboard': rows}
    thumb = meta.get('thumb')
    sent = False
    if thumb and thumb.startswith('http'):
        r2 = api('sendPhoto', {'chat_id': chat, 'photo': thumb, 'caption': '\n'.join(lines)[:1000], 'reply_markup': kb})
        if r2.get('ok'):
            sent = True
            api('deleteMessage', {'chat_id': chat, 'message_id': mid})
    if not sent:
        edit(chat, mid, '\n'.join(lines), kb)
    if len(JOBS) > 200:
        for k in list(JOBS)[:100]:
            JOBS.pop(k, None)


BROADCAST = {}


def broadcast_run(chat, msg):
    if not is_owner(chat) or not msg:
        return
    users = list(gstats().get('users') or [])
    sent = 0
    failed = 0
    for u in users:
        try:
            r = send(int(u), msg)
            if r.get('ok'):
                sent += 1
            else:
                failed += 1
        except Exception:
            failed += 1
        time.sleep(0.05)
    log('broadcast', sent, failed)
    send(chat, f'تم الإرسال: {sent} وصلت، {failed} فشلت.')


FAST = ThreadPoolExecutor(max_workers=16)      # probes, app, exports, subtitles, admin jobs
HEAVY = {'run_job', 'quick_job', 'music_run'}  # long downloads keep their own small pool


def safe_submit(fn, chat, *a):
    def run():
        try:
            fn(chat, *a)
        except Exception as e:
            log('task error', type(e).__name__)
            try:
                send(chat, 'حصل خطأ غير متوقع. جرّب تاني بعد شوية.')
            except Exception:
                pass
    pool = POOL if getattr(fn, '__name__', '') in HEAVY else FAST
    try:
        pool.submit(run)
    except Exception:
        log('pool full', getattr(fn, '__name__', '?'))


WELCOME = ('صلِّ على النبي يا صاحبي 💚\n\nأهلًا بيك في تنزيل بوت 👋\n\nابعتلي رابط فيديو وأنا أنزّله وأبعتهولك هنا.\n'
           '• تيك توك: بدون علامة مائية\n• إنستجرام (منشورات وريلز عامة) وفيسبوك وإكس (تويتر)\n• يوتيوب: بيتحوّل للتطبيق بزرار واحد (السيرفر محظور منه) · ريديت غير متاح حاليًا\n• كل رابط: فيديو بجودات أو صوت MP3 فقط\n• المنشورات العامة فقط، وأي منصة ممكن تتغير وتتوقف مؤقتًا\n\n'
           f'حد تليجرام للبوتات {LIMIT_TXT}، فهوريك الأحجام قبل التنزيل.\n\n• روابط متعددة (حتى 3) في رسالة واحدة · ⚡ أفضل جودة تلقائيًا · شغال في المجموعات كمان\n\nلربط البوت بالتطبيق: /link الكود (من إعدادات التطبيق). لفك الربط: /unlink\nآخر تنزيلاتك: /history · إعداداتك: /settings · محفوظاتك: /saved · إحصائياتك: /mystats · إيقاف: /cancel\nمجلدات: /save اسم-المجلد · بحث في تنزيلاتك: /find كلمة · نسخة من بياناتك: /export · حالة الطابور: /queue\nمعالجة: /mp3 الرابط · /gif الرابط [من] [مدة] · /trim الرابط من إلى · /compress الرابط · /sub الرابط\nدفعة روابط: /batch رابط رابط · تفاصيل آخر تنزيل: /last · إعادة تسمية: /rename الاسم\nتحميل تطبيق تنزيل (آخر نسخة): /app')
LINKS = {
    'tg': 'https://t.me/Gx_o5',
    'wa': 'https://wa.me/201144864084',
    'fb': 'https://www.facebook.com/profile.php?id=61597513671526',
    'hub': 'https://goo-hub.surge.sh',
    'channel': 'https://t.me/AzharGoo2027',
    'site': 'https://eslamahmedyosef12-cyber.github.io/Gooo/site/',
}
LINKS_TXT = ('👤 المصري Goo\n\n'
             'كل حساب هنا رسمي ومتأكد منه، ولو اتغيّر بيتحدّث من مكان واحد.\n\n'
             f'• تليجرام: {LINKS["tg"]}\n'
             f'• واتساب: {LINKS["wa"]}\n'
             f'• فيسبوك: {LINKS["fb"]}\n'
             f'• GOO Hub: {LINKS["hub"]}\n'
             f'• قناة المراجعات: {LINKS["channel"]}\n'
             f'• الموقع: {LINKS["site"]}')
LINKS_KB = {'inline_keyboard': [
    [{'text': '✈️ تليجرام', 'url': LINKS['tg']}, {'text': '💬 واتساب', 'url': LINKS['wa']}],
    [{'text': '📘 فيسبوك', 'url': LINKS['fb']}, {'text': '🧩 GOO Hub', 'url': LINKS['hub']}],
    [{'text': '📢 قناة المراجعات', 'url': LINKS['channel']}, {'text': '🌐 الموقع', 'url': LINKS['site']}]]}
HELP_TXT = ('📖 دليل تنزيل بوت\n\n'
            '🎬 التنزيل\n'
            '• ابعت أي رابط: تيك توك، إنستجرام، فيسبوك، إكس\n'
            '• /batch رابط رابط — لحد 5 روابط مرة واحدة\n'
            '• /mp3 · /gif · /trim · /compress · /sub — معالجة وتحويل\n'
            '• /cancel أو /cancel all — إيقاف\n\n'
            '⭐️ التنظيم\n'
            '• /save اسم-مجلد · /saved · /find كلمة · /pin تثبيت\n'
            '• /last · /rename · /export · /clear\n\n'
            '⚙️ الحساب\n'
            '• /settings الجودة واللغة وطريقة الإرسال\n'
            '• /mystats إحصائياتك وشاراتك · /status حالة البوت · /queue الطابور\n'
            '• /report مشكلة للمطوّر · /app تحميل التطبيق · /link ربط التطبيق\n'
            '• /links كل روابطي الرسمية\n\n'
            'المطوّر: المصري Goo · /dev')
APP_KB = {'inline_keyboard': [
    [{'text': '📥 حمّل تطبيق تنزيل', 'callback_data': 'g|app'}],
    [{'text': '🎧 احذف الموسيقى', 'callback_data': 'g|music'}],
    [{'text': '📜 تنزيلاتي', 'callback_data': 'g|hist'}, {'text': '📊 إحصائياتي', 'callback_data': 'g|stats'}],
    [{'text': '🔗 روابطي', 'callback_data': 'g|links'}],
    [{'text': '🔗 ربط التطبيق', 'callback_data': 'g|link'}, {'text': '❓ مساعدة', 'callback_data': 'g|help'}],
    [{'text': '🧩 GOO Hub', 'url': LINKS['hub']}, {'text': '👤 المصري Goo', 'callback_data': 'g|dev'}]]}
DEV_TXT = '👤 المطوّر\n\nالمصري Goo\nالمطوّر وصاحب المشروع\n\nمطوّر مصري بيحب التكنولوجيا والذكاء الاصطناعي، وصاحب مشروع «تنزيل». شغله كله على تطبيقات بسيطة وقوية تسهّل حياة الناس، وتجمع بين فكرة جديدة وسهولة في الاستخدام.\n\nصلِّ على النبي يا صاحبي 💚'
DEV_KB = LINKS_KB
START_TXT = ('ابعتلي أي رابط فيديو وأنا أجيبهولك 🎬\n\n🎵 تيك توك  ·  📸 إنستجرام  ·  📘 فيسبوك  ·  X إكس\n'
             '▶️ يوتيوب: بضغطة واحدة يفتح في التطبيق\n\nوالباقي من الأزرار اللي تحت 👇\n\n👤 المصري Goo · /dev أو /links\n\n⚙️ /settings للجودة واللغة · ⭐️ /saved محفوظاتك · 📊 /mystats إحصائياتك')


def send_to_app(chat, jid):
    j = JOBS.get(jid)
    if not j:
        log('push', 'stale-job')
        send(chat, 'الرابط ده قديم، ابعته تاني.')
        return
    o = j['options'][0]
    try:
        ok = sb('tnzl_push', p_bot=SB_BOT, p_chat=chat, p_url=j['url'], p_title=(j['title'] or '')[:300], p_quality=str(o['label'])[:40], p_size=o['size'] or None)
    except RuntimeError as e:
        send(chat, 'بعتّ كتير، استنى دقيقة.' if str(e) == 'rate' else 'مقدرتش أبعت للتطبيق دلوقتي، جرّب بعد شوية.')
        return
    log('push', 'ok' if ok else 'not-linked')
    send(chat, 'اتبعت للتطبيق ✅ افتح تنزيل وهتلاقيه في صندوق البوت، وهيسألك قبل ما ينزّل.' if ok else 'التطبيق مش مربوط. افتح التطبيق، اضغط ربط البوت وابعتلي /link والكود.')


MEDIA = {}          # short id -> dict(chat, file_id, kind, name, size, dur)
MUSIC_LAST = {}     # chat -> last start time
MUSIC_INTRO = ('🎧 حذف الموسيقى\n\nابعتلي فيديو أو ملف صوتي، وهرجّعهولك من غير موسيقى مع إبقاء الصوت البشري (الكلام والغناء).\n\n'
               'للأمانة: بيشيل الموسيقى والآلات والمؤثرات الخلفية، والنتيجة بتتفاوت حسب الملف. المعالجة بتاخد من 2 لـ 25 دقيقة حسب الطول (حد أقصى 20 دقيقة للملف)، '
               'وهبعتلك الملف أول ما يخلص.')


def media_of(m):
    for key, kind in (('video', 'video'), ('audio', 'audio'), ('voice', 'audio'), ('video_note', 'video')):
        x = m.get(key)
        if x:
            return kind, x
    d = m.get('document')
    if d:
        mt = (d.get('mime_type') or '')
        if mt.startswith('video/'):
            return 'video', d
        if mt.startswith('audio/'):
            return 'audio', d
    return None, None


def handle_media(chat, m):
    kind, x = media_of(m)
    if not x:
        return
    size = x.get('file_size') or 0
    cap = 200 * 1048576 if LOCAL else 20 * 1048576
    if size > cap:
        send(chat, 'الملف كبير (%s). الحد الأقصى دلوقتي %s.' % (mb(size), 'نحو 200 ميجا' if LOCAL else '20 ميجا'))
        return
    if (x.get('duration') or 0) > 1200:
        send(chat, 'الملف أطول من 20 دقيقة. ابعت ملف أقصر.')
        return
    mid = uuid.uuid4().hex[:8]
    name = safe_name(x.get('file_name') or x.get('title') or ('video' if kind == 'video' else 'audio'))
    name = re.sub(r'\.[A-Za-z0-9]{2,4}$', '', name)[:40]
    MEDIA[mid] = {'chat': chat, 'file_id': x['file_id'], 'kind': kind, 'name': name, 'size': size, 'dur': x.get('duration') or 0}
    if len(MEDIA) > 200:
        for k in list(MEDIA)[:100]:
            MEDIA.pop(k, None)
    what = 'الفيديو' if kind == 'video' else 'الملف الصوتي'
    send(chat, f'وصلني {what} ({mb(size) if size else "الحجم غير معروف"}). أشيل الموسيقى وأسيب الصوت البشري؟',
         {'inline_keyboard': [[{'text': '🎧 ابدأ حذف الموسيقى', 'callback_data': 'm|' + mid}]]})


def music_run(chat, mid):
    j = MEDIA.get(mid)
    if not j or j['chat'] != chat:
        send(chat, 'الطلب ده قديم، ابعت الملف تاني.')
        return
    if time.time() - MUSIC_LAST.get(chat, 0) < 180:
        send(chat, 'استنى دقيقتين تلاتة لحد ما الطلب اللي قبله يخلص، وبعدين ابعت.')
        return
    gh = '/home/sandbox/.signing/github_token.txt'
    if STANDBY or not os.path.exists(gh) or not SB_SVC:
        send(chat, 'الخدمة دي شغالة من البوت الأساسي وهو بيرجع دلوقتي. ابعت الملف تاني بعد دقيقتين.')
        return
    MUSIC_LAST[chat] = time.time()
    send(chat, 'بجهّز الملف للمعالجة ... 🎧')
    try:
        fi = api('getFile', {'file_id': j['file_id']})
        if not fi.get('ok'):
            send(chat, 'تليجرام مش راضي يسلّمني الملف ده (غالبًا كبير). جرّب ملف أصغر.')
            MUSIC_LAST.pop(chat, None)
            return
        fp = fi['result']['file_path']
        if LOCAL and fp.startswith('/'):
            data = open(fp, 'rb').read()
        else:
            with urllib.request.urlopen(f'https://api.telegram.org/file/bot{TOKEN}/{fp}', timeout=180) as r:
                data = r.read()
        ext = os.path.splitext(fp)[1][:5] or ('.mp4' if j['kind'] == 'video' else '.mp3')
        obj = 'in-%s%s' % (uuid.uuid4().hex[:12], re.sub(r'[^A-Za-z0-9.]', '', ext))
        storage('POST', 'tnzl-tmp/' + obj, data, 'application/octet-stream')
        url = f'{SB_HOST}/storage/v1/object/public/tnzl-tmp/{obj}'
        del data
        body = json.dumps({'ref': 'main', 'inputs': {'url': url, 'chat': str(chat), 'kind': j['kind'], 'name': j['name']}}).encode()
        rq = urllib.request.Request('https://api.github.com/repos/eslamahmedyosef12-cyber/Gooo/actions/workflows/music.yml/dispatches', body,
                                    {'Authorization': 'token ' + open(gh).read().strip(), 'Accept': 'application/vnd.github+json'})
        urllib.request.urlopen(rq, timeout=30).read()
        log('music', 'dispatched', j['kind'], j['size'])
        send(chat, 'بدأت المعالجة ✅ هتوصلك النتيجة هنا لوحدها (من 2 لـ 25 دقيقة). تقدر تكمّل استخدام البوت عادي.')
    except Exception as e:
        log('music', 'fail', type(e).__name__)
        MUSIC_LAST.pop(chat, None)
        send(chat, 'حصلت مشكلة وأنا بجهّز الملف. جرّب تاني بعد شوية.')

# ---- owner-only video hosting: a document sent by the owner is published as an asset of the goo-videos release ----
OWNER_F = '/home/sandbox/tnzl-bot/owner_id'      # numeric Telegram user id; handler stays off while this file is missing
GH_TOK_F = '/home/sandbox/.signing/github_token.txt'
GH_REPO = 'eslamahmedyosef12-cyber/Gooo'
VID_TAG = 'goo-videos'
VID_MAX = 1990 * 1048576
VID_LOCK = threading.Lock()


def vid_owner():
    try:
        v = open(OWNER_F).read().strip()
    except OSError:
        return None
    return int(v) if v.isdigit() else None


def vid_is_owner_doc(m):
    o = vid_owner()
    f, ch = m.get('from') or {}, m.get('chat') or {}
    return bool(o and f.get('id') == o and ch.get('id') == o and ch.get('type') == 'private'
                and m.get('document') and (m.get('caption') or '').strip())


def vid_parse_caption(c):
    parts = [x.strip() for x in re.split(r'\s*\|\s*|\n+', c.strip()) if x.strip()]
    return (parts[0][:120] if parts else ''), (parts[1][:80] if len(parts) > 1 else '')


def _gh(method, url, data=None, ctype='application/json', timeout=60, length=None):
    h = {'Authorization': 'token ' + open(GH_TOK_F).read().strip(), 'Accept': 'application/vnd.github+json'}
    if data is not None:
        h['Content-Type'] = ctype
        if length is not None:
            h['Content-Length'] = str(length)
    req = urllib.request.Request(url, data, h, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return json.loads(b) if b else None


def _sha_file(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''):
            h.update(ch)
    return h.hexdigest()


def vid_publish(path, title, subject, tag=None):
    """Upload a local mp4 as videoN.mp4 to the release `tag`, verify it, return a dict. Never touches videos.json."""
    import hashlib
    tag = tag or VID_TAG
    size = os.path.getsize(path)
    sha = _sha_file(path)
    with VID_LOCK:
        rel = _gh('GET', f'https://api.github.com/repos/{GH_REPO}/releases/tags/{tag}')
        assets = _gh('GET', f'https://api.github.com/repos/{GH_REPO}/releases/{rel["id"]}/assets?per_page=100') or []
        nums = [int(x.group(1)) for a in assets for x in [re.fullmatch(r'video(\d+)\.mp4', a['name'])] if x]
        name = 'video%d.mp4' % ((max(nums) if nums else 0) + 1)
        label = (title + (' | ' + subject if subject else ''))[:200]
        up = f'https://uploads.github.com/repos/{GH_REPO}/releases/{rel["id"]}/assets?name={name}&label={urllib.parse.quote(label)}'
        with open(path, 'rb') as f:
            a = _gh('POST', up, f, 'video/mp4', 3600, size)
        url = f'https://github.com/{GH_REPO}/releases/download/{tag}/{name}'
        try:
            if a.get('state') != 'uploaded' or a.get('size') != size:
                raise RuntimeError('size')
            rq = urllib.request.Request(url, headers={'Range': 'bytes=0-99'})
            with urllib.request.urlopen(rq, timeout=60) as r:
                if r.status != 206:
                    raise RuntimeError('range')
            h = hashlib.sha256()
            n = 0
            with urllib.request.urlopen(url, timeout=600) as r:
                for ch in iter(lambda: r.read(1 << 20), b''):
                    h.update(ch)
                    n += len(ch)
            if n != size or h.hexdigest() != sha:
                raise RuntimeError('hash')
        except Exception:
            try:
                _gh('DELETE', f'https://api.github.com/repos/{GH_REPO}/releases/assets/{a["id"]}')
            except Exception:
                pass
            raise
    res = {'name': name, 'url': url, 'size': size, 'sha256': sha, 'title': title, 'subject': subject, 'tag': tag}
    if tag == VID_TAG:
        with open('/home/sandbox/tnzl-bot/videos_log.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(res, ensure_ascii=False) + '\n')
    return res


def vid_publish_msg(chat, m):
    d = m['document']
    title, subject = vid_parse_caption(m.get('caption') or '')
    size = d.get('file_size') or 0
    fname = (d.get('file_name') or '').lower()
    if STANDBY or not LOCAL:
        send(chat, 'الرفع شغال من البوت الأساسي بس وهو بيرجع دلوقتي. ابعت الملف تاني بعد دقيقتين.')
        return
    if not (fname.endswith('.mp4') or d.get('mime_type') == 'video/mp4'):
        send(chat, 'الملف لازم يكون mp4. حوّله وابعته تاني.')
        return
    if not title:
        send(chat, 'اكتب في الكابشن: العنوان | المادة')
        return
    if size > VID_MAX:
        send(chat, 'الملف أكبر من 1.9 جيجا.')
        return
    send(chat, 'وصلني الفيديو (%s). بجهّزه وأرفعه، ممكن ياخد كام دقيقة ... ⏳' % mb(size))
    fi = api('getFile', {'file_id': d['file_id']}, 900)
    fp = (fi.get('result') or {}).get('file_path') if fi.get('ok') else None
    if not fp or not fp.startswith('/') or not os.path.exists(fp):
        send(chat, 'تليجرام مسلّمنيش الملف. ابعته تاني بعد شوية.')
        return
    try:
        r = vid_publish(fp, title, subject)
    except Exception as e:
        log('vidpub', 'fail', type(e).__name__)
        send(chat, 'الرفع فشل (%s) ومفيش حاجة اتنشرت. ابعت الملف تاني.' % type(e).__name__)
        return
    log('vidpub', 'ok', r['name'], r['size'])
    try:
        os.remove(fp)
    except OSError:
        pass
    send(chat, 'اترفع وتأكدت منه ✅\n%s\nالعنوان: %s\nالمادة: %s\nالحجم: %d بايت\nsha256: %s\n%s' % (
        r['name'], r['title'], r['subject'] or '-', r['size'], r['sha256'], r['url']))



CMDS = ('/start', '/app', '/history', '/status', '/stats', '/link', '/unlink', '/help', '/dev', '/name', '/music',
        '/settings', '/saved', '/save', '/mystats', '/cancel', '/find', '/export', '/queue', '/mp3', '/gif', '/trim', '/compress', '/sub',
        '/batch', '/last', '/rename', '/clear', '/report', '/again', '/pin', '/unpin', '/links', '/activity')


def near_command(text):
    """Closest known command for a mistyped one, or None when nothing is close enough."""
    w = (text.split() or [''])[0].lower()
    if not w.startswith('/') or len(w) < 3 or w in CMDS:
        return None
    best, score = None, 0.0
    for c in CMDS:
        r = difflib.SequenceMatcher(None, w, c).ratio()
        if r > score:
            best, score = c, r
    if best and score >= 0.8 and abs(len(w) - len(best)) <= 2:
        return best
    return None


UPD_POOL = ThreadPoolExecutor(max_workers=32)
UPD_LOCK = {}
UPD_OPEN = {'n': 0}
MAX_OPEN_UPDATES = 800


def _chat_lock(c):
    lk = UPD_LOCK.get(c)
    if lk is None:
        lk = UPD_LOCK[c] = threading.Lock()
        if len(UPD_LOCK) > 5000:
            for k in list(UPD_LOCK)[:1000]:
                if k != c:
                    UPD_LOCK.pop(k, None)
    return lk


def submit_update(u):
    """Run one Telegram update on a worker so a slow reply never blocks the polling loop."""
    if UPD_OPEN['n'] >= MAX_OPEN_UPDATES:
        return
    UPD_OPEN['n'] += 1

    def run():
        c = ((u.get('message') or {}).get('chat') or {}).get('id') or \
            (((u.get('callback_query') or {}).get('message') or {}).get('chat') or {}).get('id')
        lk = _chat_lock(c) if c else None
        ok = False
        try:
            if lk is not None:
                ok = lk.acquire(timeout=10)
            handle(u)
        except Exception as e:
            log('handle error', type(e).__name__)
        finally:
            if lk is not None and ok:
                try:
                    lk.release()
                except Exception:
                    pass
            UPD_OPEN['n'] -= 1
    try:
        UPD_POOL.submit(run)
    except Exception:
        UPD_OPEN['n'] -= 1


def handle(u):
    k = 'cb' if 'callback_query' in u else 'msg'
    c = ((u.get('message') or {}).get('chat') or {}).get('id') or ((u.get('callback_query') or {}).get('message') or {}).get('chat', {}).get('id')
    t = re.sub(r'^(/\w+)@\w+', r'\1', (u.get('message') or {}).get('text') or '')
    log('update', k, 'chat', c, 'cmd', t.split()[0][:12] if t.startswith('/') else ('url' if URL_RE.search(t) else 'text'))
    if 'callback_query' in u:
        q = u['callback_query']
        if not isinstance(q.get('id'), str) or not isinstance(q.get('message'), dict):
            return
        data = q.get('data') or ''
        if not isinstance(data, str) or len(data) > 64 or '|' not in data and data not in ('n|skip',):
            try:
                api('answerCallbackQuery', {'callback_query_id': q['id'], 'text': 'زر غير معروف'})
            except Exception:
                pass
            return
        api('answerCallbackQuery', {'callback_query_id': q['id']})
        parts = data.split('|')
        if len(parts) == 2 and parts[0] == 'n' and parts[1] == 'skip':
            cid = q['message']['chat']['id']
            PENDING.discard(cid)
            set_user(cid, '', True)
            send(cid, 'تمام 💚 ' + START_TXT + '\n\nولو حبيت تسجّل اسمك بعدين: /name اسمك', APP_KB)
            return
        if len(parts) == 2 and parts[0] == 'g' and parts[1] == 'music':
            send(q['message']['chat']['id'], MUSIC_INTRO)
            return
        if len(parts) == 2 and parts[0] == 'm':
            safe_submit(music_run, q['message']['chat']['id'], parts[1])
            return
        if len(parts) == 2 and parts[0] == 'g' and parts[1] == 'links':
            send(q['message']['chat']['id'], LINKS_TXT, LINKS_KB)
            return
        if len(parts) == 2 and parts[0] == 'g' and parts[1] in ('hist', 'stats', 'help', 'link', 'dev'):
            mm = q['message']
            cmd = {'hist': '/history', 'stats': '/stats', 'help': '/help', 'link': '/link', 'dev': '/dev'}[parts[1]]
            handle({'message': {'chat': mm['chat'], 'text': cmd}})
            return
        if len(parts) == 2 and parts[0] == 'g' and parts[1] == 'app':
            safe_submit(send_app, q['message']['chat']['id'])
            return
        if len(parts) == 3 and parts[0] == 's' and parts[1] == 'q':
            set_pref(q['message']['chat']['id'], 'q', parts[2])
            c = q['message']['chat']['id']
            txt, kb = settings_view(c)
            api('editMessageText', {'chat_id': c, 'message_id': q['message']['message_id'], 'text': txt, 'reply_markup': kb})
            return
        if len(parts) == 3 and parts[0] == 's' and parts[1] == 'doc':
            c = q['message']['chat']['id']
            set_pref(c, 'doc', parts[2] == '1')
            txt, kb = settings_view(c)
            api('editMessageText', {'chat_id': c, 'message_id': q['message']['message_id'], 'text': txt, 'reply_markup': kb})
            return
        if len(parts) == 3 and parts[0] == 's' and parts[1] == 'lang':
            c = q['message']['chat']['id']
            set_pref(c, 'lang', parts[2])
            txt, kb = settings_view(c)
            api('editMessageText', {'chat_id': c, 'message_id': q['message']['message_id'], 'text': txt, 'reply_markup': kb})
            return
        if len(parts) == 2 and parts[0] == 'h':
            c = q['message']['chat']['id']
            try:
                page = int(parts[1])
            except Exception:
                page = 0
            txt, kb = hist_page(c, page)
            api('editMessageText', {'chat_id': c, 'message_id': q['message']['message_id'], 'text': txt, 'reply_markup': kb})
            return
        if len(parts) == 2 and parts[0] == 'r':
            c = q['message']['chat']['id']
            u2 = REQ.get(parts[1])
            if not u2:
                send(c, tr(c, 'الطلب ده قديم، ابعت الرابط تاني.', 'That request expired, send the link again.'))
                return
            send(c, tr(c, 'بجيب الرابط تاني ...', 'Fetching that link again ...'))
            safe_submit(handle_link, c, u2)
            return
        if len(parts) == 2 and parts[0] == 'v':
            c = q['message']['chat']['id']
            h = HIST.get(str(c)) or []
            if parts[1] == 'save' and h:
                d = st(c)
                sv = d.setdefault('saved', [])
                last = h[-1]
                if all(x.get('u') != last['u'] for x in sv):
                    sv.append({'t': last['t'][:60], 'u': last['u']})
                    del sv[:-20]
                    save_state()
                send(c, tr(c, 'تم الحفظ في محفوظاتك ⭐️ (/saved)', 'Saved to your bookmarks ⭐️ (/saved)'))
            return
        if len(parts) == 3 and parts[0] == 'x' and parts[1] == 'bcast':
            c = q['message']['chat']['id']
            if not is_owner(c):
                return
            if parts[2] != 'yes':
                send(c, 'اتلغى الإرسال.')
                return
            safe_submit(broadcast_run, c, BROADCAST.get(c) or '')
            return
        if len(parts) == 2 and parts[0] == 'pm':
            c = q['message']['chat']['id']
            u2 = REQ.get(parts[1])
            if not u2:
                send(c, tr(c, 'الطلب ده قديم، ابعت الرابط تاني.', 'That request expired, send the link again.'))
                return
            api('editMessageText', {'chat_id': c, 'message_id': q['message']['message_id'],
                                    'text': tr(c, '🎛 اختار المعالجة اللي تحبها للرابط ده:', '🎛 Pick what to do with that link:'),
                                    'reply_markup': {'inline_keyboard': [
                                        [{'text': '🎧 صوت MP3', 'callback_data': 'q|mp3|' + parts[1]},
                                         {'text': '🎬 GIF', 'callback_data': 'q|gif|' + parts[1]}],
                                        [{'text': '✂️ أول 30 ثانية', 'callback_data': 'q|t30|' + parts[1]},
                                         {'text': '🗜 ضغط لحجم مناسب', 'callback_data': 'q|comp|' + parts[1]}]]}})
            return
        if len(parts) == 3 and parts[0] == 'q':
            c = q['message']['chat']['id']
            u2 = REQ.get(parts[2])
            if not u2:
                send(c, tr(c, 'الطلب ده قديم، ابعت الرابط تاني.', 'That request expired, send the link again.'))
                return
            if parts[1] == 't30':
                safe_submit(quick_job, c, u2, 'trim', 0, 30)
            elif parts[1] == 'comp':
                safe_submit(quick_job, c, u2, 'compress')
            elif parts[1] in ('mp3', 'gif'):
                safe_submit(quick_job, c, u2, parts[1])
            return
        if len(parts) == 2 and parts[0] == 'sg':
            c = q['message']['chat']['id']
            names = sorted(folders_of(c))
            folder = None
            if parts[1] != 'all':
                try:
                    folder = names[int(parts[1])]
                except Exception:
                    folder = None
            rows = saved_items_kb(c, folder)
            txt = (f'📁 {folder}' if folder else tr(c, '⭐️ كل محفوظاتك', '⭐️ All your bookmarks'))
            if not rows:
                txt += '\n\n' + tr(c, 'المجلد فاضي.', 'This folder is empty.')
            api('editMessageText', {'chat_id': c, 'message_id': q['message']['message_id'], 'text': txt, 'reply_markup': {'inline_keyboard': rows}})
            return
        if len(parts) == 2 and parts[0] == 'a':
            send_to_app(q['message']['chat']['id'], parts[1])
            return
        if len(parts) == 3 and parts[0] == 'f':
            m = q['message']
            safe_submit(run_job, m['chat']['id'], m['message_id'], parts[1], parts[2], True)
            return
        if len(parts) == 3 and parts[0] == 'd':
            m = q['message']
            safe_submit(run_job, m['chat']['id'], m['message_id'], parts[1], parts[2])
        return
    m = u.get('message') or {}
    if not isinstance(m, dict):
        return
    chat = (m.get('chat') or {}).get('id')
    if not isinstance(chat, int):
        return
    raw = m.get('text')
    if raw is not None and (not isinstance(raw, str) or len(raw) > 4096):
        return
    text = re.sub(r'^(/\w+)@\w+', r'\1', raw or '')
    if not chat:
        return
    group = (m.get('chat') or {}).get('type') in ('group', 'supergroup', 'channel')
    now = time.time()
    rq = [t for t in (RATE.get(chat) or []) if now - t < 60]
    rq.append(now)
    RATE[chat] = rq
    if len(rq) > 20 and not is_owner(chat):
        if len(rq) == 21:
            send(chat, 'هدّي شوية يا صاحبي 🙏 ابعت طلباتك واحدة ورا التانية.')
        return
    if not is_owner(chat) and st(chat).get('ban'):
        send(chat, 'تم إيقاف استخدامك للبوت. لو فيه لبس كلّم المطوّر: /dev')
        return
    if not group and ((m.get('from') or {}).get('username') or '').lower() == 'gx_o5':
        log('ownercand', (m.get('from') or {}).get('id'))
    if not group and vid_is_owner_doc(m):
        safe_submit(vid_publish_msg, chat, m)
        return
    if media_of(m)[0] and not group:
        safe_submit(handle_media, chat, m)
        return
    if text.startswith('/music'):
        send(chat, MUSIC_INTRO)
        return
    if text.startswith('/start') and not group and len(text.split()) > 1 and re.fullmatch(r'j_[0-9a-f]{10}', text.split()[1]):
        try:
            wu = sb('tnzl_web_take', p_bot=SB_BOT, p_code=text.split()[1][2:])
        except RuntimeError:
            send(chat, 'مقدرتش أوصل للخدمة دلوقتي، جرّب من الموقع تاني بعد شوية.')
            return
        log('web', 'take', 'ok' if wu else 'expired')
        if not wu:
            send(chat, 'الرابط ده انتهت صلاحيته أو اتستخدم. ارجع للموقع والصق الرابط تاني.')
            return
        send(chat, 'وصلني الرابط من الموقع 🌐')
        safe_submit(handle_link, chat, wu)
        return
    if text.startswith('/start') or text.startswith('/help'):
        u = None if group else get_user(chat)
        if text.startswith('/help'):
            send(chat, HELP_TXT, {'inline_keyboard': [
                [{'text': '⚙️ إعداداتي', 'callback_data': 'g|help'}, {'text': '📜 تنزيلاتي', 'callback_data': 'g|hist'}],
                [{'text': '📊 إحصائياتي', 'callback_data': 'g|stats'}, {'text': '📥 حمّل التطبيق', 'callback_data': 'g|app'}],
                [{'text': '👤 المصري Goo', 'callback_data': 'g|dev'}, {'text': '🧩 GOO Hub', 'url': LINKS['hub']}]]})
        elif group:
            send(chat, 'صلِّ على النبي 💚\n\n' + START_TXT, APP_KB)
        elif u and u.get('name'):
            send(chat, f'أهلًا بيك يا {u["name"]} 💚\n\n' + START_TXT, APP_KB)
        elif u is None:
            PENDING.add(chat)
            send(chat, 'صلِّ على النبي يا صاحبي 💚\nأهلًا بيك في تنزيل بوت 👋\n\nاسمك إيه؟ اكتبه وأنا هناديك بيه كل مرة.',
                 {'inline_keyboard': [[{'text': 'تخطّي', 'callback_data': 'n|skip'}]]})
        else:
            send(chat, 'صلِّ على النبي يا صاحبي 💚\n\n' + START_TXT, APP_KB)
        return
    if text.startswith('/name') and not group:
        nm = text.split(None, 1)[1].strip()[:30] if len(text.split(None, 1)) > 1 else ''
        if not nm or URL_RE.search(nm):
            send(chat, 'اكتب كده: /name اسمك')
            return
        PENDING.discard(chat)
        send(chat, f'تشرّفنا يا {nm} 💚' if set_user(chat, nm) else 'مقدرتش أحفظ الاسم دلوقتي، جرّب بعد شوية.')
        return
    if text.startswith('/links'):
        send(chat, LINKS_TXT, LINKS_KB)
        return
    if text.startswith('/dev'):
        send(chat, DEV_TXT, DEV_KB)
        return
    if text.startswith('/app'):
        safe_submit(send_app, chat)
        return
    if text.startswith('/history'):
        txt, kb = hist_page(chat, 0)
        send(chat, txt, kb)
        return
    if text.startswith('/status'):
        up = int(time.time() - START)
        try:
            v = subprocess.run(['yt-dlp', '--version'], capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception:
            v = '؟'
        try:
            fv = (subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, timeout=20).stdout or '').splitlines()[0][:28]
        except Exception:
            fv = 'غير متاح'
        q = sum(int(x or 0) for x in QUEUED.values())
        send(chat, 'البوت شغال ✅\n'
                   f'⏱ منذ آخر إعادة تشغيل: {up // 3600} ساعة و{up % 3600 // 60} دقيقة\n'
                   f'🧩 نسخة المحرك: {v}\n🎛 أدوات المعالجة: {fv}\n'
                   f'🔧 شغال دلوقتي: {len(BUSY)} من {MAX_GLOBAL} · في الطابور: {q}\n'
                   f'⚡ ملفات في الكاش بتاعتك: {len(st(chat).get("fc") or {})}\n'
                   f'👥 مستخدمون: {len(gstats().get("users") or [])}\n'
                   'ملحوظة: السيرفر المجاني بيعمل إعادة تشغيل أحيانًا، لو ماردش ابعت الرابط تاني بعد دقيقة.')
        return
    if text.startswith('/stats'):
        stx = STATS.get(str(chat)) or {'ok': 0, 'fail': 0}
        send(chat, f'إحصائياتك في البوت:\nنجح: {stx["ok"]}\nفشل: {stx["fail"]}\nآخر تنزيلات: /history')
        return
    if text.startswith('/link') and group:
        send(chat, 'الربط بالتطبيق بيتم في المحادثة الخاصة مع البوت بس.')
        return
    if text.startswith('/link'):
        arg = text.split(None, 1)[1].strip() if len(text.split(None, 1)) > 1 else ''
        if not re.fullmatch(r'[A-Za-z0-9]{8}', arg):
            send(chat, 'افتح التطبيق: الإعدادات ثم ربط البوت، وهيظهرلك كود من 8 حروف. ابعتلي: /link الكود')
            return
        try:
            ok = sb('tnzl_link', p_bot=SB_BOT, p_code=arg.upper(), p_chat=chat)
        except RuntimeError as e:
            send(chat, 'حاولت كتير، استنى شوية وجرّب تاني.' if str(e) == 'rate' else 'مقدرتش أوصل للخدمة دلوقتي، جرّب بعد شوية.')
            return
        send(chat, 'تم الربط ✅ دلوقتي أي رابط تبعتهولي هتلاقي تحته زرار \"أرسل للتطبيق\". الكود اتلغى ومش هيشتغل تاني.' if ok else 'الكود غلط أو انتهت صلاحيته (10 دقايق) أو اتستخدم قبل كده. اطلب كود جديد من التطبيق.')
        return
    if text.startswith('/unlink'):
        try:
            n = sb('tnzl_unlink_bot', p_bot=SB_BOT, p_chat=chat)
            send(chat, 'تم فك الربط وحذف أي روابط معلّقة.' if n else 'مفيش ربط حالي.')
        except RuntimeError:
            send(chat, 'مقدرتش أوصل للخدمة دلوقتي، جرّب بعد شوية.')
        return
    if text.startswith('/settings'):
        txt, kb = settings_view(chat)
        send(chat, txt, kb)
        return
    if text.startswith('/saved'):
        txt, kb = saved_view(chat)
        send(chat, txt, kb)
        return
    if text.startswith('/save') or text.startswith('/folder'):
        h = HIST.get(str(chat)) or []
        if not h:
            send(chat, tr(chat, 'لسه ما نزّلتش حاجة تحفظها.', 'Nothing downloaded yet to save.'))
            return
        arg = text.split(None, 1)[1].strip()[:20] if len(text.split(None, 1)) > 1 else ''
        folder = arg or plat((HIST.get(str(chat)) or [{}])[-1].get('u') or '')
        sv = saved_of(chat)
        last = h[-1]
        ex = next((x for x in sv if x.get('u') == last['u']), None)
        if ex:
            ex['g'] = folder
            save_state()
            send(chat, tr(chat, f'اتحفظ في مجلد 📁 {folder} ⭐️ /saved تشوفهم', f'Saved in folder 📁 {folder} ⭐️ see /saved'))
        else:
            sv.append({'t': last['t'][:60], 'u': last['u'], 'g': folder})
            del sv[:-60]
            save_state()
            send(chat, tr(chat, f'تم الحفظ في مجلد 📁 {folder} ⭐️ /saved تشوفهم', f'Saved in folder 📁 {folder} ⭐️ see /saved'))
        return
    if text.startswith('/find'):
        q = text.split(None, 1)[1].strip() if len(text.split(None, 1)) > 1 else ''
        if not q:
            send(chat, tr(chat, 'اكتب: /find كلمة', 'Usage: /find word'))
            return
        res = find_all(chat, q)
        if not res:
            send(chat, tr(chat, f'مفيش نتائج لـ «{q}» في تنزيلاتك ومحفوظاتك.', f'No results for «{q}» in your downloads or bookmarks.'))
            return
        send(chat, tr(chat, f'🔍 نتائج «{q}» ({len(res)}):', f'🔍 Results for «{q}» ({len(res)}):'),
             {'inline_keyboard': [[{'text': f'🔁 {x["t"][:32]}', 'callback_data': 'r|' + ref(x['u'])}] for x in res]})
        return
    if text.startswith('/export'):
        send(chat, tr(chat, 'بجهّز ملف بياناتك ...', 'Preparing your data file ...'))
        safe_submit(export_send, chat)
        return
    if text.startswith('/queue'):
        send(chat, qinfo_text(chat))
        return
    if text.startswith('/activity'):
        mine = [a for a in ACTIVITY if a[1] == str(chat)][-10:]
        if not mine:
            send(chat, tr(chat, 'مفيش نشاط متسجل في التشغيل الحالي.', 'No activity recorded in this run.'))
            return
        lines = [tr(chat, '🧾 آخر نشاطك:', '🧾 Your recent activity:')]
        for ts, ch, ok, dm in mine:
            lines.append(f'{time.strftime("%H:%M", time.localtime(ts))} ' + ('✅' if ok else '⚠️') + f' {dm}')
        send(chat, '\n'.join(lines))
        return
    if text.startswith('/report'):
        msg = text.split(None, 1)[1].strip()[:500] if len(text.split(None, 1)) > 1 else ''
        if not msg:
            send(chat, tr(chat, 'اكتب: /report المشكلة اللي قابلتك', 'Usage: /report what went wrong'))
            return
        if OWNER_ID:
            try:
                send(OWNER_ID, f'📨 رسالة من المستخدم {chat}' + (f' ({uname(chat)})' if uname(chat) else '') + f':\n{msg}')
            except Exception:
                pass
        send(chat, tr(chat, 'وصلت للمطوّر ✅ هنشوفها في أقرب وقت.', 'Sent to the developer ✅'))
        return
    if text.startswith('/again'):
        h = HIST.get(str(chat)) or []
        if not h:
            send(chat, tr(chat, 'لسه ما نزّلتش حاجة أعيدها.', 'Nothing downloaded yet to repeat.'))
            return
        send(chat, tr(chat, f'بجيب آخر حاجة تاني: {h[-1]["t"][:40]}', f'Fetching your last one again: {h[-1]["t"][:40]}'))
        safe_submit(quick_job, chat, h[-1]['u'], 'auto')
        return
    if text.startswith('/pin') or text.startswith('/unpin'):
        sv = saved_of(chat)
        if not sv:
            send(chat, tr(chat, 'مفيش محفوظات تثبتها. احفظ الأول بـ /save', 'No bookmarks to pin. Save one with /save first.'))
            return
        on = text.startswith('/pin')
        sv[-1]['p'] = on
        save_state()
        send(chat, tr(chat, ('📌 اتثبت في أول المحفوظات ✅' if on else 'اتشال التثبيت ✅'),
                      ('📌 Pinned to the top of your bookmarks ✅' if on else 'Unpinned ✅')))
        return
    if text.startswith('/clear'):
        HIST[str(chat)] = []
        save_state()
        send(chat, tr(chat, 'تم مسح سجل التنزيلات. المحفوظات زي ما هي ⭐️', 'Download history cleared. Bookmarks are untouched ⭐️'))
        return
    if text.startswith('/batch'):
        rest = text.split(None, 1)[1] if len(text.split(None, 1)) > 1 else ''
        us = list(dict.fromkeys(URL_RE.findall(rest)))[:5]
        if not us:
            send(chat, tr(chat, 'اكتب: /batch رابط رابط رابط (حتى 5)', 'Usage: /batch link link link (up to 5)'))
            return
        send(chat, tr(chat, f'هبدأ أنزّل {len(us)} روابط بالترتيب، وهبعتلك كل واحد أول ما يخلص.',
                      f'Downloading {len(us)} links in order, each one lands here as it finishes.'))
        for x in us:
            safe_submit(quick_job, chat, x, 'auto')
        return
    if text.startswith('/last'):
        h = HIST.get(str(chat)) or []
        if not h:
            send(chat, tr(chat, 'لسه ما نزّلتش حاجة.', 'Nothing downloaded yet.'))
            return
        x = h[-1]
        sz = f'{int(x.get("s") or 0) / (1024 * 1024):.1f} ميجا' if x.get('s') else 'غير معروف'
        send(chat, tr(chat, f'🕘 آخر تنزيل\n\n📌 {x["t"]}\n🎚 الجودة: {x.get("q") or "غير محددة"}\n📦 الحجم: {sz}\n🌐 {dom_of(x["u"])}\n🔗 {x["u"]}',
                      f'🕘 Last download\n\n📌 {x["t"]}\n🎚 Quality: {x.get("q") or "n/a"}\n📦 Size: {sz}\n🌐 {dom_of(x["u"])}\n🔗 {x["u"]}'))
        return
    if text.startswith('/rename'):
        nm = text.split(None, 1)[1].strip()[:40] if len(text.split(None, 1)) > 1 else ''
        if not nm:
            send(chat, tr(chat, 'اكتب: /rename الاسم الجديد', 'Usage: /rename new name'))
            return
        h = HIST.get(str(chat)) or []
        sv = saved_of(chat)
        target = None
        for x in list(reversed(sv)) + list(reversed(h)):
            if x.get('u'):
                target = x
                break
        if not target:
            send(chat, tr(chat, 'مفيش حاجة أعيد تسميتها لسه.', 'Nothing to rename yet.'))
            return
        old_u = target['u']
        for x in sv + h:
            if x.get('u') == old_u:
                x['t'] = nm
        save_state()
        send(chat, tr(chat, f'تم تغيير الاسم لـ «{nm}» ✅', f'Renamed to «{nm}» ✅'))
        return
    if re.match(r'^/(mp3|gif|trim|compress|sub)(@|\s|$)', text):
        cmd = re.match(r'^/(\w+)', text).group(1)
        rest = text.split(None, 1)[1].strip() if len(text.split(None, 1)) > 1 else ''
        us = URL_RE.findall(rest)
        if not us:
            hint = {'mp3': '/mp3 الرابط', 'gif': '/gif الرابط [من ثانية] [مدة]', 'trim': '/trim الرابط من إلى (ثواني أو د:ث)',
                    'compress': '/compress الرابط', 'sub': '/sub الرابط'}[cmd]
            send(chat, tr(chat, 'اكتب كده: ' + hint, 'Usage: ' + hint))
            return
        url = us[0]
        if cmd == 'sub':
            safe_submit(sub_job, chat, url)
            return
        nums = [parse_t(x) for x in re.findall(r'\b(\d{1,2}:\d{2}|\d{1,4})\b', rest.replace(url, ' ', 1))][:2]
        if cmd == 'gif':
            safe_submit(quick_job, chat, url, 'gif', nums[0] if nums else 0, nums[1] if len(nums) > 1 else 6)
        elif cmd == 'trim':
            if len(nums) < 2:
                send(chat, tr(chat, 'اكتب: /trim الرابط من إلى — مثال: /trim ' + url + ' 10 25',
                              'Usage: /trim link from to — e.g. /trim ' + url + ' 10 25'))
                return
            safe_submit(quick_job, chat, url, 'trim', nums[0], nums[1])
        elif cmd == 'compress':
            safe_submit(quick_job, chat, url, 'compress')
        else:
            safe_submit(quick_job, chat, url, 'mp3')
        return
    if text.startswith('/mystats'):
        send(chat, mystats_text(chat))
        return
    if text.startswith('/cancel'):
        arg = text.split(None, 1)[1].strip().lower() if len(text.split(None, 1)) > 1 else ''
        CANCEL[chat] = time.time()
        if arg in ('all', 'كل', 'الكل'):
            CANCEL_ALL[chat] = time.time()
            send(chat, tr(chat, 'تمام، هوقف التنزيل الحالي وهلغي كل اللي في الطابور ✅', 'Okay, stopping the current one and cancelling everything queued ✅'))
        else:
            send(chat, tr(chat, 'تمام، هوقف التنزيل الحالي في أول فرصة ✅ (لو عايز تلغي الطابور كله: /cancel all)',
                          'Okay, stopping the current download ✅ (to clear the queue too: /cancel all)'))
        return
    if text.startswith('/admin'):
        if not is_owner(chat):
            send(chat, 'الأمر ده للمالك بس.')
            return
        rest = text.split(None, 1)[1].strip() if len(text.split(None, 1)) > 1 else ''
        if rest.startswith('broadcast'):
            msg = rest[len('broadcast'):].strip()
            if not msg:
                send(chat, 'اكتب: /admin broadcast النص')
                return
            BROADCAST[chat] = msg[:1500]
            users = len(gstats().get('users') or [])
            send(chat, f'هتبعت الرسالة دي لـ {users} مستخدم:\n\n{msg[:800]}',
                 {'inline_keyboard': [[{'text': '✅ ابعتها', 'callback_data': 'x|bcast|yes'}, {'text': '❌ إلغاء', 'callback_data': 'x|bcast|no'}]]})
            return
        if rest.startswith('users'):
            send(chat, users_list_text())
            return
        if rest.startswith('errors'):
            send(chat, admin_errors_text())
            return
        if rest.startswith('top'):
            send(chat, admin_top_text())
            return
        if rest.startswith('find '):
            tid = rest.split(None, 1)[1].strip()
            if not re.fullmatch(r'-?\d{1,20}', tid):
                send(chat, 'اكتب: /admin find ID')
                return
            d = STATS.get(tid) or {}
            if not d:
                send(chat, f'مفيش بيانات للمستخدم {tid}.')
                return
            nm = ''
            try:
                nm = uname(int(tid)) or ''
            except Exception:
                nm = ''
            send(chat, f'🔎 المستخدم {tid} {nm}\n'
                       f'✅ {int(d.get("ok") or 0)} · ⚠️ {int(d.get("fail") or 0)}\n'
                       f'📦 النهاردة: {int(d.get("mb") or 0) // (1024 * 1024)} ميجا · نزل {int(d.get("n") or 0)} مرة\n'
                       f'⭐️ محفوظات: {len(d.get("saved") or [])} · ⚡ كاش: {len(d.get("fc") or {})}\n'
                       f'🚫 محظور: {"نعم" if d.get("ban") else "لا"} · 🎯 حد مخصص: {d.get("lim") or "الافتراضي"}')
            return
        if rest.startswith('week'):
            send(chat, admin_week_text())
            return
        if rest.startswith('log'):
            send(chat, admin_log_text())
            return
        if rest.startswith('ban ') or rest.startswith('unban '):
            on = rest.startswith('ban ')
            tid = rest.split(None, 1)[1].strip().split()[0] if len(rest.split(None, 1)) > 1 else ''
            if not re.fullmatch(r'-?\d{1,20}', tid):
                send(chat, 'اكتب: /admin ban ID أو /admin unban ID')
                return
            d = st(int(tid))
            d['ban'] = on
            save_state()
            send(chat, f'تم {"حظر" if on else "فك حظر"} المستخدم {tid} ✅')
            return
        if rest.startswith('limit '):
            parts = rest.split()
            if len(parts) < 3 or not re.fullmatch(r'-?\d{1,20}', parts[1]) or not parts[2].isdigit():
                send(chat, 'اكتب: /admin limit ID رقم')
                return
            d = st(int(parts[1]))
            d['lim'] = int(parts[2])
            save_state()
            send(chat, f'تم تحديد حد يومي {parts[2]} للمستخدم {parts[1]} ✅')
            return
        send(chat, admin_text())
        return
    if text.startswith('/') and not URL_RE.search(text):
        guess = near_command(text)
        if guess:
            send(chat, f'قصدك {guess}؟ ابعت {guess} وهتلاقي اللي محتاجه.')
        elif not group:
            send(chat, 'الأمر ده مش معروف. /help فيه كل الأوامر مرتّبة.')
        return
    if chat in PENDING and not group and text and not text.startswith('/') and not URL_RE.search(text):
        nm = ' '.join(text.split())[:30]
        if len(nm) >= 1:
            PENDING.discard(chat)
            send(chat, f'تشرّفنا يا {nm} 💚\n\n' + START_TXT if set_user(chat, nm) else 'مقدرتش أحفظ الاسم دلوقتي، ابعتلي رابط عادي وهنكمّل.')
            return
    urls = list(dict.fromkeys(URL_RE.findall(text)))[:3]
    if urls:
        if len(URL_RE.findall(text)) > 3:
            send(chat, 'هاخد أول 3 روابط بس في المرة الواحدة.')
        for x in urls:
            safe_submit(handle_link, chat, x)
    elif not group and not text.startswith('/'):
        send(chat, 'ابعتلي رابط فيديو (تيك توك أو إنستجرام أو إكس أو فيسبوك).')


# ---------- website direct-download relay (small files via Supabase Storage, auto-deleted) ----------
SB_HOST = 'https://dinlporwlqeoyvllhapo.supabase.co'
try:
    SB_SVC = open('/home/sandbox/tnzl-bot/.sb_service').read().strip()
except Exception:
    SB_SVC = ''
WEB_MAX = 44 * 1024 * 1024
# Only these platforms may be fetched for the public web relay. Anything else (internal hosts,
# IP literals, cloud metadata, file://, redirects out of the list) is refused.
WEB_ALLOW = ('tiktok.com', 'instagram.com', 'facebook.com', 'fb.watch', 'x.com', 'twitter.com',
             'youtu.be', 'youtube.com', 'reddit.com')
WEB_RATE = {'n': 0, 't': 0.0}
WEB_RATE_MAX = 30          # web jobs served per minute, across everyone


def safe_host(u):
    """SSRF guard: http(s), no credentials, no IP literals, resolves to public addresses only."""
    if not isinstance(u, str) or len(u) > 2048:
        return False
    try:
        p = urllib.parse.urlparse(u)
    except Exception:
        return False
    if p.scheme not in ('http', 'https') or not p.hostname:
        return False
    if p.username or p.password:
        return False
    h = p.hostname.lower().rstrip('.')
    if h.replace('.', '').isdigit() or ':' in h:
        return False                      # bare IP or IPv6 literal
    try:
        infos = socket.getaddrinfo(h, None)
    except Exception:
        return False
    if not infos:
        return False
    for fam, _, _, _, sa in infos:
        try:
            ip = ipaddress.ip_address(sa[0])
        except Exception:
            return False
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified):
            return False
    return True


def safe_url(u):
    """Public web relay: safe_host plus the platform allowlist."""
    if not safe_host(u):
        return False
    h = urllib.parse.urlparse(u).hostname.lower().rstrip('.')
    return any(h == d or h.endswith('.' + d) for d in WEB_ALLOW)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_SAFE_OPENER = urllib.request.build_opener(_NoRedirect)


def storage(method, path, data=None, ctype=None):
    h = {'apikey': SB_SVC, 'Authorization': 'Bearer ' + SB_SVC}
    if ctype:
        h['Content-Type'] = ctype
    r = urllib.request.Request(SB_HOST + '/storage/v1/object/' + path, data, h, method=method)
    with urllib.request.urlopen(r, timeout=180) as f:
        return f.read()


def web_job(j):
    code, url = j['code'], j['url']
    if not safe_url(url):
        log('web', 'blocked url')
        try:
            sb('tnzl_web_fail', p_bot=SB_BOT, p_code=code, p_err='unsupported')
        except Exception:
            pass
        return
    now = time.time()
    if now - WEB_RATE['t'] > 60:
        WEB_RATE['t'], WEB_RATE['n'] = now, 0
    WEB_RATE['n'] += 1
    if WEB_RATE['n'] > WEB_RATE_MAX:
        log('web', 'rate limited')
        try:
            sb('tnzl_web_fail', p_bot=SB_BOT, p_code=code, p_err='busy')
        except Exception:
            pass
        return
    if YT_RE.match(url):
        sb('tnzl_web_fail', p_bot=SB_BOT, p_code=code, p_err='yt')
        return
    try:
        title, opts = probe(url)
        vids = [o for o in opts if o['kind'] == 'video']
        fit = [o for o in vids if o['size'] and o['size'] <= WEB_MAX]
        pick = fit[-1] if fit else next((o for o in vids if not o['size']), None)
        if not pick:
            sb('tnzl_web_fail', p_bot=SB_BOT, p_code=code, p_err='toobig')
            return
        d = tempfile.mkdtemp(prefix='web_')
        try:
            path = do_download(url, pick, d, None, '44M')
            size = os.path.getsize(path)
            if size > WEB_MAX:
                sb('tnzl_web_fail', p_bot=SB_BOT, p_code=code, p_err='toobig')
                return
            ext = os.path.splitext(path)[1] or '.mp4'
            name = code + ext
            storage('POST', 'tnzl-tmp/' + name, open(path, 'rb').read(), mimetypes.guess_type(path)[0] or 'video/mp4')
            sb('tnzl_web_done', p_bot=SB_BOT, p_code=code, p_file=f'{SB_HOST}/storage/v1/object/public/tnzl-tmp/{name}', p_title=title or 'video', p_size=size)
            log('web', 'job ok', mb(size))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    except RuntimeError as e:
        sb('tnzl_web_fail', p_bot=SB_BOT, p_code=code, p_err='toobig' if str(e) == 'toobig' else 'fail')
        log('web', 'job fail', str(e)[:20])
    except Exception as e:
        log('web', 'job fail', type(e).__name__)
        try:
            sb('tnzl_web_fail', p_bot=SB_BOT, p_code=code, p_err='fail')
        except Exception:
            pass


def web_sweep():
    for x in sb('tnzl_web_expired', p_bot=SB_BOT) or []:
        try:
            storage('DELETE', 'tnzl-tmp/' + x['file'].rsplit('/', 1)[-1])
        except urllib.error.HTTPError as e:
            if e.code not in (400, 404):
                continue
        except Exception:
            continue
        sb('tnzl_web_clear', p_bot=SB_BOT, p_code=x['code'])


def standby_web():
    while True:
        time.sleep(10)
        if WEB_ACTIVE():
            break
    web_worker()


def WEB_ACTIVE():
    return not primary_alive()[0]


def web_worker():
    if not SB_SVC:
        return
    last = 0
    while True:
        try:
            j = sb('tnzl_web_next', p_bot=SB_BOT)
            if j:
                web_job(j)
                continue
            if time.time() - last > 300:
                last = time.time()
                web_sweep()
        except Exception as e:
            log('web', 'worker', type(e).__name__)
            time.sleep(15)
        time.sleep(6)


STANDBY = os.environ.get('STANDBY') == '1'   # backup instance (GitHub Actions): polls only while the primary heartbeat is stale


def janitor():
    while True:
        time.sleep(600)
        try:
            now = time.time()
            for jid in [k for k, v in JOBS.items() if now - float((v or {}).get('t') or 0) > 3600]:
                JOBS.pop(jid, None)
            for u in [k for k, v in PCACHE.items() if now - (v or (0,))[0] > 1800]:
                PCACHE.pop(u, None)
            for c in [k for k, v in RATE.items() if not v or now - v[-1] > 300]:
                RATE.pop(c, None)
            for c in [k for k, v in CANCEL.items() if now - float(v or 0) > 3600]:
                CANCEL.pop(c, None)
            for c in [k for k, v in CANCEL_ALL.items() if now - float(v or 0) > 3600]:
                CANCEL_ALL.pop(c, None)
            if len(REQ) > 600:
                for k in list(REQ)[:300]:
                    REQ.pop(k, None)
            log('janitor', len(JOBS), len(PCACHE))
        except Exception:
            pass


def heartbeat():
    while True:
        try:
            sb('tnzl_hb_set', p_bot=SB_BOT)
        except Exception:
            pass
        time.sleep(20)


def primary_alive():
    try:
        r = sb('tnzl_hb_get')
        return float(r['age']) < 75, float(r['ts'])
    except Exception:
        return True, 0.0      # cannot tell: stay quiet rather than answer twice


def main():
    load_state()
    pull_state()
    if STANDBY:
        threading.Thread(target=standby_web, daemon=True).start()
    else:
        threading.Thread(target=heartbeat, daemon=True).start()
        threading.Thread(target=janitor, daemon=True).start()
        threading.Thread(target=web_worker, daemon=True).start()
    api('setMyCommands', {'commands': [
        {'command': 'start', 'description': 'القائمة الرئيسية'},
        {'command': 'app', 'description': 'حمّل تطبيق تنزيل'},
        {'command': 'settings', 'description': 'الإعدادات والجودة واللغة'},
        {'command': 'saved', 'description': 'المحفوظات والمجلدات'},
        {'command': 'history', 'description': 'آخر تنزيلاتي'},
        {'command': 'mystats', 'description': 'إحصائياتي وشاراتي'},
        {'command': 'mp3', 'description': 'صوت MP3 من رابط'},
        {'command': 'gif', 'description': 'تحويل مقطع إلى GIF'},
        {'command': 'trim', 'description': 'قص مقطع من فيديو'},
        {'command': 'compress', 'description': 'ضغط فيديو لحد تليجرام'},
        {'command': 'sub', 'description': 'تنزيل الترجمة'},
        {'command': 'batch', 'description': 'عدة روابط مرة واحدة'},
        {'command': 'find', 'description': 'بحث في تنزيلاتي'},
        {'command': 'queue', 'description': 'حالة الطابور'},
        {'command': 'cancel', 'description': 'إلغاء التنزيل'},
        {'command': 'links', 'description': 'روابطي الرسمية'},
        {'command': 'report', 'description': 'بلّغ المطوّر'},
        {'command': 'status', 'description': 'حالة البوت'},
        {'command': 'dev', 'description': 'المطوّر'},
        {'command': 'help', 'description': 'كل الأوامر'}]})
    me = api('getMe')
    log('bot', (me.get('result') or {}).get('username'))
    try:
        fv = (subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, timeout=20).stdout or '').splitlines()[0][:60]
        log('ffmpeg', fv or 'unknown')
    except Exception:
        log('ffmpeg', 'missing')
    off = 0
    active, since, chk = not STANDBY, 0.0, 0.0
    while True:
        if STANDBY and time.time() - chk > 15:
            chk = time.time()
            alive, ts = primary_alive()
            if alive and active:
                active = False
                log('standby', 'primary back, idle')
            elif not alive and not active:
                active, since, off = True, ts, 0
                log('standby', 'primary down, taking over')
        if not active:
            time.sleep(5)
            continue
        r = api('getUpdates', {'offset': off, 'timeout': 30, 'allowed_updates': ['message', 'callback_query']}, 45)
        if not r.get('ok'):
            fails = globals().get('_fails', 0) + 1
            globals()['_fails'] = fails
            if fails in (5, 20, 60):
                log('poll fail', fails, (r.get('description') or '')[:60])
            time.sleep(min(30, 3 * min(fails, 10)))
            continue
        globals()['_fails'] = 0
        for u in r['result']:
            off = u['update_id'] + 1
            if STANDBY and (u.get('message') or {}).get('date', 1e12) < since:
                continue      # already answered by the primary before it went down
            submit_update(u)


if __name__ == '__main__':
    main()
