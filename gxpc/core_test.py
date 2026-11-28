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
print('FAILS:', fails)
sys.exit(1 if fails else 0)
