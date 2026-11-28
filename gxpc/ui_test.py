import os, sys, time, tempfile, tkinter as tk
os.environ['APPDATA'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gt_core as C
import goo_tools as G
fails = []
def check(n, c):
    print(('PASS ' if c else 'FAIL ') + n, flush=True)
    if not c: fails.append(n)
app = G.App(0)
root = app.root
def pump(s):
    end = time.time() + s
    while time.time() < end:
        root.update(); time.sleep(0.02)
pump(1.5)
for i in range(len(G.PAGES)):
    app.show(i); pump(1.2)
    check('page %d shown' % i, app.pages[i] is not None and app.cur == i)
# Home labels have real values
app.show(0); pump(2)
h = app.pages[0]
check('home RAM text', '%' in h.ram_t.cget('text'))
check('home uptime text', len(h.up_t.cget('text')) > 2)
# RAM
app.show(1); pump(2)
p = app.pages[1]; check('ram process list filled', len(p.tv.get_children()) > 0)
p.go(); pump(6)
check('ram trim finished', p.btn.on and 'قبل' in p.res.cget('text'))
# junk with sandbox dir
app.show(2); pump(0.5)
j = app.pages[2]
d = tempfile.mkdtemp(); open(os.path.join(d, 'a.tmp'), 'wb').write(b'0' * 5000)
j.rows[0]['paths'] = [d]
j.scan(); pump(3)
check('junk scan found 5000', j.rows[0]['size'] == 5000)
import tkinter.messagebox as mb
mb.askyesno = lambda *a, **k: True
j.clean(); pump(3)
check('junk cleaned', os.listdir(d) == [])
# process page + kill
import subprocess
app.show(3); pump(0.5)
pp = app.pages[3]; pp.refresh(); pump(3)
check('proc list has rows', len(pp.tv.get_children()) > 5)
ch = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(60)'])
time.sleep(1); pp.refresh(); pump(3)
pp.q.set(str(os.path.basename(sys.executable)).lower())
pump(0.5)
target = None
for iid in pp.tv.get_children():
    v = pp.tv.item(iid, 'values')
    if int(v[2]) == ch.pid: target = iid
check('child visible in list', target is not None)
if target:
    pp.tv.selection_set(target); pp.kill(); pump(2)
    check('child killed from UI', ch.poll() is not None)
else:
    ch.kill()
# organizer
app.show(4); pump(0.5)
o = app.pages[4]
od = tempfile.mkdtemp(); old = time.time() - 3600
for n in ('a.jpg', 'b.pdf'):
    q = os.path.join(od, n); open(q, 'w').write('x'); os.utime(q, (old, old))
o.path.set(od); o.preview(); pump(0.5)
check('org preview 2 files', len(o.plan) == 2)
o.apply(); pump(0.5)
check('org applied', os.path.exists(os.path.join(od, 'صور', 'a.jpg')))
o.undo(); pump(0.5)
check('org undone', os.path.exists(os.path.join(od, 'a.jpg')))
# big files
app.show(5); pump(0.5)
b = app.pages[5]
bd = tempfile.mkdtemp()
for i in range(5): open(os.path.join(bd, 'f%d' % i), 'wb').write(b'0' * (i * 1000 + 10))
b.path.set(bd); b.go(); pump(3)
check('big list 5 rows', len(b.tv.get_children()) == 5)
# startup page
app.show(6); pump(1)
check('startup page ok', app.pages[6].tv is not None)
# timer
app.show(7); pump(0.5)
t = app.pages[7]
t.vw.set(1); pump(0.3)
t.toggle(); pump(1.2); check('timer running', t.running and t.left < 60)
t.toggle(); pump(0.3); check('timer paused', not t.running)
t.left = 1; t.toggle(); pump(2.5)
check('session counted', app.data.get('sessions') and list(app.data['sessions'].values())[0]['n'] == 1)
# notes
app.show(8); pump(0.5)
n = app.pages[8]; n.t.insert('end', 'تجربة'); pump(1.5)
check('notes saved', 'تجربة' in C.load_data().get('notes', ''))
app.show(9); pump(0.5)
app.close()
crash = os.path.join(C.DATA_DIR, 'crash.log')
check('no crash.log', not os.path.exists(crash))
if os.path.exists(crash): print(open(crash, encoding='utf-8').read())
print('FAILS:', fails)
sys.exit(1 if fails else 0)
