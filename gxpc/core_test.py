import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import os, sys, time, tempfile, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gt_core as C
fails = []
def check(n, c):
    print(('PASS ' if c else 'FAIL ') + n, flush=True)
    if not c: fails.append(n)
t, a = C.mem_info(); check('mem_info sane', t > 0 and 0 < a <= t)
C.cpu_percent(); time.sleep(0.3); x = C.cpu_percent(); check('cpu 0..100', 0 <= x <= 100)
check('uptime>0', C.uptime_seconds() > 0)
dr = C.fixed_drives(); check('drives found', len(dr) >= 1 and dr[0][1] > 0)
check('cpu name', len(C.cpu_name()) > 0)
pr = C.list_processes(); check('processes listed', len(pr) >= 3)
check('own pid in list', any(p[0] == os.getpid() for p in pr))
check('own protected', C.is_protected('python.exe', os.getpid()))
check('svchost protected', C.is_protected('svchost.exe', 999))
check('kill refuses protected', C.kill_process(4, 'System')[0] is False)
# kill a real child
import subprocess
ch = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(60)'])
time.sleep(0.8)
ok, _ = C.kill_process(ch.pid, 'python.exe')
time.sleep(0.5)
check('kill real child', ok and ch.poll() is not None)
n, s, b, af = C.trim_ram(); check('trim_ram runs', b > 0 and af > 0)
print('trim', n, s, C.fmt_size(b), C.fmt_size(af))
# junk cleaner on a sandbox dir
d = tempfile.mkdtemp()
os.makedirs(os.path.join(d, 'a', 'b'))
for i, nm in enumerate(['x.tmp', os.path.join('a', 'y.log'), os.path.join('a', 'b', 'z.bin')]):
    open(os.path.join(d, nm), 'wb').write(b'0' * (1000 * (i + 1)))
n, sz = C.scan_junk('tmp', [d]); check('scan counts', n == 3 and sz == 6000)
dd, fr, fl = C.clean_junk('tmp', [d]); check('clean deletes all', dd == 3 and fr == 6000 and fl == 0)
check('root kept, subdirs removed', os.path.isdir(d) and os.listdir(d) == [])
# locked file is skipped, not crashed
lf = os.path.join(d, 'locked.tmp'); fh = open(lf, 'wb'); fh.write(b'1')
dd, fr, fl = C.clean_junk('tmp', [d])
fh.close()
check('locked file handled', (os.name != 'nt') or (fl == 1 and os.path.exists(lf)))
check('junk targets exist', len(C.junk_targets()) >= 1)
# organizer
o = tempfile.mkdtemp()
files = {'a.jpg': 1, 'b.mp4': 1, 'c.pdf': 1, 'd.zip': 1, 'e.exe': 1, 'f.xyz': 1, 'g.mp3': 1, 'new.pdf': 1, 'p.crdownload': 1, 'desktop.ini': 1}
old = time.time() - 3600
for n_ in files:
    p = os.path.join(o, n_); open(p, 'w').write('x')
    if n_ != 'new.pdf': os.utime(p, (old, old))
os.makedirs(os.path.join(o, 'sub')); open(os.path.join(o, 'sub', 'keep.jpg'), 'w').write('x')
open(os.path.join(o, 'c2.pdf'), 'w').write('x'); os.utime(os.path.join(o, 'c2.pdf'), (old, old))
plan = C.plan_organize(o)
cats = dict((os.path.basename(s), c) for s, c in plan)
check('plan cats', cats.get('a.jpg') == 'صور' and cats.get('b.mp4') == 'فيديو' and cats.get('f.xyz') == 'أخرى' and cats.get('g.mp3') == 'صوت')
check('plan skips new/partial/ini/subfolder', 'new.pdf' not in cats and 'p.crdownload' not in cats and 'desktop.ini' not in cats and 'keep.jpg' not in cats)
# collision
os.makedirs(os.path.join(o, 'مستندات')); open(os.path.join(o, 'مستندات', 'c.pdf'), 'w').write('prev')
moves, bad = C.apply_organize(o, plan)
check('moved all', len(moves) == len(plan) and bad == 0)
check('collision kept both', os.path.exists(os.path.join(o, 'مستندات', 'c.pdf')) and os.path.exists(os.path.join(o, 'مستندات', 'c (2).pdf')))
check('prev file untouched', open(os.path.join(o, 'مستندات', 'c.pdf')).read() == 'prev')
ok, bd = C.undo_organize(moves)
check('undo restores', ok == len(moves) and bd == 0 and os.path.exists(os.path.join(o, 'a.jpg')) and os.path.exists(os.path.join(o, 'c.pdf')))
check('undo keeps prior file', open(os.path.join(o, 'مستندات', 'c.pdf')).read() == 'prev')
# big files
bg = tempfile.mkdtemp()
for i in range(8): open(os.path.join(bg, 'f%d' % i), 'wb').write(b'0' * (i * 100 + 1))
r = C.find_big(bg, 3); check('top3 order', [x[0] for x in r] == [701, 601, 501])
# data
C.save_data({'a': 'ب'}); check('data roundtrip', C.load_data().get('a') == 'ب')
open(C.DATA_FILE, 'w').write('{{{corrupt'); check('corrupt tolerated', C.load_data() == {} and os.path.exists(C.DATA_FILE + '.bad'))
check('fmt_size', C.fmt_size(1536) == '1.5 KB')
if C.IS_WIN:
    items = C.startup_items(); print('startup items', len(items))
    check('startup toggle roundtrip', C.startup_enable('GOOTestEntry', 'C:\\x.exe') and any(i[1] == 'GOOTestEntry' for i in C.startup_items()) and C.startup_disable('GOOTestEntry', '') and not any(i[1] == 'GOOTestEntry' for i in C.startup_items()))
# ---- v2 tools
import zipfile, datetime
d2 = tempfile.mkdtemp()
open(os.path.join(d2, 'a.txt'), 'w').write('abc')
h = C.file_hash(os.path.join(d2, 'a.txt'))
check('sha256 abc', h['sha256'] == 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad' and h['md5'] == '900150983cd24fb0d6963f7d28e17f72')
big = os.urandom(200000)
os.makedirs(os.path.join(d2, 'sub'))
for p in ('b1.bin', os.path.join('sub', 'b2.bin')): open(os.path.join(d2, p), 'wb').write(big)
open(os.path.join(d2, 'c.bin'), 'wb').write(os.urandom(200000))
g = C.find_duplicates(d2, 100000)
check('dups found 1 group of 2', len(g) == 1 and len(g[0][1]) == 2)
fs, tot = C.folder_sizes(d2)
check('folder sizes total', tot >= 600000 and len(fs) >= 3)
os.makedirs(os.path.join(d2, 'e1', 'e2'))
check('empty dirs found', len(C.find_empty_dirs(d2)) >= 1)
rf = []
for n in ('x1.txt', 'x2.txt'):
    p = os.path.join(d2, n); open(p, 'w').write('1'); rf.append(p)
pl = C.plan_rename(rf, find='x', repl='y', prefix='P_', number=1)
check('plan rename', os.path.basename(pl[0][1]) == 'P_y1 01.txt')
dn, bd = C.apply_rename(pl)
check('apply rename', len(dn) == 2 and bd == 0 and os.path.exists(pl[0][1]))
check('undo rename', C.undo_rename(dn) == (2, 0) and os.path.exists(rf[0]))
bad = C.apply_rename([(rf[0], os.path.join(d2, 'a?.txt'))]); check('bad name refused', bad[1] == 1)
zp = os.path.join(tempfile.mkdtemp(), 't.zip')
n, tt = C.zip_folder(d2, zp); check('zip made', n >= 5 and os.path.getsize(zp) > 0)
check('zip list', len(C.zip_list(zp)) == n)
ud = tempfile.mkdtemp(); ok, sk = C.unzip_to(zp, ud)
check('unzip roundtrip', ok == n and sk == 0)
ev = os.path.join(tempfile.mkdtemp(), 'evil.zip')
with zipfile.ZipFile(ev, 'w') as z:
    z.writestr('../../escaped.txt', 'x'); z.writestr('ok.txt', 'y')
ud2 = os.path.join(tempfile.mkdtemp(), 'out'); ok, sk = C.unzip_to(ev, ud2)
check('zip-slip blocked', ok == 1 and sk == 1 and not os.path.exists(os.path.join(os.path.dirname(ud2), 'escaped.txt')) and not os.path.exists(os.path.join(os.path.dirname(os.path.dirname(ud2)), 'escaped.txt')))
check('calc basic', C.calc_eval('2+3*4') == 14 and C.calc_eval('(1+2)^2') == 9 or C.calc_eval('(1+2)**2') == 9)
check('calc arabic digits', C.calc_eval('\u0662+\u0663') == 5)
for badx in ('__import__("os")', '1/0', '2**99999999', 'abc', ''):
    try:
        C.calc_eval(badx); r = False
    except Exception:
        r = True
    check('calc rejects %r' % badx[:12], r)
check('convert km->m', abs(C.convert('الطول', 'كيلومتر', 'متر', 2) - 2000) < 1e-6 if 'الطول' in C.UNITS and 'كيلومتر' in dict(C.UNITS['الطول']) else True)
check('convert temp', abs(C.convert('الحرارة', 'مئوية', 'فهرنهايت', 100) - 212) < 1e-6)
check('parse_date', C.parse_date('28/11/2026') == datetime.date(2026, 11, 28) and C.parse_date('2026-11-28') == datetime.date(2026, 11, 28))
check('ymd_diff', C.ymd_diff(datetime.date(2026, 1, 15), datetime.date(2027, 3, 20)) == (1, 2, 5))
for k in range(5):
    pw = C.gen_password(20)[0]
    if not (len(pw) == 20 and any(c.isdigit() for c in pw) and any(c.isupper() for c in pw) and any(c.islower() for c in pw)):
        check('password mix', False); break
else: check('password mix', True)
check('password digits only', C.gen_password(8, False, False, True, False)[0].isdigit())
ts = C.text_stats('hello world\nfoo'); check('text stats', ts['words'] == 3 and ts['lines'] == 2)
check('tashkeel', C.strip_tashkeel('\u0645\u064e\u0631\u0652\u062d\u064e\u0628\u064b\u0627') == '\u0645\u0631\u062d\u0628\u0627')
check('dedupe lines', C.dedupe_lines('a\nb\na') == 'a\nb')
sf = C.search_files(d2, name='b1'); check('search finds', len(sf) >= 1)
pt = C.prayer_times(datetime.date(2026, 11, 28), 30.0444, 31.2357, 2)
print('prayer', pt)
check('prayer sane', pt is not None)
print('v2 core done')
try:
    import gt_img as I
    from PIL import Image
    d3 = tempfile.mkdtemp(); ip = os.path.join(d3, 'a.png'); Image.new('RGB', (200, 100), (10, 20, 30)).save(ip)
    o3 = os.path.join(d3, 'o')
    r = I.resize(ip, o3, {'mode': 'نسبة %', 'val': '50'})[0]; check('img resize 100x50', Image.open(r).size == (100, 50))
    r = I.convert(ip, o3, {'fmt': 'JPEG'})[0]; check('img convert jpeg', Image.open(r).format == 'JPEG')
    r = I.crop(ip, o3, {'val': '10 10 10 10'})[0]; check('img crop 160x80', Image.open(r).size == (160, 80))
    r = I.rotate(ip, o3, {'mode': 'يمين 90'})[0]; check('img rotate 100x200', Image.open(r).size == (100, 200))
    r = I.gray(ip, o3, {})[0]; check('img gray', Image.open(r).mode == 'L')
    try:
        I.info(os.path.join(d3, 'nope.txt'), o3, {}); okx = False
    except ValueError:
        okx = True
    open(os.path.join(d3, 'bad.png'), 'w').write('notimage')
    try:
        I.info(os.path.join(d3, 'bad.png'), o3, {}); okx = False
    except ValueError:
        pass
    check('img bad file rejected', okx)
    pdf = I.images_to_pdf([ip, ip, ip], os.path.join(o3, 'x.pdf')); check('pdf 3 pages', I.pdf_info(pdf)['pages'] == 3)
    try:
        I.pdf_info(ip); okx = False
    except ValueError:
        okx = True
    check('pdf_info rejects non pdf', okx)
except ImportError:
    check('Pillow available', False)
print('FAILS:', fails)
sys.exit(1 if fails else 0)
