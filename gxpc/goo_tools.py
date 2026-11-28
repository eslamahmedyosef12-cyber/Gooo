# -*- coding: utf-8 -*-
"""GOO Smart Tools (ادوات GOO الذكية). Offline, real tools only. Python 3.7 + tkinter."""
import os
import sys
import time
import queue
import threading
import datetime
import subprocess
import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as mb
import tkinter.filedialog as fd
import tkinter.font as tkfont

import gt_core as C

try:
    import winsound
except Exception:
    winsound = None

VERSION = '1.0.0'
BG = '#0b0f1a'
SIDE = '#0f1528'
CARD = '#151c33'
CARD2 = '#1d2748'
ACC = '#7c4dff'
ACC2 = '#2d8cff'
TXT = '#eef1ff'
SUB = '#8f9bc4'
OK = '#2ecc9a'
BAD = '#ff5d73'
WARN = '#ffb84d'
FONT = 'Tahoma'


def res_path(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def beep(kind):
    def run():
        try:
            if winsound:
                seq = [(880, 220), (1175, 220), (1568, 380)] if kind == 'work' else [(1175, 220), (880, 380)]
                for f, d in seq:
                    winsound.Beep(f, d)
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


class Btn(tk.Label):
    def __init__(self, parent, text, cmd, color=ACC, fg='white', size=11, padx=16, pady=7, **kw):
        tk.Label.__init__(self, parent, text=text, bg=color, fg=fg, font=(FONT, size, 'bold'),
                          padx=padx, pady=pady, cursor='hand2', **kw)
        self.cmd = cmd
        self.base = color
        self.on = True
        self.bind('<Button-1>', self._click)
        self.bind('<Enter>', lambda e: self._hover(True))
        self.bind('<Leave>', lambda e: self._hover(False))

    @staticmethod
    def _mix(c, k):
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
        return '#%02x%02x%02x' % (min(255, int(r + (255 - r) * k)), min(255, int(g + (255 - g) * k)), min(255, int(b + (255 - b) * k)))

    def _hover(self, h):
        if self.on:
            self.config(bg=self._mix(self.base, 0.14) if h else self.base)

    def _click(self, e):
        if self.on and self.cmd:
            self.cmd()

    def enable(self, v):
        self.on = v
        self.config(bg=self.base if v else '#2a3354', fg='white' if v else '#6a739a', cursor='hand2' if v else 'arrow')

    def recolor(self, c):
        self.base = c
        self.config(bg=c)


class Bar(tk.Canvas):
    def __init__(self, parent, h=14, color=ACC, track='#232d52', bg=CARD):
        tk.Canvas.__init__(self, parent, height=h, bg=bg, highlightthickness=0)
        self.v = 0.0
        self.t = 0.0
        self.color = color
        self.track = track
        self.running = False
        self.bind('<Configure>', lambda e: self.draw())

    def set(self, val, color=None):
        self.t = max(0.0, min(100.0, float(val)))
        if color:
            self.color = color
        if not self.running:
            self.running = True
            self.step()

    def step(self):
        self.v += (self.t - self.v) * 0.22
        if abs(self.t - self.v) < 0.25:
            self.v = self.t
            self.running = False
        self.draw()
        if self.running:
            self.after(16, self.step)

    def draw(self):
        self.delete('all')
        w = max(10, self.winfo_width())
        h = int(self['height'])
        self.create_rectangle(0, 0, w, h, fill=self.track, outline='')
        fw = int(w * self.v / 100.0)
        if fw > 0:
            self.create_rectangle(w - fw, 0, w, h, fill=self.color, outline='')


def card(parent, **kw):
    return tk.Frame(parent, bg=CARD, padx=kw.pop('padx', 16), pady=kw.pop('pady', 12), **kw)


def lbl(parent, text, size=11, color=TXT, bold=False, bg=CARD, **kw):
    return tk.Label(parent, text=text, bg=bg, fg=color, font=(FONT, size, 'bold' if bold else 'normal'), **kw)


class Page(tk.Frame):
    title = ''
    sub = ''

    def __init__(self, app):
        tk.Frame.__init__(self, app.content, bg=BG)
        self.app = app
        self.root = app.root
        h = tk.Frame(self, bg=BG)
        h.pack(fill='x', padx=26, pady=(18, 8))
        lbl(h, self.title, 20, TXT, True, bg=BG).pack(anchor='e')
        lbl(h, self.sub, 10, SUB, bg=BG, justify='right', wraplength=640).pack(anchor='e', pady=(2, 0))
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill='both', expand=True, padx=26, pady=(4, 14))

    def on_show(self):
        pass

    def on_hide(self):
        pass

    def bg_task(self, fn, done):
        q = queue.Queue()

        def run():
            try:
                q.put(('ok', fn()))
            except Exception as e:
                q.put(('err', e))
        threading.Thread(target=run, daemon=True).start()

        def poll():
            try:
                k, v = q.get_nowait()
            except queue.Empty:
                self.after(80, poll)
                return
            if k == 'ok':
                done(v)
            else:
                C.log_crash('bg task: %r' % (v,))
                done(None)
        self.after(80, poll)


def mk_tree(parent, cols, heads, widths, height=12, anchors=None):
    wrap = tk.Frame(parent, bg=CARD)
    tv = ttk.Treeview(wrap, columns=cols, show='headings', height=height, style='G.Treeview', selectmode='extended')
    for i, c in enumerate(cols):
        tv.heading(c, text=heads[i])
        tv.column(c, width=widths[i], anchor=(anchors[i] if anchors else 'e'), stretch=(i == len(cols) - 1 or widths[i] > 150))
    sb = ttk.Scrollbar(wrap, orient='vertical', command=tv.yview, style='G.Vertical.TScrollbar')
    tv.configure(yscrollcommand=sb.set)
    sb.pack(side='left', fill='y')
    tv.pack(side='right', fill='both', expand=True)
    return wrap, tv


# ================================================================ pages
class Home(Page):
    title = 'الرئيسية'
    sub = 'نظرة حية على جهازك. الأرقام حقيقية من ويندوز.'

    def __init__(self, app):
        Page.__init__(self, app)
        top = tk.Frame(self.body, bg=BG)
        top.pack(fill='x')
        c1 = card(top)
        c1.pack(side='right', fill='both', expand=True, padx=(8, 0))
        lbl(c1, 'الذاكرة RAM', 10, SUB).pack(anchor='e')
        self.ram_t = lbl(c1, '-', 16, TXT, True)
        self.ram_t.pack(anchor='e', pady=(2, 6))
        self.ram_b = Bar(c1)
        self.ram_b.pack(fill='x')
        c2 = card(top)
        c2.pack(side='right', fill='both', expand=True, padx=(8, 0))
        lbl(c2, 'المعالج CPU', 10, SUB).pack(anchor='e')
        self.cpu_t = lbl(c2, '-', 16, TXT, True)
        self.cpu_t.pack(anchor='e', pady=(2, 6))
        self.cpu_b = Bar(c2, color=ACC2)
        self.cpu_b.pack(fill='x')
        c3 = card(top)
        c3.pack(side='right', fill='both', expand=True)
        lbl(c3, 'مدة التشغيل', 10, SUB).pack(anchor='e')
        self.up_t = lbl(c3, '-', 16, TXT, True)
        self.up_t.pack(anchor='e', pady=(2, 6))
        lbl(c3, 'من آخر تشغيل للجهاز', 9, SUB).pack(anchor='e')

        mid = tk.Frame(self.body, bg=BG)
        mid.pack(fill='x', pady=(10, 0))
        self.disk_card = card(mid)
        self.disk_card.pack(side='right', fill='both', expand=True, padx=(8, 0))
        lbl(self.disk_card, 'مساحة الأقراص', 10, SUB).pack(anchor='e')
        self.disk_rows = []
        info = card(mid)
        info.pack(side='right', fill='both', expand=True)
        lbl(info, 'معلومات الجهاز', 10, SUB).pack(anchor='e')
        lbl(info, C.cpu_name(), 10, TXT, justify='right', wraplength=300).pack(anchor='e', pady=(4, 0))
        lbl(info, '%s  ·  %d أنوية' % (C.os_name().split('-')[0] + ' ' + C.os_name().split('-')[1] if '-' in C.os_name() else C.os_name(), os.cpu_count() or 1), 9, SUB, justify='right', wraplength=300).pack(anchor='e', pady=(2, 0))
        t, _a = C.mem_info()
        lbl(info, 'RAM: %s' % C.fmt_size(t), 10, TXT).pack(anchor='e', pady=(2, 0))

        lbl(self.body, 'اختصارات سريعة', 12, TXT, True, bg=BG).pack(anchor='e', pady=(14, 6))
        row = tk.Frame(self.body, bg=BG)
        row.pack(fill='x')
        for txt, idx in (('تنظيف الرام', 1), ('الملفات المؤقتة', 2), ('العمليات', 3), ('تايمر المذاكرة', 7)):
            b = Btn(row, txt, lambda i=idx: app.show(i), CARD2, TXT, 11, pady=10)
            b.pack(side='right', expand=True, fill='x', padx=4)
        self.job = None

    def on_show(self):
        C.cpu_percent()
        self.tick()

    def on_hide(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def tick(self):
        t, a = C.mem_info()
        used = t - a
        p = 100.0 * used / t if t else 0
        self.ram_t.config(text='%d%%  (%s من %s)' % (p, C.fmt_size(used), C.fmt_size(t)))
        self.ram_b.set(p, BAD if p > 85 else WARN if p > 65 else OK)
        c = C.cpu_percent()
        self.cpu_t.config(text='%d%%' % c)
        self.cpu_b.set(c, BAD if c > 85 else WARN if c > 60 else ACC2)
        s = C.uptime_seconds()
        d, r = divmod(s, 86400)
        h, r = divmod(r, 3600)
        self.up_t.config(text='%d يوم %d س %d د' % (d, h, r // 60) if d else '%d س %d د' % (h, r // 60))
        drives = C.fixed_drives()
        if len(self.disk_rows) != len(drives):
            for w in self.disk_rows:
                w[0].destroy()
            self.disk_rows = []
            for dr in drives:
                f = tk.Frame(self.disk_card, bg=CARD)
                f.pack(fill='x', pady=(6, 0))
                l = lbl(f, '', 9, TXT)
                l.pack(anchor='e')
                b = Bar(f, h=8, color=ACC)
                b.pack(fill='x')
                self.disk_rows.append((f, l, b))
        for (f, l, b), dr in zip(self.disk_rows, drives):
            pc = 100.0 * dr[2] / dr[1] if dr[1] else 0
            l.config(text='%s   حر %s من %s' % (dr[0], C.fmt_size(dr[3]), C.fmt_size(dr[1])))
            b.set(pc, BAD if pc > 90 else WARN if pc > 75 else ACC)
        self.job = self.after(1500, self.tick)


class RamPage(Page):
    title = 'تنظيف الرام'
    sub = 'بيطلب من ويندوز يسترجع الذاكرة اللي البرامج مش بتستخدمها دلوقتي. مفيش برنامج بيتقفل.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        self.t = lbl(c, '-', 18, TXT, True)
        self.t.pack(anchor='e')
        self.b = Bar(c, h=16)
        self.b.pack(fill='x', pady=(8, 8))
        self.res = lbl(c, 'اضغط تنظيف الآن وشوف الفرق قبل وبعد.', 11, SUB, justify='right', wraplength=620)
        self.res.pack(anchor='e')
        self.btn = Btn(c, 'تنظيف الآن', self.go, ACC, size=13, pady=10)
        self.btn.pack(anchor='e', pady=(12, 0))
        lbl(self.body, 'ملحوظة صريحة: الذاكرة اللي بتتحرر ممكن البرامج ترجع تاخدها لما تتحرك تاني. التنظيف بيفيد لحظيا لو الجهاز بطيء بسبب امتلاء الرام، مش حل دائم.', 9, SUB, bg=BG, justify='right', wraplength=700).pack(anchor='e', pady=(8, 8))
        lbl(self.body, 'أكتر البرامج استهلاكا للرام الآن', 12, TXT, True, bg=BG).pack(anchor='e', pady=(4, 6))
        w, self.tv = mk_tree(self.body, ('mem', 'name'), ('الذاكرة', 'البرنامج'), (120, 400), 8)
        w.pack(fill='both', expand=True)
        self.job = None

    def on_show(self):
        self.refresh()

    def on_hide(self):
        if self.job:
            self.after_cancel(self.job)

    def refresh(self):
        t, a = C.mem_info()
        p = 100.0 * (t - a) / t if t else 0
        self.t.config(text='متاح %s من %s' % (C.fmt_size(a), C.fmt_size(t)))
        self.b.set(p, BAD if p > 85 else WARN if p > 65 else OK)
        if not self.btn.on:
            return

        def work():
            return C.list_processes()[:8]

        def done(rows):
            if rows is None:
                return
            self.tv.delete(*self.tv.get_children())
            for pid, name, m in rows:
                self.tv.insert('', 'end', values=(C.fmt_size(m), name))
        self.bg_task(work, done)
        self.job = self.after(5000, self.refresh)

    def go(self):
        self.btn.enable(False)
        self.res.config(text='بنسترجع الذاكرة...', fg=WARN)

        def done(r):
            self.btn.enable(True)
            if not r:
                self.res.config(text='حصلت مشكلة. جرب تشغل البرنامج كمسؤول.', fg=BAD)
                return
            n, s, b, a = r
            gain = a - b
            if gain > 0:
                self.res.config(text='اتحرر %s. المتاح قبل %s وبعد %s. (%d برنامج اتعالج، %d مقدرناش نعدّله)' % (C.fmt_size(gain), C.fmt_size(b), C.fmt_size(a), n, s), fg=OK)
            else:
                self.res.config(text='المتاح قبل %s وبعد %s. مفيش فرق يذكر، الرام مرتاحة. (%d برنامج اتعالج)' % (C.fmt_size(b), C.fmt_size(a), n), fg=SUB)
            self.refresh()
        self.bg_task(C.trim_ram, done)


class JunkPage(Page):
    title = 'الملفات المؤقتة'
    sub = 'بيفحص الأول ويوريك الحجم، وبعدين تختار وتأكد. الملفات اللي ويندوز شغال عليها بتتسيب.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.rows = []
        self.cards = card(self.body)
        self.cards.pack(fill='x')
        for key, label, paths in C.junk_targets():
            f = tk.Frame(self.cards, bg=CARD)
            f.pack(fill='x', pady=3)
            var = tk.IntVar(value=1)
            sz = lbl(f, '-', 10, SUB, width=22, anchor='w')
            sz.pack(side='left')
            tk.Checkbutton(f, text=label, variable=var, bg=CARD, fg=TXT, selectcolor=CARD2, activebackground=CARD,
                           activeforeground=TXT, font=(FONT, 11), anchor='e', highlightthickness=0, bd=0).pack(side='right')
            self.rows.append({'key': key, 'paths': paths, 'var': var, 'sz': sz, 'n': 0, 'size': 0})
        self.total = lbl(self.body, 'اضغط فحص.', 14, TXT, True, bg=BG)
        self.total.pack(anchor='e', pady=(12, 4))
        self.msg = lbl(self.body, '', 10, SUB, bg=BG, justify='right', wraplength=700)
        self.msg.pack(anchor='e')
        r = tk.Frame(self.body, bg=BG)
        r.pack(anchor='e', pady=(10, 0))
        self.clean_btn = Btn(r, 'حذف المحدد', self.clean, BAD)
        self.clean_btn.pack(side='right', padx=(8, 0))
        self.clean_btn.enable(False)
        self.scan_btn = Btn(r, 'فحص', self.scan, ACC)
        self.scan_btn.pack(side='right')
        lbl(self.body, 'مش بنلمس ملفاتك الشخصية، ولا سلة المحذوفات، ولا التحميلات.', 9, SUB, bg=BG).pack(anchor='e', pady=(12, 0))

    def scan(self):
        self.scan_btn.enable(False)
        self.clean_btn.enable(False)
        self.total.config(text='بنفحص...', fg=WARN)
        for r in self.rows:
            r['sz'].config(text='...')

        def work():
            return [C.scan_junk(r['key'], r['paths']) for r in self.rows]

        def done(res):
            self.scan_btn.enable(True)
            if res is None:
                self.total.config(text='حصلت مشكلة في الفحص', fg=BAD)
                return
            tot = 0
            for r, (n, s) in zip(self.rows, res):
                r['n'], r['size'] = n, s
                r['sz'].config(text='%d ملف  ·  %s' % (n, C.fmt_size(s)))
                tot += s
            self.total.config(text='الإجمالي القابل للحذف: %s' % C.fmt_size(tot), fg=OK if tot else SUB)
            self.clean_btn.enable(tot > 0)
        self.bg_task(work, done)

    def clean(self):
        sel = [r for r in self.rows if r['var'].get() and r['size'] > 0]
        tot = sum(r['size'] for r in sel)
        if not sel:
            return
        if not mb.askyesno('تأكيد الحذف', 'هتتحذف %s من الملفات المؤقتة. مينفعش ترجعها. متأكد؟' % C.fmt_size(tot)):
            return
        self.clean_btn.enable(False)
        self.scan_btn.enable(False)
        self.total.config(text='بنحذف...', fg=WARN)

        def work():
            return [C.clean_junk(r['key'], r['paths']) for r in sel]

        def done(res):
            self.scan_btn.enable(True)
            if res is None:
                self.total.config(text='حصلت مشكلة', fg=BAD)
                return
            d = sum(x[0] for x in res)
            fr = sum(x[1] for x in res)
            fl = sum(x[2] for x in res)
            self.total.config(text='اتحرر %s' % C.fmt_size(fr), fg=OK)
            self.msg.config(text='اتحذف %d ملف. %d ملف كان مستخدم فاتسيب.' % (d, fl))
            self.scan()
        self.bg_task(work, done)


class ProcPage(Page):
    title = 'مدير العمليات'
    sub = 'شوف البرامج الشغالة وقفل اللي مش محتاجه. البرامج الأساسية للنظام محمية ومش بتتقفل.'

    def __init__(self, app):
        Page.__init__(self, app)
        bar = tk.Frame(self.body, bg=BG)
        bar.pack(fill='x', pady=(0, 8))
        self.kill_btn = Btn(bar, 'إغلاق المحدد', self.kill, BAD)
        self.kill_btn.pack(side='left')
        self.auto = tk.IntVar(value=1)
        tk.Checkbutton(bar, text='تحديث تلقائي', variable=self.auto, bg=BG, fg=TXT, selectcolor=CARD2, activebackground=BG,
                       activeforeground=TXT, font=(FONT, 10), highlightthickness=0, bd=0).pack(side='left', padx=12)
        self.q = tk.StringVar()
        e = tk.Entry(bar, textvariable=self.q, font=(FONT, 11), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', justify='right', width=26)
        e.pack(side='right', ipady=5)
        lbl(bar, 'بحث:', 10, SUB, bg=BG).pack(side='right', padx=6)
        self.q.trace('w', lambda *a: self.fill())
        w, self.tv = mk_tree(self.body, ('prot', 'mem', 'pid', 'name'), ('حماية', 'الذاكرة', 'PID', 'البرنامج'),
                             (70, 110, 80, 360), 15, ['center', 'e', 'e', 'e'])
        w.pack(fill='both', expand=True)
        self.info = lbl(self.body, '', 10, SUB, bg=BG)
        self.info.pack(anchor='e', pady=(6, 0))
        self.procs = []
        self.job = None
        self.busy = False

    def on_show(self):
        self.refresh()

    def on_hide(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def refresh(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        if not self.busy:
            self.busy = True

            def done(rows):
                self.busy = False
                if rows is not None:
                    self.procs = rows
                    self.fill()
            self.bg_task(C.list_processes, done)
        self.job = self.after(4000 if self.auto.get() else 1000, self.refresh if self.auto.get() else self.wait_auto)

    def wait_auto(self):
        self.job = None
        if self.auto.get():
            self.refresh()
        else:
            self.job = self.after(1000, self.wait_auto)

    def fill(self):
        sel = set(self.tv.item(i, 'values')[2] for i in self.tv.selection())
        q = self.q.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        tot = 0
        n = 0
        for pid, name, m in self.procs:
            if q and q not in name.lower():
                continue
            iid = self.tv.insert('', 'end', values=('محمي' if C.is_protected(name, pid) else '', C.fmt_size(m), str(pid), name))
            if str(pid) in sel:
                self.tv.selection_add(iid)
            tot += m
            n += 1
        self.info.config(text='%d عملية  ·  إجمالي الذاكرة %s' % (n, C.fmt_size(tot)))

    def kill(self):
        items = [self.tv.item(i, 'values') for i in self.tv.selection()]
        todo = [(int(v[2]), v[3]) for v in items if not C.is_protected(v[3], int(v[2]))]
        if not todo:
            mb.showinfo('GOO', 'اختار برنامج مش محمي الأول.')
            return
        names = ', '.join(sorted(set(n for _p, n in todo)))[:200]
        if not mb.askyesno('تأكيد', 'هتقفل: %s\nأي شغل مش متسيف فيها هيضيع. متأكد؟' % names):
            return
        bad = 0
        for pid, nm in todo:
            ok, _m = C.kill_process(pid, nm)
            if not ok:
                bad += 1
        time.sleep(0.4)
        if bad:
            mb.showwarning('GOO', 'مقدرناش نقفل %d. جرب تشغل البرنامج كمسؤول.' % bad)
        self.refresh()


class OrgPage(Page):
    title = 'منظم التحميلات'
    sub = 'بيرتب الملفات في فولدرات حسب النوع. بتشوف الخطة الأول، وفي زرار تراجع.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'اختيار فولدر', self.pick, CARD2, TXT, 10).pack(side='left')
        self.path = tk.StringVar(value=C.user_downloads())
        e = tk.Entry(r, textvariable=self.path, font=(FONT, 10), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', justify='left')
        e.pack(side='right', fill='x', expand=True, ipady=6, padx=(10, 0))
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=10)
        self.undo_btn = Btn(b, 'تراجع عن آخر ترتيب', self.undo, CARD2, TXT, 10)
        self.undo_btn.pack(side='right', padx=(8, 0))
        self.apply_btn = Btn(b, 'تنفيذ الترتيب', self.apply, OK)
        self.apply_btn.pack(side='right', padx=(8, 0))
        self.apply_btn.enable(False)
        Btn(b, 'معاينة', self.preview, ACC).pack(side='right')
        w, self.tv = mk_tree(self.body, ('cat', 'name'), ('هيتنقل إلى', 'الملف'), (110, 500), 12)
        w.pack(fill='both', expand=True)
        self.msg = lbl(self.body, 'الملفات الجديدة (أقل من دقيقة) وملفات التحميل الناقصة بتتسيب مكانها.', 10, SUB, bg=BG, justify='right', wraplength=700)
        self.msg.pack(anchor='e', pady=(8, 0))
        self.plan = []

    def on_show(self):
        self.undo_btn.enable(bool(self.app.data.get('last_org')))

    def pick(self):
        d = fd.askdirectory(initialdir=self.path.get())
        if d:
            self.path.set(os.path.normpath(d))

    def preview(self):
        f = self.path.get()
        if not os.path.isdir(f):
            mb.showwarning('GOO', 'الفولدر ده مش موجود.')
            return
        self.plan = C.plan_organize(f)
        self.tv.delete(*self.tv.get_children())
        for s, c in self.plan:
            self.tv.insert('', 'end', values=(c, os.path.basename(s)))
        cnt = {}
        for s, c in self.plan:
            cnt[c] = cnt.get(c, 0) + 1
        self.msg.config(text=('%d ملف: ' % len(self.plan) + '، '.join('%s %d' % (k, v) for k, v in cnt.items())) if self.plan else 'مفيش حاجة تترتب. الفولدر مرتب أو الملفات جديدة.', fg=TXT if self.plan else SUB)
        self.apply_btn.enable(bool(self.plan))

    def apply(self):
        f = self.path.get()
        if not self.plan or not mb.askyesno('تأكيد', 'هنرتب %d ملف جوه:\n%s\nتقدر تتراجع بعدها. نكمل؟' % (len(self.plan), f)):
            return
        moves, failed = C.apply_organize(f, self.plan)
        self.app.data['last_org'] = [[a, b] for a, b in moves]
        self.app.save()
        self.msg.config(text='اتنقل %d ملف%s.' % (len(moves), ('، و %d فشل' % failed) if failed else ''), fg=OK)
        self.plan = []
        self.tv.delete(*self.tv.get_children())
        self.apply_btn.enable(False)
        self.undo_btn.enable(bool(moves))

    def undo(self):
        mv = self.app.data.get('last_org') or []
        if not mv or not mb.askyesno('تراجع', 'هنرجّع %d ملف أماكنهم الأصلية. نكمل؟' % len(mv)):
            return
        ok, bad = C.undo_organize([(a, b) for a, b in mv])
        self.app.data['last_org'] = []
        self.app.save()
        self.msg.config(text='اترجع %d ملف%s.' % (ok, ('، و %d مش موجود' % bad) if bad else ''), fg=OK)
        self.undo_btn.enable(False)


class BigPage(Page):
    title = 'أكبر الملفات'
    sub = 'بيدوّر على أكتر الملفات اللي واخدة مساحة عشان تعرف تمسح إيه. الحذف نهائي وبيطلب تأكيد.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        self.go_btn = Btn(r, 'ابدأ الفحص', self.go, ACC)
        self.go_btn.pack(side='left')
        self.stop_btn = Btn(r, 'إيقاف', self.stop, CARD2, TXT, 10)
        self.stop_btn.pack(side='left', padx=8)
        self.stop_btn.enable(False)
        Btn(r, 'اختيار فولدر', self.pick, CARD2, TXT, 10).pack(side='right')
        drs = C.fixed_drives()
        self.path = tk.StringVar(value=(drs[0][0] if drs else C.user_downloads()))
        e = tk.Entry(r, textvariable=self.path, font=(FONT, 10), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', justify='left', width=34)
        e.pack(side='right', ipady=6, padx=8)
        self.status = lbl(self.body, 'اختار مكان وابدأ.', 10, SUB, bg=BG)
        self.status.pack(anchor='e', pady=(8, 4))
        w, self.tv = mk_tree(self.body, ('size', 'path'), ('الحجم', 'المسار'), (110, 560), 12)
        w.pack(fill='both', expand=True)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=(8, 0))
        Btn(b, 'حذف المحدد', self.delete, BAD, size=10).pack(side='right', padx=(8, 0))
        Btn(b, 'فتح مكان الملف', self.openloc, CARD2, TXT, 10).pack(side='right')
        self.cancel = False
        self.cnt = 0

    def pick(self):
        d = fd.askdirectory(initialdir=self.path.get())
        if d:
            self.path.set(os.path.normpath(d))

    def stop(self):
        self.cancel = True

    def go(self):
        root = self.path.get()
        if not os.path.isdir(root):
            mb.showwarning('GOO', 'المكان ده مش موجود.')
            return
        self.cancel = False
        self.cnt = 0
        self.go_btn.enable(False)
        self.stop_btn.enable(True)
        self.tv.delete(*self.tv.get_children())
        self.status.config(text='بنفحص...', fg=WARN)

        def prog(n):
            self.cnt = n

        def poll():
            if not self.go_btn.on:
                self.status.config(text='بنفحص... %d ملف' % self.cnt)
                self.after(300, poll)
        self.after(300, poll)

        def done(rows):
            self.go_btn.enable(True)
            self.stop_btn.enable(False)
            if rows is None:
                self.status.config(text='حصلت مشكلة', fg=BAD)
                return
            self.status.config(text=('اتفحص %d ملف. ' % self.cnt) + ('(اتوقف قبل ما يخلص)' if self.cancel else 'خلص.'), fg=OK)
            for sz, p in rows:
                self.tv.insert('', 'end', values=(C.fmt_size(sz), p))
        self.bg_task(lambda: C.find_big(root, 50, lambda: self.cancel, prog), done)

    def sel_paths(self):
        return [self.tv.item(i, 'values')[1] for i in self.tv.selection()]

    def openloc(self):
        p = self.sel_paths()
        if p:
            try:
                subprocess.Popen(['explorer', '/select,', os.path.normpath(p[0])])
            except Exception:
                mb.showinfo('GOO', p[0])

    def delete(self):
        ps = self.sel_paths()
        if not ps:
            return
        if not mb.askyesno('حذف نهائي', 'هتتحذف %d ملف نهائي (مش هتروح السلة). متأكد؟\n\n%s' % (len(ps), '\n'.join(ps[:5]))):
            return
        bad = 0
        for p in ps:
            try:
                os.remove(p)
            except Exception:
                bad += 1
        for i in list(self.tv.selection()):
            if not os.path.exists(self.tv.item(i, 'values')[1]):
                self.tv.delete(i)
        if bad:
            mb.showwarning('GOO', 'مقدرناش نحذف %d ملف (مستخدم أو مفيش صلاحية).' % bad)


class StartPage(Page):
    title = 'برامج بدء التشغيل'
    sub = 'البرامج اللي بتفتح مع ويندوز وبتبطّئ الجهاز. تقدر توقف بتاعت حسابك وترجّعها وقت ما تحب.'

    def __init__(self, app):
        Page.__init__(self, app)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=(0, 8))
        self.tog = Btn(b, 'إيقاف / تشغيل المحدد', self.toggle, ACC)
        self.tog.pack(side='right')
        w, self.tv = mk_tree(self.body, ('state', 'scope', 'name', 'cmd'), ('الحالة', 'النطاق', 'الاسم', 'الأمر'),
                             (80, 70, 160, 380), 13, ['center', 'center', 'e', 'e'])
        w.pack(fill='both', expand=True)
        self.msg = lbl(self.body, 'برامج النطاق HKLM (لكل المستخدمين) للعرض بس، لأن تعديلها محتاج صلاحية مسؤول.', 10, SUB, bg=BG, justify='right', wraplength=700)
        self.msg.pack(anchor='e', pady=(8, 0))

    def on_show(self):
        self.refresh()

    def refresh(self):
        self.tv.delete(*self.tv.get_children())
        self.rows = []
        for scope, n, cmd, can in C.startup_items():
            self.tv.insert('', 'end', values=('شغال', scope, n, cmd))
        for it in self.app.data.get('startup_off', []):
            self.tv.insert('', 'end', values=('موقوف', 'HKCU', it['name'], it['command']))
        if not self.tv.get_children():
            self.msg.config(text='مفيش برامج بدء تشغيل متسجلة في المكان ده.')

    def toggle(self):
        sel = self.tv.selection()
        if not sel:
            return
        state, scope, name, cmd = self.tv.item(sel[0], 'values')
        off = self.app.data.setdefault('startup_off', [])
        if scope != 'HKCU':
            mb.showinfo('GOO', 'ده برنامج لكل المستخدمين. محتاج مسؤول، فبنعرضه بس.')
            return
        if state == 'شغال':
            if not mb.askyesno('تأكيد', 'نوقف "%s" من البدء مع ويندوز؟ تقدر ترجعه من هنا.' % name):
                return
            if C.startup_disable(name, cmd):
                off.append({'name': name, 'command': cmd})
                self.app.save()
            else:
                mb.showwarning('GOO', 'مقدرناش نوقفه.')
        else:
            if C.startup_enable(name, cmd):
                self.app.data['startup_off'] = [i for i in off if i['name'] != name]
                self.app.save()
            else:
                mb.showwarning('GOO', 'مقدرناش نرجعه.')
        self.refresh()


class TimerPage(Page):
    title = 'تايمر المذاكرة'
    sub = 'بومودورو: تركيز ثم راحة. صوت تنبيه في آخر كل جلسة، وبيتسجل كام جلسة خلصت النهاردة.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.mode = 'work'
        self.left = 25 * 60
        self.total = 25 * 60
        self.running = False
        self.job = None
        self.end = 0
        row = tk.Frame(self.body, bg=BG)
        row.pack(fill='both', expand=True)
        side = card(row)
        side.pack(side='right', fill='y', padx=(12, 0))
        lbl(side, 'الإعدادات (دقايق)', 11, TXT, True).pack(anchor='e')
        self.vw = tk.IntVar(value=app.data.get('t_work', 25))
        self.vb = tk.IntVar(value=app.data.get('t_break', 5))
        self.vl = tk.IntVar(value=app.data.get('t_long', 15))
        for txt, var, lo, hi in (('مدة التركيز', self.vw, 1, 120), ('راحة قصيرة', self.vb, 1, 60), ('راحة طويلة', self.vl, 1, 90)):
            f = tk.Frame(side, bg=CARD)
            f.pack(fill='x', pady=6)
            tk.Spinbox(f, from_=lo, to=hi, width=4, textvariable=var, font=(FONT, 12), justify='center', command=self.apply_cfg,
                       bg=CARD2, fg=TXT, buttonbackground=CARD2, relief='flat', insertbackground=TXT).pack(side='left')
            lbl(f, txt, 10, SUB).pack(side='right')
            var.trace('w', lambda *a: self.apply_cfg())
        tk.Frame(side, bg=CARD2, height=1).pack(fill='x', pady=10)
        self.today = lbl(side, '', 11, TXT, True, justify='right')
        self.today.pack(anchor='e')
        self.week = lbl(side, '', 9, SUB, justify='right')
        self.week.pack(anchor='e', pady=(4, 0))
        mid = tk.Frame(row, bg=BG)
        mid.pack(side='right', fill='both', expand=True)
        self.cv = tk.Canvas(mid, width=300, height=300, bg=BG, highlightthickness=0)
        self.cv.pack(pady=(4, 6))
        bt = tk.Frame(mid, bg=BG)
        bt.pack()
        self.skip = Btn(bt, 'تخطي', self.skip_phase, CARD2, TXT, 10)
        self.skip.pack(side='left', padx=4)
        self.reset_b = Btn(bt, 'إعادة', self.reset, CARD2, TXT, 10)
        self.reset_b.pack(side='left', padx=4)
        self.go = Btn(bt, 'ابدأ', self.toggle, ACC, size=13, padx=30, pady=9)
        self.go.pack(side='left', padx=4)
        self.draw()
        self.refresh_stats()

    def apply_cfg(self):
        try:
            w, b, l = int(self.vw.get()), int(self.vb.get()), int(self.vl.get())
        except Exception:
            return
        self.app.data['t_work'], self.app.data['t_break'], self.app.data['t_long'] = w, b, l
        self.app.save()
        if not self.running:
            self.reset()

    def dur(self):
        d = self.app.data
        if self.mode == 'work':
            return int(d.get('t_work', 25)) * 60
        if self.mode == 'long':
            return int(d.get('t_long', 15)) * 60
        return int(d.get('t_break', 5)) * 60

    def reset(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        self.running = False
        self.total = self.left = self.dur()
        self.go.config(text='ابدأ')
        self.draw()

    def toggle(self):
        if self.running:
            self.running = False
            self.left = max(0, int(self.end - time.time()))
            self.go.config(text='كمل')
            if self.job:
                self.after_cancel(self.job)
                self.job = None
        else:
            self.running = True
            self.end = time.time() + self.left
            self.go.config(text='إيقاف مؤقت')
            self.tick()

    def tick(self):
        self.left = max(0, int(round(self.end - time.time())))
        self.draw()
        if self.left <= 0:
            self.finish()
            return
        self.job = self.after(250, self.tick)

    def finish(self):
        self.running = False
        if self.mode == 'work':
            day = datetime.date.today().isoformat()
            st = self.app.data.setdefault('sessions', {})
            e = st.setdefault(day, {'n': 0, 'min': 0})
            e['n'] += 1
            e['min'] += int(self.app.data.get('t_work', 25))
            self.app.save()
            beep('work')
            n = e['n']
            self.mode = 'long' if n % 4 == 0 else 'break'
        else:
            beep('break')
            self.mode = 'work'
        self.refresh_stats()
        self.total = self.left = self.dur()
        self.go.config(text='ابدأ')
        self.draw()
        self.app.root.bell()

    def skip_phase(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        self.running = False
        self.mode = 'break' if self.mode == 'work' else 'work'
        self.total = self.left = self.dur()
        self.go.config(text='ابدأ')
        self.draw()

    def refresh_stats(self):
        st = self.app.data.get('sessions', {})
        t = st.get(datetime.date.today().isoformat(), {'n': 0, 'min': 0})
        self.today.config(text='النهاردة: %d جلسة  ·  %d دقيقة' % (t['n'], t['min']))
        wk = 0
        mins = 0
        for i in range(7):
            e = st.get((datetime.date.today() - datetime.timedelta(days=i)).isoformat())
            if e:
                wk += e['n']
                mins += e['min']
        self.week.config(text='آخر 7 أيام: %d جلسة  ·  %d دقيقة' % (wk, mins))

    def draw(self):
        c = self.cv
        c.delete('all')
        col = ACC if self.mode == 'work' else OK if self.mode == 'break' else ACC2
        c.create_oval(30, 30, 270, 270, outline='#1d2748', width=16)
        frac = (self.left / float(self.total)) if self.total else 0
        if frac > 0:
            c.create_arc(30, 30, 270, 270, start=90, extent=-360 * frac, style='arc', outline=col, width=16)
        m, s = divmod(self.left, 60)
        c.create_text(150, 140, text='%02d:%02d' % (m, s), fill=TXT, font=(FONT, 40, 'bold'))
        c.create_text(150, 190, text={'work': 'وقت التركيز', 'break': 'راحة قصيرة', 'long': 'راحة طويلة'}[self.mode], fill=col, font=(FONT, 13, 'bold'))
        self.app.root.title(('%02d:%02d  ' % (m, s) if self.running else '') + 'أدوات GOO الذكية')


class NotesPage(Page):
    title = 'ملاحظات سريعة'
    sub = 'بتتحفظ لوحدها كل ما تكتب. بتفضل موجودة لما تقفل البرنامج.'

    def __init__(self, app):
        Page.__init__(self, app)
        w = tk.Frame(self.body, bg=CARD)
        w.pack(fill='both', expand=True)
        self.t = tk.Text(w, font=(FONT, 12), bg=CARD, fg=TXT, insertbackground=TXT, relief='flat', wrap='word', padx=12, pady=10, undo=True)
        sb = ttk.Scrollbar(w, orient='vertical', command=self.t.yview, style='G.Vertical.TScrollbar')
        self.t.configure(yscrollcommand=sb.set)
        sb.pack(side='left', fill='y')
        self.t.pack(side='right', fill='both', expand=True)
        self.t.tag_configure('r', justify='right')
        self.t.insert('1.0', app.data.get('notes', ''))
        self.t.tag_add('r', '1.0', 'end')
        self.st = lbl(self.body, '', 9, SUB, bg=BG)
        self.st.pack(anchor='e', pady=(6, 0))
        self.job = None
        self.t.bind('<<Modified>>', self.mod)

    def mod(self, e=None):
        if not self.t.edit_modified():
            return
        self.t.edit_modified(False)
        self.t.tag_add('r', '1.0', 'end')
        if self.job:
            self.after_cancel(self.job)
        self.job = self.after(600, self.save)

    def save(self):
        self.app.data['notes'] = self.t.get('1.0', 'end-1c')
        ok = self.app.save()
        self.st.config(text='اتحفظت %s' % time.strftime('%H:%M:%S') if ok else 'مقدرناش نحفظ', fg=SUB if ok else BAD)


class AboutPage(Page):
    title = 'عن البرنامج'
    sub = 'أدوات GOO الذكية  ·  الإصدار %s' % VERSION

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        for t, col, b in (('تطوير: المصري Goo', TXT, True),
                          ('مجاني، بدون إعلانات وبدون إنترنت. كل الأدوات بتشتغل على جهازك بس.', SUB, False)):
            lbl(c, t, 12, col, b, justify='right', wraplength=680).pack(anchor='e', pady=2)
        c2 = card(self.body)
        c2.pack(fill='x', pady=(10, 0))
        lbl(c2, 'اللي كل أداة بتعمله فعلا', 12, TXT, True).pack(anchor='e', pady=(0, 6))
        for t in ('تنظيف الرام: بيطلب من ويندوز يسترجع ذاكرة البرامج الخاملة. بيفيد لحظيا ومش دائم.',
                  'الملفات المؤقتة: بيمسح مؤقتات ويندوز والمستخدم وكاش كروم بعد معاينة وتأكيد.',
                  'العمليات: بيقفل البرامج اللي تختارها. برامج النظام محمية.',
                  'المنظم: بينقل الملفات لفولدرات حسب النوع مع تراجع.',
                  'أكبر الملفات وبدء التشغيل: عرض حقيقي وتحكم بعد تأكيد.',
                  'مفيش حاجة هنا بتزود الفريمات أو بتسرّع المعالج. ده مش ممكن من برنامج عادي.'):
            lbl(c2, t, 10, SUB, justify='right', wraplength=680).pack(anchor='e', pady=1)
        lbl(self.body, 'ملفاتك وإعداداتك بتتحفظ في: %s' % C.DATA_DIR, 9, SUB, bg=BG, justify='right', wraplength=700).pack(anchor='e', pady=(12, 0))


# ================================================================ app
PAGES = [('الرئيسية', Home), ('تنظيف الرام', RamPage), ('الملفات المؤقتة', JunkPage), ('العمليات', ProcPage),
         ('منظم التحميلات', OrgPage), ('أكبر الملفات', BigPage), ('بدء التشغيل', StartPage),
         ('تايمر المذاكرة', TimerPage), ('ملاحظات', NotesPage), ('عن البرنامج', AboutPage)]


class App:
    def __init__(self, page=0, size=None):
        global FONT
        self.root = root = tk.Tk()
        try:
            fams = set(tkfont.families(root))
            for f in ('Tahoma', 'Segoe UI', 'Arial'):
                if f in fams:
                    FONT = f
                    break
        except Exception:
            pass
        root.report_callback_exception = lambda e, v, tb: C.log_crash(''.join(__import__('traceback').format_exception(e, v, tb)))
        root.title('أدوات GOO الذكية')
        root.configure(bg=BG)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        ww, wh = min(960, sw - 20), min(640, sh - 70)
        root.geometry('%dx%d+%d+%d' % (ww, wh, max(0, (sw - ww) // 2), 5))
        root.minsize(min(820, sw - 20), min(560, sh - 70))
        if size:
            root.geometry('%dx%d+0+0' % size)
        try:
            root.iconbitmap(res_path('icon.ico'))
        except Exception:
            pass
        self.data = C.load_data()
        st = ttk.Style(root)
        try:
            st.theme_use('clam')
        except Exception:
            pass
        st.configure('G.Treeview', background=CARD, fieldbackground=CARD, foreground=TXT, rowheight=26, borderwidth=0, font=(FONT, 10))
        st.configure('G.Treeview.Heading', background=CARD2, foreground=SUB, relief='flat', font=(FONT, 10, 'bold'))
        st.map('G.Treeview', background=[('selected', ACC)], foreground=[('selected', 'white')])
        st.map('G.Treeview.Heading', background=[('active', CARD2)])
        st.configure('G.Vertical.TScrollbar', background=CARD2, troughcolor=BG, bordercolor=BG, arrowcolor=SUB, lightcolor=CARD2, darkcolor=CARD2)

        self.side = tk.Frame(root, bg=SIDE, width=210)
        self.side.pack(side='right', fill='y')
        self.side.pack_propagate(False)
        self.content = tk.Frame(root, bg=BG)
        self.content.pack(side='left', fill='both', expand=True)
        try:
            self.logo = tk.PhotoImage(file=res_path('logo.png'))
            tk.Label(self.side, image=self.logo, bg=SIDE).pack(pady=(18, 4))
        except Exception:
            pass
        tk.Label(self.side, text='GOO', bg=SIDE, fg=TXT, font=(FONT, 20, 'bold')).pack()
        tk.Label(self.side, text='الأدوات الذكية', bg=SIDE, fg=SUB, font=(FONT, 10)).pack(pady=(0, 14))
        self.navs = []
        self.pages = []
        for i, (name, cls) in enumerate(PAGES):
            f = tk.Frame(self.side, bg=SIDE, cursor='hand2')
            f.pack(fill='x', pady=1)
            bar = tk.Frame(f, bg=SIDE, width=4)
            bar.pack(side='right', fill='y')
            l = tk.Label(f, text=name, bg=SIDE, fg=SUB, font=(FONT, 11), anchor='e', padx=14, pady=8)
            l.pack(side='right', fill='x', expand=True)
            for w in (f, l):
                w.bind('<Button-1>', lambda e, i=i: self.show(i))
                w.bind('<Enter>', lambda e, i=i: self.hov(i, True))
                w.bind('<Leave>', lambda e, i=i: self.hov(i, False))
            self.navs.append((f, bar, l))
            self.pages.append(None)
        tk.Label(self.side, text='تطوير: المصري Goo', bg=SIDE, fg=SUB, font=(FONT, 8)).pack(side='bottom', pady=10)
        self.cur = -1
        self.show(page)
        root.protocol('WM_DELETE_WINDOW', self.close)

    def hov(self, i, h):
        if i != self.cur:
            f, bar, l = self.navs[i]
            c = '#161f3b' if h else SIDE
            f.config(bg=c)
            l.config(bg=c)

    def show(self, i):
        if i == self.cur:
            return
        if self.cur >= 0:
            p = self.pages[self.cur]
            p.on_hide()
            p.pack_forget()
            f, bar, l = self.navs[self.cur]
            f.config(bg=SIDE)
            bar.config(bg=SIDE)
            l.config(bg=SIDE, fg=SUB)
        if self.pages[i] is None:
            self.pages[i] = PAGES[i][1](self)
        self.cur = i
        f, bar, l = self.navs[i]
        f.config(bg='#1a2347')
        l.config(bg='#1a2347', fg=TXT)
        bar.config(bg=ACC)
        self.pages[i].pack(fill='both', expand=True)
        self.pages[i].on_show()

    def save(self):
        return C.save_data(self.data)

    def close(self):
        try:
            p = self.pages[7]
            if p is not None:
                p.apply_cfg()
            n = self.pages[8]
            if n is not None:
                self.data['notes'] = n.t.get('1.0', 'end-1c')
            self.save()
        except Exception:
            pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    page = 0
    size = None
    a = sys.argv[1:]
    for i, x in enumerate(a):
        try:
            if x == '--page':
                page = int(a[i + 1])
            elif x == '--size':
                size = tuple(int(v) for v in a[i + 1].split('x'))
        except Exception:
            pass
    try:
        App(page, size).run()
    except Exception:
        import traceback
        C.log_crash(traceback.format_exc())
        try:
            mb.showerror('GOO', 'حصلت مشكلة. التفاصيل في crash.log جوه: %s' % C.DATA_DIR)
        except Exception:
            pass


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--selftest':
        t, a = C.mem_info()
        print('selftest ok', t > 0, len(C.list_processes()) > 0)
        sys.exit(0)
    main()
