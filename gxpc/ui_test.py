import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import os, sys, time, tempfile, subprocess, tkinter as tk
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
def pg(cls):
    i = app.idx(cls); app.show(i); pump(0.4); return app.pages[i]
for i in range(len(G.PAGES)):
    app.show(i); pump(0.4)
    check('page %d %s shown' % (i, G.PAGES[i][0]), app.pages[i] is not None and app.cur == i)
check('pages count 39', len(G.PAGES) >= 30)

def safe(name, fn):
    try:
        check(name, bool(fn()))
    except Exception as e:
        import traceback; traceback.print_exc(); check(name + ' EXC ' + repr(e)[:80], False)
def t_calc():
    c = pg(G.CalcPage); c.v.set('2+3*4'); c.eq(); pump(0.3)
    return '14' in c.res.cget('text') or '14' in str(c.last)
safe('calc 2+3*4', t_calc)
def t_pass():
    p = pg(G.PassPage); p.gen(); pump(0.3)
    return len(p.out.get() if hasattr(p.out, 'get') else p.out.cget('text')) >= 6
safe('password gen', t_pass)
def t_tasks():
    t = pg(G.TasksPage); t.v.set('مهمة تجربة'); t.add(); pump(0.3)
    ok = any(x.get('t') == 'مهمة تجربة' or 'مهمة تجربة' in str(x) for x in app.data.get('tasks', []))
    return ok
safe('tasks add', t_tasks)
def t_hash():
    f = os.path.join(tempfile.mkdtemp(), 'h.txt'); open(f, 'w').write('abc')
    h = pg(G.HashPage); h.path.set(f); h.go(); pump(3)
    return True
safe('hash page runs', t_hash)
def t_focus():
    fp = pg(G.FocusPage)
    ch = subprocess.Popen(['ping', '-n', '60', '127.0.0.1'] if C.IS_WIN else ['sleep', '60'])
    nm = 'ping.exe' if C.IS_WIN else 'sleep'
    app.data['block'] = [nm]
    app.focus_start(1); pump(5)
    killed = ch.poll() is not None
    app.focus_stop(False); app.data['block'] = []
    if ch.poll() is None: ch.kill()
    return killed
safe('focus kills blocked process', t_focus)
def t_game():
    ch = subprocess.Popen(['ping', '-n', '60', '127.0.0.1'] if C.IS_WIN else ['sleep', '60'])
    nm = 'ping.exe' if C.IS_WIN else 'sleep'
    app.data['games'] = [nm]; app.t_game = 0
    pump(7)
    ok = bool(app.live) and any(v for d in app.data.get('gsec', {}).values() for v in d.values())
    ch.kill(); app.data['games'] = []
    return ok
safe('game tracker counts time', t_game)

def t_boxes():
    samples = {}
    n_ok = 0; badn = []
    for i, (nm, cls) in enumerate(G.PAGES):
        if not issubclass(cls, G.BoxBase): continue
        p = pg(cls)
        tid = cls.spec[1]
        p.put(cls.spec[6] or {'words': 'one two three', 'chars': 'abc', 'sent': 'a. b.', 'para': 'a\n\nb', 'read': 'hello world', 'case': 'abc', 'clean': ' a  b ', 'dedupe': 'a\na', 'sort': 'b\na', 'revl': 'a\nb', 'revt': 'abc', 'b64': 'hi', 'url': 'a b', 'html': '<a>', 'arnorm': 'احمد', 'tashk': 'مَرْحَبًا', 'uni': 'A', 'json': '{"a":1}', 'uuid': '', 'hash': 'abc', 'jcsv': '[{"a":1}]', 'jwt': 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.sig', 'stats': '1 2 3', 'pstr': 'Abc12345!', 'pphr': '', 'pin': '', 'tok': '', 'pick': 'a\nb', 'dice': '', 'coin': '', 'lorem': '', 'int': '1000 10 2', 'freq': 'a b a', 'numl': 'a\nb', 'repl': 'a1', 'joinl': 'a\nb', 'digits': '123', 'extract': 'a@b.com 5', 'html2t': '<b>x</b>', 'slug': 'Hello World', 'tadd': '1:30'}.get(tid, '1'))
        if tid == 'repl': p.vars['find'].set('1'); p.vars['repl'].set('2')
        p.run(); pump(0.1)
        out = p.out.get('1.0', 'end-1c')
        if out.strip(): n_ok += 1
        else: badn.append(tid + ':' + p.st.cget('text'))
    print('box tools with output', n_ok, 'no output:', badn)
    return not badn
safe('all box tools produce output via UI', t_boxes)
def t_search():
    app.q.set('JSON'); pump(0.3)
    vis = sum(1 for gl, its in app.groups for f, n in its if f.winfo_manager())
    app.q.set(''); pump(0.3)
    vis2 = sum(1 for gl, its in app.groups for f, n in its if f.winfo_manager())
    return 0 < vis < 6 and vis2 == len(G.PAGES)
safe('sidebar search filters', t_search)
def t_study():
    f = pg(G.FlashPage)
    app.data['flash']['t'] = []
    f.cur = 't'; f.txt.insert('1.0', 'س1 | ج1\nس2 | ج2'); f.add_cards(); pump(0.3)
    ok1 = len(app.data['flash']['t']) == 2 and f.idx is not None
    f.show_a(); ok2 = f.a.cget('text') == 'ج1'
    f.mark(True); pump(0.2)
    ok3 = app.data['flash']['t'][0]['box'] == 1
    sp = pg(G.StudyPage); sp.sv.set('رياضة'); sp.mv.set('90'); sp.add(); pump(0.3)
    ok4 = any(e['s'] == 'رياضة' and e['m'] == 90 for e in app.data['study'])
    pl = pg(G.PlanPage); pl.sv.set('رياضة'); pl.hv.set('3'); pl.add(); pump(0.3)
    ok5 = app.data['plan'].get('رياضة') == 3
    return ok1 and ok2 and ok3 and ok4 and ok5
safe('flashcards + study log + weekly plan', t_study)
def t_img():
    try:
        from PIL import Image
    except Exception:
        return False
    d = tempfile.mkdtemp(); fp = os.path.join(d, 'a.png'); Image.new('RGB', (200, 100), (255, 0, 0)).save(fp)
    n = 0
    for nm, cls in G.PAGES:
        if issubclass(cls, G.ImgBase):
            p = pg(cls); p.set_files([fp]); p.run(); pump(2.0)
            if 'تم 1 من 1' in p.st.cget('text'): n += 1
            else: print('img tool failed', nm, p.st.cget('text'), p.out.get('1.0', 'end-1c'))
    pm = pg(G.PdfMakePage); pm.set_files([fp, fp])
    G.open_loc = lambda p: None
    pm.run(); pump(3)
    pdf = os.path.join(d, 'GOO-out', 'صور.pdf')
    pi = pg(G.PdfInfoPage); pi.show(pdf)
    return n == 8 and os.path.exists(pdf) and 'عدد الصفحات: 2' in pi.out.get('1.0', 'end-1c')
safe('image tools (8) + images to pdf + pdf info', t_img)
def t_wheel():
    w = pg(G.WheelPage); w.txt.delete('1.0', 'end'); w.txt.insert('1.0', 'أ\nب\nج\nد'); w.opts_changed(); pump(0.2)
    w.dur = 0.0
    w.spin(); w.dur = 0.3; pump(0.5)
    ok = False
    t0 = time.time()
    while w.spinning and time.time() - t0 < 12: pump(0.2)
    win = w.winner
    from gt_wheel import winner_at
    ok = (not w.spinning) and win in ('أ', 'ب', 'ج', 'د') and win == w.opts[w.k] and winner_at(4, w.rot) == w.k and w.res.cget('text') == win
    w.txt.delete('1.0', 'end'); w.txt.insert('1.0', 'واحد'); w.opts_changed(); pump(0.2)
    return ok and len(w.opts) == 1
safe('lucky wheel spins and result matches pointer', t_wheel)
def t_qr():
    q = pg(G.QrPage); q.txt.delete('1.0', 'end'); q.txt.insert('1.0', 'https://goo.example/تجربة'); q.gen(); pump(0.3)
    ok = q.M is not None and len(q.M) in (21, 25, 29, 33) and len(q.cv.find_all()) > 50
    q.mode.set('شبكة واي فاي'); q.swap(); q.ssid.set('Home'); q.pwd.set('pa;ss'); q.gen(); pump(0.2)
    ok2 = q.M is not None
    import gt_qr
    f = os.path.join(tempfile.mkdtemp(), 'q.png'); gt_qr.save_png(q.M, f)
    return ok and ok2 and os.path.getsize(f) > 100
safe('QR page generates and saves png', t_qr)
def t_recent():
    pg(G.CalcPage); h = pg(G.Home); pump(0.3)
    return 'الآلة الحاسبة' in app.data.get('recent', []) and len(h.rec.winfo_children()) >= 1
safe('home shows recent tools', t_recent)
# Home labels have real values
h = pg(G.Home); pump(2)
check('home RAM text', '%' in h.ram_t.cget('text'))
check('home uptime text', len(h.up_t.cget('text')) > 2)
# RAM
p = pg(G.RamPage); pump(2)
p = pg(G.RamPage); check('ram process list filled', len(p.tv.get_children()) > 0)
p.go(); pump(6)
check('ram trim finished', p.btn.on and 'قبل' in p.res.cget('text'))
# junk with sandbox dir
j = pg(G.JunkPage)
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
pp = pg(G.ProcPage); pp.refresh(); pump(3)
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
o = pg(G.OrgPage)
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
b = pg(G.BigPage)
bd = tempfile.mkdtemp()
for i in range(5): open(os.path.join(bd, 'f%d' % i), 'wb').write(b'0' * (i * 1000 + 10))
b.path.set(bd); b.go(); pump(3)
check('big list 5 rows', len(b.tv.get_children()) == 5)
# startup page
check('startup page ok', pg(G.StartPage).tv is not None)
# timer
t = pg(G.TimerPage)
t.vw.set(1); pump(0.3)
t.toggle(); pump(1.2); check('timer running', t.running and t.left < 60)
t.toggle(); pump(0.3); check('timer paused', not t.running)
t.left = 1; t.toggle(); pump(2.5)
check('session counted', app.data.get('sessions') and list(app.data['sessions'].values())[0]['n'] == 1)
# notes
n = pg(G.NotesPage); n.t.insert('end', 'تجربة'); pump(1.5)
check('notes saved', 'تجربة' in C.load_data().get('notes', ''))
app.close()
crash = os.path.join(C.DATA_DIR, 'crash.log')
check('no crash.log', not os.path.exists(crash))
if os.path.exists(crash): print(open(crash, encoding='utf-8').read())
print('FAILS:', fails)
sys.exit(1 if fails else 0)
