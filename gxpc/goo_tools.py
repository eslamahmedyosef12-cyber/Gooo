# -*- coding: utf-8 -*-
"""GOO Smart Tools (ادوات GOO الذكية). Offline, real tools only. Python 3.7 + tkinter."""
import os
import math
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
import gt_box as B
import gt_study as S
import gt_img as GI
import gt_qr as Q
import gt_wheel as W

try:
    import winsound
except Exception:
    winsound = None

VERSION = '2.2.0'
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
        for txt, cls in (('تنظيف الرام', RamPage), ('الملفات المؤقتة', JunkPage), ('العمليات', ProcPage), ('تايمر المذاكرة', TimerPage)):
            b = Btn(row, txt, lambda c=cls: app.show(app.idx(c)), CARD2, TXT, 11, pady=10)
            b.pack(side='right', expand=True, fill='x', padx=4)
        self.job = None
        lbl(self.body, 'آخر ما استخدمته', 11, TXT, True, bg=BG).pack(anchor='e', pady=(14, 4))
        self.rec = tk.Frame(self.body, bg=BG)
        self.rec.pack(fill='x')

    def fill_recent(self):
        for w in self.rec.winfo_children():
            w.destroy()
        names = [n for n in self.app.data.get('recent', []) if any(n == p[0] for p in PAGES)][:6]
        if not names:
            lbl(self.rec, 'هتظهر هنا الأدوات اللي بتفتحها.', 10, SUB, bg=BG).pack(anchor='e')
            return
        for n in names:
            i = [p[0] for p in PAGES].index(n)
            Btn(self.rec, n, lambda i=i: self.app.show(i), CARD2, TXT, 10, pady=6).pack(side='right', padx=3)

    def on_show(self):
        C.cpu_percent()
        self.fill_recent()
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
        rc = card(self.body)
        rc.pack(fill='x', pady=(8, 0))
        self.rb_lbl = lbl(rc, '...', 10, SUB)
        self.rb_lbl.pack(side='left')
        Btn(rc, 'إفراغ السلة', self.empty_rb, CARD2, TXT, 10, pady=4).pack(side='right', padx=(8, 0))
        lbl(rc, 'سلة المحذوفات', 11, TXT).pack(side='right')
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

    def on_show(self):
        self.rb_refresh()

    def rb_refresh(self):
        r = C.recycle_info()
        self.rb_lbl.config(text=('%d عنصر  ·  %s' % (r[1], C.fmt_size(r[0]))) if r else 'غير متاح')

    def empty_rb(self):
        r = C.recycle_info()
        if not r or r[1] == 0:
            mb.showinfo('GOO', 'السلة فاضية.')
            return
        if mb.askyesno('تأكيد', 'هتتمسح %d عنصر (%s) من السلة نهائي. متأكد؟' % (r[1], C.fmt_size(r[0]))):
            C.recycle_empty()
            self.rb_refresh()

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
    sub = 'أدوات GOO الذكية  ·  الإصدار %s  ·  أوفلاين بالكامل' % VERSION

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        lbl(c, 'تطوير: المصري Goo', 12, TXT, True, justify='right').pack(anchor='e', pady=2)
        lbl(c, 'مجاني، بدون إعلانات وبدون إنترنت خالص. كل الأدوات بتشتغل على جهازك بس، وكل بياناتك محفوظة عندك.', 10, SUB, justify='right', wraplength=680).pack(anchor='e', pady=2)
        c2 = card(self.body)
        c2.pack(fill='x', pady=(10, 0))
        lbl(c2, 'ملاحظات صريحة', 12, TXT, True).pack(anchor='e', pady=(0, 6))
        for t in ('تنظيف الرام بيفيد لحظيا لو الرام ممتلية، ومش حل دائم.',
                  'مفيش حاجة هنا بتزود الفريمات أو بتسرّع المعالج. ده مش ممكن من برنامج عادي.',
                  'وضع التركيز ومراقبة الألعاب ومنع السهر بيشتغلوا طول ما البرنامج مفتوح بس.',
                  'مواقيت الصلاة بتتحسب فلكيا وتقريبية. اتأكد من التقويم الرسمي.',
                  'تسجيل الصوت تجريبي ومحتاج مايك. بديله اختيار ملف WAV.',
                  'أي حذف نهائي بيطلب تأكيد منك قبل التنفيذ.'):
            lbl(c2, t, 10, SUB, justify='right', wraplength=680).pack(anchor='e', pady=1)
        lbl(self.body, 'ملفاتك وإعداداتك بتتحفظ في: %s' % C.DATA_DIR, 9, SUB, bg=BG, justify='right', wraplength=700).pack(anchor='e', pady=(12, 0))


# ================================================================ v2 pages
def ent(parent, var=None, width=None, justify='right', **kw):
    e = tk.Entry(parent, textvariable=var, font=(FONT, 11), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat',
                 justify=justify, **kw)
    if width:
        e.config(width=width)
    return e


def chk(parent, text, var, bg=CARD, **kw):
    return tk.Checkbutton(parent, text=text, variable=var, bg=bg, fg=TXT, selectcolor=CARD2, activebackground=bg,
                          activeforeground=TXT, font=(FONT, 10), highlightthickness=0, bd=0, **kw)


def combo(parent, values, var, width=18):
    return ttk.Combobox(parent, values=values, textvariable=var, state='readonly', width=width, font=(FONT, 10), justify='right')


def spin(parent, var, lo, hi, width=5, **kw):
    return tk.Spinbox(parent, from_=lo, to=hi, width=width, textvariable=var, font=(FONT, 11), justify='center',
                      bg=CARD2, fg=TXT, buttonbackground=CARD2, relief='flat', insertbackground=TXT, **kw)


def open_loc(path):
    try:
        subprocess.Popen(['explorer', '/select,', os.path.normpath(path)])
    except Exception:
        pass


class ScanPage(Page):
    """Shared helpers for pages that scan folders in a background thread."""

    def init_scan(self, default_path, btn_text='ابدأ الفحص'):
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        self.go_btn = Btn(r, btn_text, self.go, ACC)
        self.go_btn.pack(side='left')
        self.stop_btn = Btn(r, 'إيقاف', self.stop, CARD2, TXT, 10)
        self.stop_btn.pack(side='left', padx=8)
        self.stop_btn.enable(False)
        Btn(r, 'اختيار فولدر', self.pick, CARD2, TXT, 10).pack(side='right')
        self.path = tk.StringVar(value=default_path)
        ent(r, self.path, justify='left').pack(side='right', fill='x', expand=True, ipady=6, padx=8)
        self.status = lbl(self.body, '', 10, SUB, bg=BG)
        self.status.pack(anchor='e', pady=(8, 4))
        self.cancel = False
        self.cnt = {'n': 0}
        self.running = False

    def pick(self):
        d = fd.askdirectory(initialdir=self.path.get())
        if d:
            self.path.set(os.path.normpath(d))

    def stop(self):
        self.cancel = True

    def begin(self):
        self.cancel = False
        self.cnt['n'] = 0
        self.running = True
        self.go_btn.enable(False)
        self.stop_btn.enable(True)
        self.status.config(text='بنفحص...', fg=WARN)
        self.poll()

    def poll(self):
        if self.running:
            self.status.config(text='بنفحص... %d ملف' % self.cnt['n'], fg=WARN)
            self.after(300, self.poll)

    def end(self):
        self.running = False
        self.go_btn.enable(True)
        self.stop_btn.enable(False)

    def prog(self, n):
        self.cnt['n'] = n


class FolderPage(ScanPage):
    title = 'حجم الفولدرات'
    sub = 'بتشوف أنهي فولدر واخد مساحة أكتر جوه المكان اللي تختاره.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.init_scan(os.path.expanduser('~'))
        w, self.tv = mk_tree(self.body, ('pc', 'size', 'name'), ('النسبة', 'الحجم', 'الاسم'), (80, 110, 480), 13)
        w.pack(fill='both', expand=True)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=(8, 0))
        Btn(b, 'فتح', self.opn, CARD2, TXT, 10).pack(side='right')

    def go(self):
        root = self.path.get()
        if not os.path.isdir(root):
            mb.showwarning('GOO', 'المكان ده مش موجود.')
            return
        self.begin()
        self.tv.delete(*self.tv.get_children())

        def done(r):
            self.end()
            if r is None:
                self.status.config(text='حصلت مشكلة', fg=BAD)
                return
            rows, tot = r
            for sz, nm, isd in rows:
                self.tv.insert('', 'end', values=('%d%%' % (100 * sz / tot if tot else 0), C.fmt_size(sz), ('[فولدر] ' if isd else '') + nm))
            self.status.config(text='الإجمالي %s  ·  %d عنصر' % (C.fmt_size(tot), len(rows)) + ('  (اتوقف قبل ما يخلص)' if self.cancel else ''), fg=OK)
        self.bg_task(lambda: C.folder_sizes(root, lambda: self.cancel, self.prog), done)

    def opn(self):
        s = self.tv.selection()
        if s:
            nm = self.tv.item(s[0], 'values')[2].replace('[فولدر] ', '')
            try:
                os.startfile(os.path.join(self.path.get(), nm))
            except Exception:
                pass


class DupPage(ScanPage):
    title = 'ملفات مكررة'
    sub = 'بيدوّر على ملفات متطابقة بالبايت (الحجم ثم البصمة) عشان تمسح النسخ الزيادة. بتختار وتأكد، ومينفعش تمسح كل نسخ الملف.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.init_scan(C.user_downloads())
        r2 = tk.Frame(self.body, bg=BG)
        r2.pack(anchor='e')
        self.mn = tk.StringVar(value='1')
        spin(r2, self.mn, 0, 1000, 5).pack(side='right', padx=6)
        lbl(r2, 'الحد الأدنى لحجم الملف (MB):', 10, SUB, bg=BG).pack(side='right')
        w, self.tv = mk_tree(self.body, ('g', 'size', 'path'), ('مجموعة', 'الحجم', 'المسار'), (70, 90, 520), 10)
        w.pack(fill='both', expand=True)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=(8, 0))
        Btn(b, 'حذف المحدد', self.delete, BAD, size=10).pack(side='right', padx=(8, 0))
        Btn(b, 'تحديد النسخ الزيادة', self.auto, CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b, 'فتح مكان الملف', self.opn, CARD2, TXT, 10).pack(side='right')

    def go(self):
        root = self.path.get()
        if not os.path.isdir(root):
            mb.showwarning('GOO', 'المكان ده مش موجود.')
            return
        try:
            mn = int(max(0.001, float(C.to_western(self.mn.get()))) * 1048576)
        except Exception:
            mn = 1048576
        self.begin()
        self.tv.delete(*self.tv.get_children())

        def done(groups):
            self.end()
            if groups is None:
                self.status.config(text='حصلت مشكلة', fg=BAD)
                return
            waste = 0
            for i, (s, ps) in enumerate(groups):
                waste += s * (len(ps) - 1)
                for p in ps:
                    self.tv.insert('', 'end', values=(i + 1, C.fmt_size(s), p))
            self.status.config(text=('لقينا %d مجموعة مكررة. المساحة الزيادة %s.' % (len(groups), C.fmt_size(waste))) if groups else 'مفيش ملفات مكررة بالحجم ده.', fg=OK if groups else SUB)
        self.bg_task(lambda: C.find_duplicates(root, mn, lambda: self.cancel, self.prog), done)

    def auto(self):
        seen = set()
        sel = []
        for i in self.tv.get_children():
            g = self.tv.item(i, 'values')[0]
            if g in seen:
                sel.append(i)
            seen.add(g)
        self.tv.selection_set(sel)

    def delete(self):
        sel = self.tv.selection()
        if not sel:
            return
        tot = {}
        pick = {}
        for i in self.tv.get_children():
            g = self.tv.item(i, 'values')[0]
            tot[g] = tot.get(g, 0) + 1
            if i in sel:
                pick[g] = pick.get(g, 0) + 1
        if any(pick.get(g, 0) >= n for g, n in tot.items()):
            mb.showwarning('GOO', 'لازم تسيب نسخة واحدة على الأقل من كل ملف. شيل التحديد عن نسخة من كل مجموعة.')
            return
        if not mb.askyesno('حذف نهائي', 'هتتحذف %d ملف نهائي (مش هتروح السلة). متأكد؟' % len(sel)):
            return
        bad = 0
        for i in list(sel):
            p = self.tv.item(i, 'values')[2]
            try:
                os.remove(p)
                self.tv.delete(i)
            except Exception:
                bad += 1
        if bad:
            mb.showwarning('GOO', 'مقدرناش نحذف %d ملف.' % bad)

    def opn(self):
        s = self.tv.selection()
        if s:
            open_loc(self.tv.item(s[0], 'values')[2])


class EmptyPage(ScanPage):
    title = 'فولدرات فاضية'
    sub = 'بيدوّر على الفولدرات الفاضية خالص (حتى اللي جواها فولدرات فاضية بس) وتمسحها بتأكيد.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.init_scan(C.user_downloads())
        w, self.tv = mk_tree(self.body, ('path',), ('المسار',), (700,), 13)
        w.pack(fill='both', expand=True)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=(8, 0))
        self.del_btn = Btn(b, 'حذف كل الفاضي', self.delete, BAD, size=10)
        self.del_btn.pack(side='right')
        self.del_btn.enable(False)
        self.found = []

    def go(self):
        root = self.path.get()
        if not os.path.isdir(root):
            mb.showwarning('GOO', 'المكان ده مش موجود.')
            return
        self.begin()
        self.tv.delete(*self.tv.get_children())

        def done(r):
            self.end()
            self.found = r or []
            for p in sorted(self.found):
                self.tv.insert('', 'end', values=(p,))
            self.status.config(text=('لقينا %d فولدر فاضي.' % len(self.found)) if self.found else 'مفيش فولدرات فاضية.', fg=OK if self.found else SUB)
            self.del_btn.enable(bool(self.found))
        self.bg_task(lambda: C.find_empty_dirs(root, lambda: self.cancel), done)

    def delete(self):
        if not self.found or not mb.askyesno('تأكيد', 'هتتحذف %d فولدر فاضي. متأكد؟' % len(self.found)):
            return
        ok, bad = C.remove_dirs(self.found)
        self.status.config(text='اتحذف %d فولدر%s.' % (ok, ('، و %d فشل' % bad) if bad else ''), fg=OK)
        self.tv.delete(*self.tv.get_children())
        self.found = []
        self.del_btn.enable(False)


class RenamePage(Page):
    title = 'إعادة تسمية جماعية'
    sub = 'غيّر أسماء ملفات كتير مرة واحدة. الاسم الجديد بيظهر قدامك قبل التنفيذ، وفي زرار تراجع.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'اختيار ملفات', self.pick, ACC, size=10).pack(side='right')
        self.info = lbl(r, 'لسه ماختارتش ملفات.', 10, SUB, bg=BG)
        self.info.pack(side='right', padx=10)
        c = card(self.body)
        c.pack(fill='x', pady=8)
        self.v = dict((k, tk.StringVar()) for k in ('find', 'repl', 'pre', 'suf'))
        self.num = tk.IntVar(value=0)
        self.nstart = tk.StringVar(value='1')
        self.case = tk.StringVar(value='none')
        g = tk.Frame(c, bg=CARD)
        g.pack(fill='x')
        for i, (k, t) in enumerate((('find', 'دوّر على'), ('repl', 'بدّله بـ'), ('pre', 'ضيف قبل الاسم'), ('suf', 'ضيف بعد الاسم'))):
            f = tk.Frame(g, bg=CARD)
            f.grid(row=i // 2, column=1 - i % 2, padx=8, pady=4, sticky='e')
            ent(f, self.v[k], 18).pack(side='left', ipady=3)
            lbl(f, t, 10, SUB).pack(side='left', padx=6)
            self.v[k].trace('w', lambda *a: self.render())
        f = tk.Frame(c, bg=CARD)
        f.pack(anchor='e', pady=(6, 0))
        spin(f, self.nstart, 0, 9999, 5, command=self.render).pack(side='left')
        self.nstart.trace('w', lambda *a: self.render())
        chk(f, 'ترقيم تلقائي من', self.num, command=self.render).pack(side='left', padx=8)
        for t, k in (('حروف كبيرة', 'upper'), ('حروف صغيرة', 'lower'), ('بدون تغيير', 'none')):
            tk.Radiobutton(f, text=t, variable=self.case, value=k, bg=CARD, fg=TXT, selectcolor=CARD2, activebackground=CARD,
                           activeforeground=TXT, font=(FONT, 10), highlightthickness=0, command=self.render).pack(side='left', padx=4)
        w, self.tv = mk_tree(self.body, ('new', 'old'), ('الاسم الجديد', 'الاسم الحالي'), (300, 300), 8)
        w.pack(fill='both', expand=True)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=(8, 0))
        self.undo_btn = Btn(b, 'تراجع عن آخر تسمية', self.undo, CARD2, TXT, 10)
        self.undo_btn.pack(side='right', padx=(8, 0))
        self.apply_btn = Btn(b, 'تنفيذ التسمية', self.apply, OK, size=10)
        self.apply_btn.pack(side='right')
        self.apply_btn.enable(False)
        self.files = []
        self.pairs = []
        self.undo_btn.enable(bool(app.data.get('last_ren')))

    def pick(self):
        fs = fd.askopenfilenames()
        if fs:
            self.set_files(list(fs))

    def set_files(self, fs):
        self.files = [os.path.normpath(f) for f in fs]
        self.info.config(text='%d ملف' % len(self.files), fg=TXT)
        self.render()

    def render(self):
        try:
            n = int(C.to_western(self.nstart.get())) if self.num.get() else None
        except Exception:
            n = 0
        cs = self.case.get()
        self.pairs = C.plan_rename(self.files, self.v['find'].get(), self.v['repl'].get(), self.v['pre'].get(), self.v['suf'].get(),
                                   n, None if cs == 'none' else cs)
        self.tv.delete(*self.tv.get_children())
        ch = 0
        for s, d in self.pairs:
            self.tv.insert('', 'end', values=(os.path.basename(d), os.path.basename(s)))
            ch += (s != d)
        self.apply_btn.enable(ch > 0)

    def apply(self):
        if not mb.askyesno('تأكيد', 'هنغيّر أسماء %d ملف. تقدر تتراجع بعدها. نكمل؟' % sum(1 for s, d in self.pairs if s != d)):
            return
        done, bad = C.apply_rename(self.pairs)
        self.app.data['last_ren'] = [[a, b] for a, b in done]
        self.app.save()
        self.info.config(text='اتغيّر %d ملف%s.' % (len(done), ('، و %d اتخطى (اسم موجود أو غير صالح)' % bad) if bad else ''), fg=OK)
        dm = dict(done)
        self.files = [dm.get(s, s) for s, d in self.pairs]
        self.render()
        self.undo_btn.enable(bool(done))

    def undo(self):
        mv = self.app.data.get('last_ren') or []
        if not mv:
            return
        ok, bad = C.undo_rename([(a, b) for a, b in mv])
        self.app.data['last_ren'] = []
        self.app.save()
        self.info.config(text='اترجع %d ملف%s.' % (ok, ('، و %d مش موجود' % bad) if bad else ''), fg=OK)
        self.undo_btn.enable(False)
        self.files = [a for a, b in mv if os.path.exists(a)]
        self.render()


class HashPage(Page):
    title = 'بصمة الملف (Hash)'
    sub = 'احسب MD5 وSHA-1 وSHA-256 لأي ملف وتأكد إنه مش متعدّل أو إنه مطابق لنسخة تانية.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'اختيار ملف', self.pick, ACC, size=10).pack(side='right')
        self.path = tk.StringVar()
        ent(r, self.path, justify='left').pack(side='right', fill='x', expand=True, ipady=6, padx=8)
        c = card(self.body)
        c.pack(fill='x', pady=10)
        self.out = {}
        for k in ('md5', 'sha1', 'sha256'):
            f = tk.Frame(c, bg=CARD)
            f.pack(fill='x', pady=4)
            v = tk.StringVar()
            e = tk.Entry(f, textvariable=v, font=('Consolas', 10), bg=CARD2, fg=TXT, relief='flat', readonlybackground=CARD2,
                         state='readonly', justify='left')
            e.pack(side='right', fill='x', expand=True, ipady=4)
            lbl(f, k.upper(), 10, SUB, width=8).pack(side='right')
            Btn(f, 'نسخ', lambda v=v: self.app.copy(v.get()), CARD2, TXT, 9, padx=8, pady=3).pack(side='left', padx=(0, 6))
            self.out[k] = v
        self.st = lbl(self.body, '', 10, SUB, bg=BG)
        self.st.pack(anchor='e')
        c2 = card(self.body)
        c2.pack(fill='x', pady=10)
        lbl(c2, 'قارن مع بصمة عندك (الصقها هنا):', 10, SUB).pack(anchor='e')
        self.cmp = tk.StringVar()
        ent(c2, self.cmp, justify='left').pack(fill='x', ipady=5, pady=4)
        self.cmp.trace('w', lambda *a: self.compare())
        self.cres = lbl(c2, '', 12, TXT, True)
        self.cres.pack(anchor='e')

    def pick(self):
        f = fd.askopenfilename()
        if f:
            self.path.set(os.path.normpath(f))
            self.go()

    def go(self):
        p = self.path.get()
        if not os.path.isfile(p):
            self.st.config(text='الملف مش موجود.', fg=BAD)
            return
        self.st.config(text='بنحسب... (الملفات الكبيرة بتاخد وقت)', fg=WARN)
        for v in self.out.values():
            v.set('')

        def done(h):
            if not h:
                self.st.config(text='معرفناش نقرا الملف.', fg=BAD)
                return
            for k, v in h.items():
                self.out[k].set(v)
            self.st.config(text='تمام. الحجم %s' % C.fmt_size(os.path.getsize(p)), fg=OK)
            self.compare()
        self.bg_task(lambda: C.file_hash(p), done)

    def compare(self):
        c = self.cmp.get().strip().lower().replace(' ', '')
        if not c:
            self.cres.config(text='')
            return
        if not self.out['md5'].get():
            self.cres.config(text='اختار ملف الأول.', fg=SUB)
            return
        hit = [k for k, v in self.out.items() if v.get() == c]
        self.cres.config(text=('مطابق (%s)' % hit[0].upper()) if hit else 'مش مطابق', fg=OK if hit else BAD)


class PassPage(Page):
    title = 'مولد كلمات السر'
    sub = 'كلمات سر عشوائية قوية بتتولد على جهازك بس. مبتتحفظش في أي مكان.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        self.out = tk.StringVar()
        e = tk.Entry(c, textvariable=self.out, font=('Consolas', 18, 'bold'), bg=CARD2, fg=OK, relief='flat', readonlybackground=CARD2,
                     state='readonly', justify='center')
        e.pack(fill='x', ipady=10)
        self.str = lbl(c, '', 10, SUB)
        self.str.pack(anchor='e', pady=(8, 0))
        o = card(self.body)
        o.pack(fill='x', pady=10)
        f = tk.Frame(o, bg=CARD)
        f.pack(anchor='e')
        self.n = tk.StringVar(value='16')
        spin(f, self.n, 4, 64, 5, command=self.gen).pack(side='left')
        lbl(f, 'الطول', 10, SUB).pack(side='left', padx=8)
        self.opt = dict((k, tk.IntVar(value=1)) for k in ('lower', 'upper', 'digits', 'symbols'))
        for k, t in (('symbols', 'رموز'), ('digits', 'أرقام'), ('upper', 'حروف كبيرة'), ('lower', 'حروف صغيرة')):
            chk(f, t, self.opt[k], command=self.gen).pack(side='left', padx=6)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e')
        Btn(b, 'نسخ', lambda: self.app.copy(self.out.get()), CARD2, TXT, 11).pack(side='right', padx=(8, 0))
        Btn(b, 'توليد جديدة', self.gen, ACC, size=12).pack(side='right')
        self.gen()

    def gen(self):
        try:
            n = int(C.to_western(self.n.get()))
        except Exception:
            n = 16
        n = max(4, min(64, n))
        pw, bits = C.gen_password(n, **dict((k, bool(v.get())) for k, v in self.opt.items()))
        self.out.set(pw)
        lvl = ('ضعيفة', BAD) if bits < 45 else ('متوسطة', WARN) if bits < 70 else ('قوية', OK) if bits < 110 else ('قوية جدا', OK)
        self.str.config(text='القوة: %s  (حوالي %d بت)' % (lvl[0], bits), fg=lvl[1])


class ShutPage(Page):
    title = 'إيقاف الجهاز بموعد'
    sub = 'اطفي الجهاز أو اعمله ريستارت بعد وقت معين، وتقدر تلغي قبل الموعد.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        f = tk.Frame(c, bg=CARD)
        f.pack(anchor='e')
        self.act = tk.StringVar(value='off')
        for t, k in (('ريستارت', 'restart'), ('إطفاء', 'off')):
            tk.Radiobutton(f, text=t, variable=self.act, value=k, bg=CARD, fg=TXT, selectcolor=CARD2, activebackground=CARD,
                           activeforeground=TXT, font=(FONT, 12), highlightthickness=0).pack(side='left', padx=10)
        f2 = tk.Frame(c, bg=CARD)
        f2.pack(anchor='e', pady=12)
        self.mins = tk.StringVar(value='30')
        spin(f2, self.mins, 1, 600, 6).pack(side='left')
        lbl(f2, 'بعد كام دقيقة:', 11, SUB).pack(side='left', padx=8)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=12)
        Btn(b, 'إلغاء الجدولة', self.abort, CARD2, TXT, 11).pack(side='right', padx=(8, 0))
        Btn(b, 'ابدأ العد', self.start, BAD, size=12).pack(side='right')
        self.st = lbl(self.body, '', 12, TXT, True, bg=BG)
        self.st.pack(anchor='e')
        lbl(self.body, 'بيستخدم أمر shutdown بتاع ويندوز نفسه. احفظ شغلك قبل الموعد، والإلغاء بيشتغل لحد آخر لحظة.', 9, SUB, bg=BG, wraplength=700, justify='right').pack(anchor='e', pady=8)

    def start(self):
        try:
            m = int(C.to_western(self.mins.get()))
        except Exception:
            m = 30
        m = max(1, min(600, m))
        if not mb.askyesno('تأكيد', 'الجهاز هيتـ%s بعد %d دقيقة. تكمل؟' % ('عمله ريستارت' if self.act.get() == 'restart' else 'طفي', m)):
            return
        C.shutdown_abort()
        r = C.shutdown_schedule(self.act.get(), m * 60)
        if r == 0:
            at = datetime.datetime.now() + datetime.timedelta(minutes=m)
            self.st.config(text='مجدول الساعة %s' % at.strftime('%H:%M'), fg=WARN)
        else:
            self.st.config(text='مقدرناش نجدول (كود %s). جرب كمسؤول.' % r, fg=BAD)

    def abort(self):
        r = C.shutdown_abort()
        self.st.config(text='اتلغت الجدولة.' if r == 0 else 'مفيش جدولة شغالة.', fg=OK if r == 0 else SUB)


class TasksPage(Page):
    title = 'المهام'
    sub = 'قايمة مهام بسيطة بتتحفظ. دوس مرتين على مهمة عشان تعلّم عليها إنها خلصت.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'إضافة', self.add, ACC, size=10).pack(side='left')
        self.v = tk.StringVar()
        e = ent(r, self.v)
        e.pack(side='right', fill='x', expand=True, ipady=6, padx=(10, 0))
        e.bind('<Return>', lambda ev: self.add())
        w, self.tv = mk_tree(self.body, ('s', 't'), ('الحالة', 'المهمة'), (80, 600), 12, ['center', 'e'])
        w.pack(fill='both', expand=True, pady=8)
        self.tv.bind('<Double-1>', lambda e: self.toggle())
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e')
        Btn(b, 'مسح المنتهي', self.clear, CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b, 'حذف المحدد', self.dele, BAD, size=10).pack(side='right', padx=(8, 0))
        Btn(b, 'خلصت / رجّع', self.toggle, OK, size=10).pack(side='right')
        self.cnt = lbl(self.body, '', 10, SUB, bg=BG)
        self.cnt.pack(anchor='e', pady=(6, 0))
        self.items = app.data.setdefault('tasks', [])
        self.fill()

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        for i, t in enumerate(self.items):
            self.tv.insert('', 'end', iid=str(i), values=('تم' if t['d'] else '', t['t']))
        d = sum(1 for t in self.items if t['d'])
        self.cnt.config(text='%d مهمة  ·  خلص %d' % (len(self.items), d))

    def add(self):
        t = self.v.get().strip()
        if t:
            self.items.append({'t': t, 'd': False})
            self.v.set('')
            self.app.save()
            self.fill()

    def toggle(self):
        for s in self.tv.selection():
            self.items[int(s)]['d'] = not self.items[int(s)]['d']
        self.app.save()
        self.fill()

    def dele(self):
        sel = set(int(s) for s in self.tv.selection())
        self.items[:] = [t for i, t in enumerate(self.items) if i not in sel]
        self.app.save()
        self.fill()

    def clear(self):
        self.items[:] = [t for t in self.items if not t['d']]
        self.app.save()
        self.fill()


def fmt_sw(t):
    t = max(0.0, t)
    h, r = divmod(int(t), 3600)
    m, s = divmod(r, 60)
    tenth = int((t - int(t)) * 10)
    return ('%d:%02d:%02d.%d' % (h, m, s, tenth)) if h else ('%02d:%02d.%d' % (m, s, tenth))


class StopPage(Page):
    title = 'ساعة إيقاف وعد تنازلي'
    sub = 'ساعة إيقاف بلفّات، وعد تنازلي بصوت في الآخر.'

    def __init__(self, app):
        Page.__init__(self, app)
        row = tk.Frame(self.body, bg=BG)
        row.pack(fill='both', expand=True)
        a = card(row)
        a.pack(side='right', fill='both', expand=True, padx=(10, 0))
        lbl(a, 'ساعة الإيقاف', 12, TXT, True).pack(anchor='e')
        self.sw = lbl(a, '00:00.0', 34, ACC2, True)
        self.sw.pack(pady=10)
        bf = tk.Frame(a, bg=CARD)
        bf.pack()
        self.lap_b = Btn(bf, 'لفّة', self.lap, CARD2, TXT, 10)
        self.lap_b.pack(side='left', padx=3)
        Btn(bf, 'تصفير', self.sw_reset, CARD2, TXT, 10).pack(side='left', padx=3)
        self.sw_b = Btn(bf, 'ابدأ', self.sw_toggle, ACC, size=11)
        self.sw_b.pack(side='left', padx=3)
        self.laps = tk.Listbox(a, height=7, bg=CARD2, fg=TXT, font=(FONT, 10), relief='flat', highlightthickness=0, justify='center')
        self.laps.pack(fill='x', pady=(10, 0))
        b = card(row)
        b.pack(side='right', fill='both', expand=True)
        lbl(b, 'العد التنازلي', 12, TXT, True).pack(anchor='e')
        self.cd = lbl(b, '05:00', 34, OK, True)
        self.cd.pack(pady=10)
        f = tk.Frame(b, bg=CARD)
        f.pack()
        self.cm = tk.StringVar(value='5')
        self.cs = tk.StringVar(value='0')
        spin(f, self.cs, 0, 59, 4).pack(side='left')
        lbl(f, 'ث', 10, SUB).pack(side='left', padx=(2, 10))
        spin(f, self.cm, 0, 999, 5).pack(side='left')
        lbl(f, 'د', 10, SUB).pack(side='left', padx=2)
        bf2 = tk.Frame(b, bg=CARD)
        bf2.pack(pady=10)
        Btn(bf2, 'تصفير', self.cd_reset, CARD2, TXT, 10).pack(side='left', padx=3)
        self.cd_b = Btn(bf2, 'ابدأ', self.cd_toggle, ACC, size=11)
        self.cd_b.pack(side='left', padx=3)
        self.msg = lbl(b, '', 11, WARN, True)
        self.msg.pack()
        self.sw_run = False
        self.sw_acc = 0.0
        self.sw_t0 = 0.0
        self.sw_last = 0.0
        self.cd_run = False
        self.cd_left = 300.0
        self.cd_end = 0.0

    def sw_now(self):
        return self.sw_acc + ((time.time() - self.sw_t0) if self.sw_run else 0)

    def sw_toggle(self):
        if self.sw_run:
            self.sw_acc += time.time() - self.sw_t0
            self.sw_run = False
            self.sw_b.config(text='كمّل')
        else:
            self.sw_t0 = time.time()
            self.sw_run = True
            self.sw_b.config(text='إيقاف')
            self.sw_tick()

    def sw_tick(self):
        if self.sw_run:
            self.sw.config(text=fmt_sw(self.sw_now()))
            self.after(50, self.sw_tick)

    def lap(self):
        t = self.sw_now()
        if t > 0:
            self.laps.insert(0, 'لفّة %d:   %s     (+%s)' % (self.laps.size() + 1, fmt_sw(t), fmt_sw(t - self.sw_last)))
            self.sw_last = t

    def sw_reset(self):
        self.sw_run = False
        self.sw_acc = self.sw_last = 0.0
        self.sw.config(text='00:00.0')
        self.sw_b.config(text='ابدأ')
        self.laps.delete(0, 'end')

    def cd_set(self):
        try:
            return int(C.to_western(self.cm.get())) * 60 + int(C.to_western(self.cs.get()))
        except Exception:
            return 300

    def cd_show(self, t):
        t = max(0, int(round(t)))
        self.cd.config(text=('%02d:%02d' % divmod(t, 60)) if t < 3600 else '%d:%02d:%02d' % (t // 3600, t % 3600 // 60, t % 60))

    def cd_toggle(self):
        if self.cd_run:
            self.cd_left = max(0, self.cd_end - time.time())
            self.cd_run = False
            self.cd_b.config(text='كمّل')
        else:
            if self.cd_b.cget('text') == 'ابدأ':
                self.cd_left = float(self.cd_set())
            if self.cd_left <= 0:
                return
            self.msg.config(text='')
            self.cd_end = time.time() + self.cd_left
            self.cd_run = True
            self.cd_b.config(text='إيقاف مؤقت')
            self.cd_tick()

    def cd_tick(self):
        if not self.cd_run:
            return
        left = self.cd_end - time.time()
        self.cd_show(left)
        if left <= 0:
            self.cd_run = False
            self.cd_b.config(text='ابدأ')
            self.msg.config(text='خلص الوقت!')
            beep('work')
            self.app.root.bell()
            return
        self.after(200, self.cd_tick)

    def cd_reset(self):
        self.cd_run = False
        self.cd_left = float(self.cd_set())
        self.cd_show(self.cd_left)
        self.cd_b.config(text='ابدأ')
        self.msg.config(text='')


class CalcPage(Page):
    title = 'الآلة الحاسبة'
    sub = 'اكتب العملية واضغط Enter. بتفهم الأرقام العربي والإنجليزي، والأقواس، والنسبة %، والأُس ^، وsqrt وsin وcos وtan وlog وln وpi.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        self.v = tk.StringVar()
        e = tk.Entry(c, textvariable=self.v, font=('Consolas', 18), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', justify='left')
        e.pack(fill='x', ipady=8)
        e.bind('<Return>', lambda ev: self.eq())
        self.e = e
        self.res = lbl(c, '= 0', 24, OK, True)
        self.res.pack(anchor='e', pady=(8, 0))
        pad = tk.Frame(self.body, bg=BG)
        pad.pack(pady=10)
        keys = ['7', '8', '9', '÷', '(', '4', '5', '6', '×', ')', '1', '2', '3', '-', '^', '0', '.', '%', '+', 'sqrt(']
        for i, k in enumerate(keys):
            Btn(pad, k, lambda k=k: self.ins(k), CARD2, TXT, 12, padx=14, pady=8, width=3).grid(row=i // 5, column=i % 5, padx=3, pady=3)
        b = tk.Frame(self.body, bg=BG)
        b.pack()
        Btn(b, 'مسح الكل', self.clr, CARD2, TXT, 10).pack(side='left', padx=4)
        Btn(b, 'حذف حرف', self.back, CARD2, TXT, 10).pack(side='left', padx=4)
        Btn(b, 'نسخ النتيجة', lambda: self.app.copy(self.last), CARD2, TXT, 10).pack(side='left', padx=4)
        Btn(b, '=', self.eq, ACC, size=12, padx=30).pack(side='left', padx=4)
        self.hist = tk.Listbox(self.body, height=4, bg=CARD, fg=SUB, font=('Consolas', 10), relief='flat', highlightthickness=0)
        self.hist.pack(fill='x', pady=(10, 0))
        self.last = '0'
        self.v.trace('w', lambda *a: self.live())

    def ins(self, k):
        self.e.insert('end', k)
        self.e.focus_set()

    def clr(self):
        self.v.set('')

    def back(self):
        self.v.set(self.v.get()[:-1])

    def live(self):
        try:
            self.res.config(text='= ' + C.fmt_num(C.calc_eval(self.v.get())), fg=OK)
        except Exception:
            self.res.config(text='= ...' if self.v.get().strip() else '= 0', fg=SUB)

    def eq(self):
        try:
            r = C.fmt_num(C.calc_eval(self.v.get()))
        except ZeroDivisionError:
            self.res.config(text='مينفعش القسمة على صفر', fg=BAD)
            return
        except Exception:
            self.res.config(text='العملية مش صحيحة', fg=BAD)
            return
        self.hist.insert(0, '%s = %s' % (self.v.get(), r))
        self.last = r
        self.v.set(r)
        self.e.icursor('end')


class UnitsPage(Page):
    title = 'محوّل الوحدات'
    sub = 'طول ووزن وحجم بيانات ووقت وسرعة ومساحة وحرارة. النتيجة بتتحدث وإنت بتكتب.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        self.cat = tk.StringVar(value='الطول')
        f0 = tk.Frame(c, bg=CARD)
        f0.pack(anchor='e')
        cb = combo(f0, list(C.UNITS.keys()), self.cat, 16)
        cb.pack(side='left')
        lbl(f0, 'النوع', 10, SUB).pack(side='left', padx=8)
        cb.bind('<<ComboboxSelected>>', lambda e: self.reset_units())
        f1 = tk.Frame(c, bg=CARD)
        f1.pack(anchor='e', pady=12)
        self.fr = tk.StringVar()
        self.to = tk.StringVar()
        self.val = tk.StringVar(value='1')
        self.fc = combo(f1, [], self.to, 16)
        self.fc.pack(side='left')
        lbl(f1, 'إلى', 10, SUB).pack(side='left', padx=8)
        self.tc = combo(f1, [], self.fr, 16)
        self.tc.pack(side='left')
        ent(f1, self.val, 12, justify='center').pack(side='left', padx=8, ipady=3)
        lbl(f1, 'من', 10, SUB).pack(side='left')
        self.out = lbl(c, '', 22, OK, True)
        self.out.pack(anchor='e', pady=(6, 0))
        for v in (self.val, self.fr, self.to):
            v.trace('w', lambda *a: self.calc())
        self.reset_units()

    def reset_units(self):
        names = [n for n, _f in C.UNITS[self.cat.get()]]
        self.tc.config(values=names)
        self.fc.config(values=names)
        self.fr.set(names[0])
        self.to.set(names[2] if self.cat.get() == 'الطول' else names[min(1, len(names) - 1)])
        self.calc()

    def calc(self):
        try:
            v = float(C.to_western(self.val.get()).replace(',', '.'))
            r = C.convert(self.cat.get(), self.fr.get(), self.to.get(), v)
            self.out.config(text='%s  =  %s' % (self.val.get(), C.fmt_num(float('%.10g' % r))), fg=OK)
        except Exception:
            self.out.config(text='اكتب رقم صحيح', fg=SUB)


class TextPage(Page):
    title = 'أدوات النصوص'
    sub = 'عدّاد كلمات وحروف، وتحويل الأرقام، وحذف التشكيل، وحذف الأسطر المكررة، وترتيب الأسطر.'

    def __init__(self, app):
        Page.__init__(self, app)
        w = tk.Frame(self.body, bg=CARD)
        w.pack(fill='both', expand=True)
        self.t = tk.Text(w, font=(FONT, 12), bg=CARD, fg=TXT, insertbackground=TXT, relief='flat', wrap='word', padx=10, pady=8, undo=True, height=8)
        sb = ttk.Scrollbar(w, orient='vertical', command=self.t.yview, style='G.Vertical.TScrollbar')
        self.t.configure(yscrollcommand=sb.set)
        sb.pack(side='left', fill='y')
        self.t.pack(side='right', fill='both', expand=True)
        self.t.bind('<<Modified>>', self.mod)
        self.st = lbl(self.body, '', 10, SUB, bg=BG)
        self.st.pack(anchor='e', pady=6)
        fr = tk.Frame(self.body, bg=BG)
        fr.pack(anchor='e')
        ops = (('أرقام عربية ← إنجليزية', C.to_western), ('أرقام إنجليزية ← عربية', C.to_hindi),
               ('حذف التشكيل', C.strip_tashkeel), ('حذف الأسطر المكررة', C.dedupe_lines),
               ('ترتيب الأسطر', lambda s: '\n'.join(sorted(s.split('\n'), key=lambda x: x.strip().lower()))),
               ('حروف إنجليزية كبيرة', str.upper), ('حروف إنجليزية صغيرة', str.lower))
        for i, (t, fn) in enumerate(ops):
            Btn(fr, t, lambda fn=fn: self.apply(fn), CARD2, TXT, 9, padx=8, pady=5).grid(row=i // 4, column=3 - i % 4, padx=3, pady=3)
        fr2 = tk.Frame(self.body, bg=BG)
        fr2.pack(anchor='e', pady=(6, 0))
        Btn(fr2, 'مسح', lambda: self.t.delete('1.0', 'end'), CARD2, TXT, 9).pack(side='right', padx=3)
        Btn(fr2, 'نسخ الكل', lambda: self.app.copy(self.t.get('1.0', 'end-1c')), ACC, size=9).pack(side='right', padx=3)
        self.stats()

    def mod(self, e=None):
        if not self.t.edit_modified():
            return
        self.t.edit_modified(False)
        self.stats()

    def stats(self):
        s = C.text_stats(self.t.get('1.0', 'end-1c'))
        self.st.config(text='%d كلمة  ·  %d حرف (%d بدون مسافات)  ·  %d سطر  ·  قراءة حوالي %.1f دقيقة' % (s['words'], s['chars'], s['nospace'], s['lines'], s['minutes']))

    def apply(self, fn):
        s = self.t.get('1.0', 'end-1c')
        self.t.delete('1.0', 'end')
        self.t.insert('1.0', fn(s))
        self.stats()


class DatePage(Page):
    title = 'حاسبة التاريخ'
    sub = 'الفرق بين تاريخين، العمر بالظبط، وإضافة أو طرح أيام. اكتب التاريخ كده: 28/11/2026.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        f = tk.Frame(c, bg=CARD)
        f.pack(anchor='e')
        self.a = tk.StringVar(value='')
        self.b = tk.StringVar(value=datetime.date.today().strftime('%d/%m/%Y'))
        ent(f, self.b, 14, justify='center').pack(side='left', ipady=4)
        lbl(f, 'إلى تاريخ', 10, SUB).pack(side='left', padx=8)
        ent(f, self.a, 14, justify='center').pack(side='left', ipady=4)
        lbl(f, 'من تاريخ (أو تاريخ الميلاد)', 10, SUB).pack(side='left', padx=8)
        self.r1 = lbl(c, 'اكتب التاريخ الأول.', 12, TXT, justify='right', wraplength=700)
        self.r1.pack(anchor='e', pady=(10, 0))
        c2 = card(self.body)
        c2.pack(fill='x', pady=10)
        f2 = tk.Frame(c2, bg=CARD)
        f2.pack(anchor='e')
        self.d0 = tk.StringVar(value=datetime.date.today().strftime('%d/%m/%Y'))
        self.n = tk.StringVar(value='30')
        ent(f2, self.n, 8, justify='center').pack(side='left', ipady=4)
        lbl(f2, 'يوم (سالب للطرح)  +', 10, SUB).pack(side='left', padx=8)
        ent(f2, self.d0, 14, justify='center').pack(side='left', ipady=4)
        lbl(f2, 'ابدأ من', 10, SUB).pack(side='left', padx=8)
        self.r2 = lbl(c2, '', 12, TXT, justify='right')
        self.r2.pack(anchor='e', pady=(10, 0))
        for v in (self.a, self.b):
            v.trace('w', lambda *x: self.calc1())
        for v in (self.d0, self.n):
            v.trace('w', lambda *x: self.calc2())
        self.calc2()

    def calc1(self):
        try:
            a = C.parse_date(self.a.get())
            b = C.parse_date(self.b.get())
        except Exception:
            self.r1.config(text='اكتب التواريخ بشكل صحيح (يوم/شهر/سنة).', fg=SUB)
            return
        y, m, d = C.ymd_diff(a, b)
        days = abs((b - a).days)
        self.r1.config(text='الفرق: %d سنة و %d شهر و %d يوم\nإجمالي الأيام: %d  ·  الأسابيع: %.1f  ·  الساعات: %d\nيوم %s و يوم %s' % (
            y, m, d, days, days / 7.0, days * 24, C.AR_DAYS[a.weekday()], C.AR_DAYS[b.weekday()]), fg=OK)

    def calc2(self):
        try:
            d = C.parse_date(self.d0.get())
            r = d + datetime.timedelta(days=int(C.to_western(self.n.get())))
            self.r2.config(text='النتيجة: %s  (يوم %s)' % (r.strftime('%d/%m/%Y'), C.AR_DAYS[r.weekday()]), fg=OK)
        except Exception:
            self.r2.config(text='...', fg=SUB)


class SysPage(Page):
    title = 'معلومات الجهاز'
    sub = 'مواصفات وحالة جهازك الحقيقية. تقدر تنسخها كلها.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.c = card(self.body)
        self.c.pack(fill='x')
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=10)
        Btn(b, 'تحديث', self.fill, CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b, 'نسخ الكل', self.copy_all, ACC, size=10).pack(side='right')
        self.rows = []

    def on_show(self):
        self.fill()

    def fill(self):
        for w in self.c.winfo_children():
            w.destroy()
        self.rows = C.sysinfo((self.root.winfo_screenwidth(), self.root.winfo_screenheight()))
        for k, v in self.rows:
            f = tk.Frame(self.c, bg=CARD)
            f.pack(fill='x', pady=3)
            lbl(f, v, 10, TXT, justify='left', wraplength=520).pack(side='left')
            lbl(f, k, 10, SUB).pack(side='right')

    def copy_all(self):
        self.app.copy('\n'.join('%s: %s' % r for r in self.rows))


class ZipPage(Page):
    title = 'ضغط وفك ZIP'
    sub = 'اضغط فولدر أو ملف في ZIP، أو فك أي ZIP لمكان جنب الملف. شغال أوفلاين.'

    def __init__(self, app):
        Page.__init__(self, app)
        a = card(self.body)
        a.pack(fill='x')
        lbl(a, 'ضغط', 12, TXT, True).pack(anchor='e')
        r = tk.Frame(a, bg=CARD)
        r.pack(fill='x', pady=6)
        Btn(r, 'ملف', lambda: self.pk(False), CARD2, TXT, 10).pack(side='right', padx=(6, 0))
        Btn(r, 'فولدر', lambda: self.pk(True), CARD2, TXT, 10).pack(side='right')
        self.src = tk.StringVar()
        ent(r, self.src, justify='left').pack(side='right', fill='x', expand=True, ipady=5, padx=8)
        self.zb = Btn(a, 'اضغط', self.zip, ACC, size=11)
        self.zb.pack(anchor='e')
        b = card(self.body)
        b.pack(fill='x', pady=10)
        lbl(b, 'فك الضغط', 12, TXT, True).pack(anchor='e')
        r2 = tk.Frame(b, bg=CARD)
        r2.pack(fill='x', pady=6)
        Btn(r2, 'اختيار ZIP', self.pz, CARD2, TXT, 10).pack(side='right')
        self.zp = tk.StringVar()
        ent(r2, self.zp, justify='left').pack(side='right', fill='x', expand=True, ipady=5, padx=8)
        self.ub = Btn(b, 'فك الضغط (جنب الملف)', self.unzip, ACC, size=11)
        self.ub.pack(anchor='e')
        self.st = lbl(self.body, '', 11, SUB, bg=BG, justify='right', wraplength=700)
        self.st.pack(anchor='e')

    def pk(self, folder):
        p = fd.askdirectory() if folder else fd.askopenfilename()
        if p:
            self.src.set(os.path.normpath(p))

    def pz(self):
        p = fd.askopenfilename(filetypes=[('ZIP', '*.zip'), ('كل الملفات', '*.*')])
        if p:
            self.zp.set(os.path.normpath(p))

    def zip(self):
        s = self.src.get()
        if not os.path.exists(s):
            self.st.config(text='اختار ملف أو فولدر الأول.', fg=BAD)
            return
        base = os.path.splitext(s)[0] if os.path.isfile(s) else s.rstrip('\\/')
        dst = base + '.zip'
        i = 2
        while os.path.exists(dst):
            dst = '%s (%d).zip' % (base, i)
            i += 1
        self.zb.enable(False)
        self.st.config(text='بنضغط...', fg=WARN)

        def done(r):
            self.zb.enable(True)
            if r is None:
                self.st.config(text='حصلت مشكلة في الضغط.', fg=BAD)
                return
            self.st.config(text='اتضغط %d ملف (%s) في:\n%s  (%s)' % (r[0], C.fmt_size(r[1]), dst, C.fmt_size(os.path.getsize(dst))), fg=OK)
        self.bg_task(lambda: C.zip_folder(s, dst), done)

    def unzip(self):
        z = self.zp.get()
        if not os.path.isfile(z):
            self.st.config(text='اختار ملف ZIP الأول.', fg=BAD)
            return
        dest = os.path.splitext(z)[0]
        if os.path.exists(dest):
            i = 2
            while os.path.exists('%s (%d)' % (dest, i)):
                i += 1
            dest = '%s (%d)' % (dest, i)
        self.ub.enable(False)
        self.st.config(text='بنفك...', fg=WARN)

        def done(r):
            self.ub.enable(True)
            if r is None:
                self.st.config(text='الملف ده مش ZIP سليم.', fg=BAD)
                return
            self.st.config(text='اتفك %d ملف في:\n%s%s' % (r[0], dest, ('  (اتخطى %d)' % r[1]) if r[1] else ''), fg=OK)
        self.bg_task(lambda: C.unzip_to(z, dest), done)


class SvcPage(Page):
    title = 'خدمات ويندوز'
    sub = 'عرض كل الخدمات وحالتها ونوع تشغيلها. للعرض بس عشان تعرف إيه اللي شغال، والتعديل من أداة ويندوز نفسها.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'تحديث', self.load, ACC, size=10).pack(side='left')
        Btn(r, 'فتح services.msc', self.msc, CARD2, TXT, 10).pack(side='left', padx=8)
        self.q = tk.StringVar()
        self.only = tk.IntVar(value=0)
        chk(r, 'الشغالة بس', self.only, bg=BG, command=self.fill).pack(side='left', padx=8)
        ent(r, self.q, 24).pack(side='right', ipady=4)
        lbl(r, 'بحث:', 10, SUB, bg=BG).pack(side='right', padx=6)
        self.q.trace('w', lambda *a: self.fill())
        w, self.tv = mk_tree(self.body, ('st', 'start', 'disp', 'name'), ('الحالة', 'التشغيل', 'الاسم المعروض', 'اسم الخدمة'), (80, 80, 330, 190), 14, ['center', 'center', 'e', 'e'])
        w.pack(fill='both', expand=True, pady=8)
        self.info = lbl(self.body, '', 10, SUB, bg=BG)
        self.info.pack(anchor='e')
        self.svcs = []
        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.load()

    def msc(self):
        try:
            os.startfile('services.msc')
        except Exception:
            pass

    def load(self):
        self.info.config(text='بنقرا الخدمات...', fg=WARN)

        def done(r):
            self.loaded = True
            self.svcs = r or []
            self.fill()
        self.bg_task(C.list_services, done)

    def fill(self):
        q = self.q.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        stn = {'running': 'شغال', 'stopped': 'واقف', 'other': '...'}
        sn = {'auto': 'تلقائي', 'manual': 'يدوي', 'disabled': 'معطل', 'boot': 'إقلاع', 'system': 'نظام', 'other': '-'}
        n = 0
        for name, disp, st, start in self.svcs:
            if self.only.get() and st != 'running':
                continue
            if q and q not in name.lower() and q not in disp.lower():
                continue
            self.tv.insert('', 'end', values=(stn[st], sn[start], disp, name))
            n += 1
        run = sum(1 for s in self.svcs if s[2] == 'running')
        self.info.config(text='%d خدمة معروضة من %d  ·  الشغال منهم %d' % (n, len(self.svcs), run), fg=SUB)


class ClipPage(Page):
    title = 'سجل الحافظة'
    sub = 'بيسجل النصوص اللي بتنسخها (Ctrl+C) عشان ترجع لأي واحد. النص بس، وطول ما البرنامج مفتوح، ومبيتحفظش على الهارد.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.lb = tk.Listbox(self.body, bg=CARD, fg=TXT, font=(FONT, 11), relief='flat', highlightthickness=0, selectbackground=ACC,
                             activestyle='none')
        self.lb.pack(fill='both', expand=True)
        self.lb.bind('<Double-1>', lambda e: self.back())
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=8)
        Btn(b, 'مسح السجل', self.clear, CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b, 'حذف المحدد', self.dele, CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b, 'نسخ المحدد تاني', self.back, ACC, size=10).pack(side='right')
        self.info = lbl(self.body, 'دوس مرتين على أي عنصر عشان ينسخ تاني.', 10, SUB, bg=BG)
        self.info.pack(anchor='e')
        self.items = []
        self.last = None
        self.watch()

    def watch(self):
        try:
            t = self.root.clipboard_get()
        except Exception:
            t = None
        if t and t != self.last:
            self.last = t
            if t in self.items:
                self.items.remove(t)
            self.items.insert(0, t)
            del self.items[40:]
            self.fill()
        self.after(1000, self.watch)

    def fill(self):
        self.lb.delete(0, 'end')
        for t in self.items:
            self.lb.insert('end', ' '.join(t.split())[:110])

    def back(self):
        s = self.lb.curselection()
        if s:
            t = self.items[s[0]]
            self.last = t
            self.root.clipboard_clear()
            self.root.clipboard_append(t)
            self.info.config(text='اتنسخ تاني.', fg=OK)

    def dele(self):
        for i in reversed(self.lb.curselection()):
            del self.items[i]
        self.fill()

    def clear(self):
        self.items = []
        self.fill()


class SearchPage(ScanPage):
    title = 'بحث عن ملفات'
    sub = 'دوّر بالاسم أو النوع أو الحجم أو آخر تعديل جوه فولدر أو قرص.'

    def __init__(self, app):
        Page.__init__(self, app)
        drs = C.fixed_drives()
        self.init_scan(drs[0][0] if drs else C.user_downloads(), 'بحث')
        f = tk.Frame(self.body, bg=BG)
        f.pack(anchor='e')
        self.nm = tk.StringVar()
        self.ex = tk.StringVar()
        self.sz = tk.StringVar(value='0')
        self.dy = tk.StringVar(value='0')
        for var, t, w_ in ((self.dy, 'آخر تعديل خلال (يوم، 0 = أي وقت)', 5), (self.sz, 'أصغر حجم MB', 5), (self.ex, 'النوع (مثال: pdf,jpg)', 14), (self.nm, 'جزء من الاسم', 16)):
            ent(f, var, w_, justify='center').pack(side='left', ipady=3, padx=(0, 4))
            lbl(f, t, 9, SUB, bg=BG).pack(side='left', padx=(0, 10))
        w, self.tv = mk_tree(self.body, ('size', 'date', 'path'), ('الحجم', 'آخر تعديل', 'المسار'), (90, 130, 460), 10)
        w.pack(fill='both', expand=True, pady=(6, 0))
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e', pady=(8, 0))
        Btn(b, 'فتح مكان الملف', self.opn, CARD2, TXT, 10).pack(side='right')

    def go(self):
        root = self.path.get()
        if not os.path.isdir(root):
            mb.showwarning('GOO', 'المكان ده مش موجود.')
            return
        try:
            mn = int(float(C.to_western(self.sz.get())) * 1048576)
            dy = int(float(C.to_western(self.dy.get())))
        except Exception:
            mn = dy = 0
        nm, ex = self.nm.get(), self.ex.get()
        self.begin()
        self.tv.delete(*self.tv.get_children())

        def done(r):
            self.end()
            if r is None:
                self.status.config(text='حصلت مشكلة', fg=BAD)
                return
            res, n = r
            for sz, mt, p in res:
                self.tv.insert('', 'end', values=(C.fmt_size(sz), time.strftime('%Y-%m-%d %H:%M', time.localtime(mt)), p))
            self.status.config(text='لقينا %d ملف من %d اتفحص%s.' % (len(res), n, ' (أول 500 بس)' if len(res) >= 500 else ''), fg=OK if res else SUB)
        self.bg_task(lambda: C.search_files(root, nm, ex, mn, dy, lambda: self.cancel, 500, self.prog), done)

    def opn(self):
        s = self.tv.selection()
        if s:
            open_loc(self.tv.item(s[0], 'values')[2])


class ExamPage(Page):
    title = 'عدّاد الامتحانات'
    sub = 'ضيف امتحاناتك أو أي مواعيد مهمة وشوف باقي كام يوم. بتتحفظ.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'إضافة', self.add, ACC, size=10).pack(side='left')
        self.d = tk.StringVar()
        self.n = tk.StringVar()
        ent(r, self.d, 12, justify='center').pack(side='left', padx=8, ipady=5)
        lbl(r, 'التاريخ (يوم/شهر/سنة)', 9, SUB, bg=BG).pack(side='left')
        ent(r, self.n).pack(side='right', fill='x', expand=True, ipady=5, padx=(0, 8))
        w, self.tv = mk_tree(self.body, ('left', 'date', 'name'), ('باقي', 'التاريخ', 'الاسم'), (130, 110, 400), 11, ['center', 'center', 'e'])
        w.pack(fill='both', expand=True, pady=8)
        Btn(self.body, 'حذف المحدد', self.dele, BAD, size=10).pack(anchor='e')
        self.items = app.data.setdefault('exams', [])
        self.fill()

    def on_show(self):
        self.fill()

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        td = datetime.date.today()
        rows = []
        for i, e in enumerate(self.items):
            try:
                d = C.parse_date(e['d'])
            except Exception:
                continue
            rows.append(((d - td).days, i, d, e['n']))
        rows.sort()
        for days, i, d, n in rows:
            t = 'النهاردة!' if days == 0 else ('فات من %d يوم' % -days) if days < 0 else 'باقي %d يوم' % days
            self.tv.insert('', 'end', iid=str(i), values=(t, d.strftime('%d/%m/%Y'), n))

    def add(self):
        try:
            d = C.parse_date(self.d.get())
        except Exception:
            mb.showwarning('GOO', 'اكتب التاريخ كده: 28/11/2026')
            return
        n = self.n.get().strip() or 'موعد'
        self.items.append({'n': n, 'd': d.strftime('%d/%m/%Y')})
        self.n.set('')
        self.d.set('')
        self.app.save()
        self.fill()

    def dele(self):
        sel = set(int(s) for s in self.tv.selection())
        self.items[:] = [e for i, e in enumerate(self.items) if i not in sel]
        self.app.save()
        self.fill()


class GpaPage(Page):
    title = 'حاسبة المعدل (GPA)'
    sub = 'اكتب كل مادة وساعاتها ونقاطها حسب نظام كليتك. المعدل = مجموع (الساعات × النقاط) ÷ مجموع الساعات.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'إضافة', self.add, ACC, size=10).pack(side='left')
        self.n = tk.StringVar()
        self.h = tk.StringVar(value='3')
        self.p = tk.StringVar(value='4')
        ent(r, self.p, 5, justify='center').pack(side='left', padx=(8, 2), ipady=5)
        lbl(r, 'النقاط', 9, SUB, bg=BG).pack(side='left')
        ent(r, self.h, 5, justify='center').pack(side='left', padx=(8, 2), ipady=5)
        lbl(r, 'الساعات', 9, SUB, bg=BG).pack(side='left')
        ent(r, self.n).pack(side='right', fill='x', expand=True, ipady=5, padx=(0, 8))
        w, self.tv = mk_tree(self.body, ('p', 'h', 'n'), ('النقاط', 'الساعات', 'المادة'), (90, 90, 400), 10, ['center', 'center', 'e'])
        w.pack(fill='both', expand=True, pady=8)
        self.res = lbl(self.body, '', 18, OK, True, bg=BG)
        self.res.pack(anchor='e')
        Btn(self.body, 'حذف المحدد', self.dele, BAD, size=10).pack(anchor='e', pady=6)
        self.items = app.data.setdefault('gpa', [])
        self.fill()

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        th = tp = 0.0
        for i, c in enumerate(self.items):
            self.tv.insert('', 'end', iid=str(i), values=(C.fmt_num(c['p']), C.fmt_num(c['h']), c['n']))
            th += c['h']
            tp += c['h'] * c['p']
        self.res.config(text=('المعدل: %.2f  (من %s ساعة)' % (tp / th, C.fmt_num(th))) if th else 'ضيف مواد وهيتحسب المعدل.', fg=OK if th else SUB)

    def add(self):
        try:
            h = float(C.to_western(self.h.get()))
            p = float(C.to_western(self.p.get()))
            if h <= 0 or p < 0:
                raise ValueError('neg')
        except Exception:
            mb.showwarning('GOO', 'الساعات لازم تكون رقم أكبر من صفر، والنقاط رقم.')
            return
        self.items.append({'n': self.n.get().strip() or 'مادة', 'h': h, 'p': p})
        self.n.set('')
        self.app.save()
        self.fill()

    def dele(self):
        sel = set(int(s) for s in self.tv.selection())
        self.items[:] = [c for i, c in enumerate(self.items) if i not in sel]
        self.app.save()
        self.fill()


class PrayerPage(Page):
    title = 'مواقيت الصلاة'
    sub = 'بتتحسب فلكيا على جهازك من خط الطول والعرض (طريقة الهيئة المصرية: الفجر 19.5 والعشاء 17.5). تقريبية، وممكن تفرق دقيقة أو اتنين عن التقويم الرسمي.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        f = tk.Frame(c, bg=CARD)
        f.pack(anchor='e')
        self.city = tk.StringVar(value=app.data.get('city', 'القاهرة'))
        cb = combo(f, [x[0] for x in C.CITIES], self.city, 14)
        cb.pack(side='left')
        lbl(f, 'المدينة', 10, SUB).pack(side='left', padx=8)
        cb.bind('<<ComboboxSelected>>', lambda e: self.pick())
        self.lat = tk.StringVar()
        self.lon = tk.StringVar()
        ent(f, self.lon, 9, justify='center').pack(side='left', padx=(10, 2), ipady=3)
        lbl(f, 'طول', 9, SUB).pack(side='left')
        ent(f, self.lat, 9, justify='center').pack(side='left', padx=(10, 2), ipady=3)
        lbl(f, 'عرض', 9, SUB).pack(side='left')
        for v in (self.lat, self.lon):
            v.trace('w', lambda *a: self.calc())
        self.nxt = lbl(self.body, '', 16, ACC, True, bg=BG)
        self.nxt.pack(anchor='e', pady=(12, 4))
        self.tbl = card(self.body)
        self.tbl.pack(fill='x')
        self.vals = {}
        for k, t in (('fajr', 'الفجر'), ('sunrise', 'الشروق'), ('dhuhr', 'الظهر'), ('asr', 'العصر'), ('sunset', 'المغرب'), ('isha', 'العشاء')):
            r = tk.Frame(self.tbl, bg=CARD)
            r.pack(fill='x', pady=3)
            v = lbl(r, '--:--', 14, TXT, True)
            v.pack(side='left')
            lbl(r, t, 13, SUB).pack(side='right')
            self.vals[k] = v
        self.tzl = lbl(self.body, '', 9, SUB, bg=BG)
        self.tzl.pack(anchor='e', pady=6)
        self.times = {}
        self.pick()
        self.tick()

    def pick(self):
        for n, la, lo in C.CITIES:
            if n == self.city.get():
                self.lat.set('%.4f' % la)
                self.lon.set('%.4f' % lo)
        self.app.data['city'] = self.city.get()

    def calc(self):
        try:
            la, lo = float(self.lat.get()), float(self.lon.get())
            tz = C.local_tz_hours()
            self.times = C.prayer_times(datetime.date.today(), la, lo, tz)
        except Exception:
            self.times = {}
        for k, v in self.vals.items():
            v.config(text=C.hm(self.times[k]) if self.times else '--:--')
        self.tzl.config(text='فرق التوقيت المستخدم من ويندوز: GMT%+g' % C.local_tz_hours())
        self.show_next()

    def show_next(self):
        if not self.times:
            self.nxt.config(text='')
            return
        now = datetime.datetime.now()
        h = now.hour + now.minute / 60.0 + now.second / 3600.0
        for k, t in (('fajr', 'الفجر'), ('dhuhr', 'الظهر'), ('asr', 'العصر'), ('sunset', 'المغرب'), ('isha', 'العشاء')):
            if self.times[k] > h:
                m = int((self.times[k] - h) * 60)
                self.nxt.config(text='الصلاة الجاية: %s بعد %d س %d د' % (t, m // 60, m % 60))
                return
        self.nxt.config(text='خلصت صلوات النهاردة. الفجر بكرة بإذن الله.')

    def tick(self):
        self.calc()
        self.after(30000, self.tick)


class LaunchPage(Page):
    title = 'اختصاراتي'
    sub = 'ضيف برامج وفولدرات وملفات بتفتحها كتير وافتحها بضغطة. بتتحفظ.'

    def __init__(self, app):
        Page.__init__(self, app)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e')
        Btn(b, 'إضافة فولدر', lambda: self.add(True), CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b, 'إضافة ملف / برنامج', lambda: self.add(False), ACC, size=10).pack(side='right')
        w, self.tv = mk_tree(self.body, ('p', 'n'), ('المسار', 'الاسم'), (420, 200), 12)
        w.pack(fill='both', expand=True, pady=8)
        self.tv.bind('<Double-1>', lambda e: self.opn())
        b2 = tk.Frame(self.body, bg=BG)
        b2.pack(anchor='e')
        Btn(b2, 'حذف من القايمة', self.dele, CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b2, 'افتح', self.opn, OK, size=10).pack(side='right')
        self.items = app.data.setdefault('launch', [])
        self.fill()

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        for i, it in enumerate(self.items):
            self.tv.insert('', 'end', iid=str(i), values=(it['p'], it['n']))

    def add(self, folder):
        p = fd.askdirectory() if folder else fd.askopenfilename()
        if p:
            p = os.path.normpath(p)
            self.items.append({'n': os.path.basename(p) or p, 'p': p})
            self.app.save()
            self.fill()

    def opn(self):
        s = self.tv.selection()
        if s:
            p = self.items[int(s[0])]['p']
            try:
                os.startfile(p)
            except Exception:
                mb.showwarning('GOO', 'مقدرناش نفتحه. اتأكد إنه لسه موجود.')

    def dele(self):
        sel = set(int(s) for s in self.tv.selection())
        self.items[:] = [c for i, c in enumerate(self.items) if i not in sel]
        self.app.save()
        self.fill()


class GamePage(Page):
    title = 'مراقبة الألعاب'
    sub = 'اختار لعبة أو برنامج وهيتسجل وقت تشغيله لوحده طول ما أدوات GOO مفتوحة. بيقيس مدة تشغيل البرنامج بس، مش الأداء ولا الفريمات.'

    def __init__(self, app):
        Page.__init__(self, app)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'تتبّع', self.add, ACC, size=10).pack(side='left')
        Btn(r, 'تحديث القايمة', self.refresh_names, CARD2, TXT, 10).pack(side='left', padx=8)
        self.v = tk.StringVar()
        self.cb = ttk.Combobox(r, textvariable=self.v, values=[], width=30, font=(FONT, 10), justify='left')
        self.cb.pack(side='right')
        lbl(r, 'اسم البرنامج (مثال: game.exe):', 10, SUB, bg=BG).pack(side='right', padx=8)
        w, self.tv = mk_tree(self.body, ('tot', 'wk', 'td', 'live', 'n'), ('الإجمالي', '7 أيام', 'النهاردة', 'الآن', 'البرنامج'), (90, 90, 90, 70, 250), 10, ['center', 'center', 'center', 'center', 'e'])
        w.pack(fill='both', expand=True, pady=8)
        b = tk.Frame(self.body, bg=BG)
        b.pack(anchor='e')
        Btn(b, 'تصفير السجل', self.reset, CARD2, TXT, 10).pack(side='right', padx=(8, 0))
        Btn(b, 'إلغاء تتبع المحدد', self.dele, BAD, size=10).pack(side='right')
        self.refresh_names()

    def on_show(self):
        self.fill()
        self.after(5000, self.auto_refresh)

    def auto_refresh(self):
        if self.app.cur == self.app.idx(GamePage):
            self.fill()
            self.after(5000, self.auto_refresh)

    def refresh_names(self):
        self.bg_task(C.running_names, lambda r: self.cb.config(values=r or []))

    def add(self):
        n = self.v.get().strip().lower()
        if n:
            if not n.endswith('.exe'):
                n += '.exe'
            if n not in self.app.data.setdefault('games', []):
                self.app.data['games'].append(n)
                self.app.save()
            self.fill()

    def dele(self):
        sel = [self.tv.item(s, 'values')[4] for s in self.tv.selection()]
        self.app.data['games'] = [g for g in self.app.data.get('games', []) if g not in sel]
        self.app.save()
        self.fill()

    def reset(self):
        if mb.askyesno('تأكيد', 'هيتمسح سجل وقت التشغيل كله. متأكد؟'):
            self.app.data['gsec'] = {}
            self.app.save()
            self.fill()

    def fill(self):
        d = self.app.data
        gs = d.get('gsec', {})
        td = datetime.date.today()
        days = [(td - datetime.timedelta(days=i)).isoformat() for i in range(7)]
        self.tv.delete(*self.tv.get_children())
        for g in d.get('games', []):
            tot = sum(v.get(g, 0) for v in gs.values())
            wk = sum(gs.get(x, {}).get(g, 0) for x in days)
            t0 = gs.get(td.isoformat(), {}).get(g, 0)
            self.tv.insert('', 'end', values=('%d د' % (tot // 60), '%d د' % (wk // 60), '%d د' % (t0 // 60), 'شغال' if g in self.app.live else '', g))


class FocusPage(Page):
    title = 'وضع التركيز'
    sub = 'بيقفل البرامج اللي إنت اخترتها (ألعاب أو غيرها) طول مدة المذاكرة. اختياري بالكامل، وزرار الخروج موجود دايما.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        self.big = lbl(c, 'وضع التركيز مقفول', 18, TXT, True)
        self.big.pack(anchor='e')
        self.st = lbl(c, '', 10, SUB, justify='right')
        self.st.pack(anchor='e', pady=(4, 8))
        f = tk.Frame(c, bg=CARD)
        f.pack(anchor='e')
        self.go_b = Btn(f, 'ابدأ التركيز', self.start, ACC, size=12)
        self.go_b.pack(side='left')
        self.exit_b = Btn(f, 'خروج الآن', self.exit, BAD, size=12)
        self.exit_b.pack(side='left', padx=8)
        self.exit_b.enable(False)
        self.mins = tk.StringVar(value='25')
        spin(f, self.mins, 1, 600, 5).pack(side='left', padx=(16, 4))
        lbl(f, 'دقيقة', 10, SUB).pack(side='left')
        lbl(self.body, 'البرامج اللي هتتقفل لو اتفتحت أثناء التركيز', 11, TXT, True, bg=BG).pack(anchor='e', pady=(12, 4))
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'إضافة', self.add, CARD2, TXT, 10).pack(side='left')
        Btn(r, 'تحديث', self.refresh_names, CARD2, TXT, 10).pack(side='left', padx=6)
        self.v = tk.StringVar()
        self.cb = ttk.Combobox(r, textvariable=self.v, values=[], width=30, font=(FONT, 10), justify='left')
        self.cb.pack(side='right')
        w, self.tv = mk_tree(self.body, ('n',), ('البرنامج',), (400,), 6)
        w.pack(fill='both', expand=True, pady=6)
        Btn(self.body, 'حذف المحدد', self.dele, CARD2, TXT, 10).pack(anchor='e')
        lbl(self.body, 'ملحوظة: القفل بيقفل البرنامج على طول من غير تحذير، فمتحطش برامج فيها شغل مش متسيف. برامج النظام محمية ومش بتتقفل.', 9, SUB, bg=BG, wraplength=700, justify='right').pack(anchor='e', pady=6)
        self.refresh_names()
        self.fill()

    def on_show(self):
        self.refresh_ui()

    def refresh_names(self):
        self.bg_task(C.running_names, lambda r: self.cb.config(values=r or []))

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        for n in self.app.data.setdefault('block', []):
            self.tv.insert('', 'end', values=(n,))

    def add(self):
        n = self.v.get().strip().lower()
        if not n:
            return
        if not n.endswith('.exe'):
            n += '.exe'
        if C.is_protected(n, 1000):
            mb.showinfo('GOO', 'ده برنامج نظام ومحمي.')
            return
        if n not in self.app.data['block']:
            self.app.data['block'].append(n)
            self.app.save()
            self.fill()

    def dele(self):
        sel = [self.tv.item(s, 'values')[0] for s in self.tv.selection()]
        self.app.data['block'] = [b for b in self.app.data['block'] if b not in sel]
        self.app.save()
        self.fill()

    def start(self):
        try:
            m = max(1, min(600, int(C.to_western(self.mins.get()))))
        except Exception:
            m = 25
        if not self.app.data.get('block') and not mb.askyesno('GOO', 'مفيش برامج في القايمة. تبدأ التركيز كعدّاد وقت بس؟'):
            return
        self.app.focus_start(m)
        self.refresh_ui()

    def exit(self):
        self.app.focus_stop(False)
        self.refresh_ui()

    def refresh_ui(self):
        f = self.app.focus
        on = f['on']
        self.go_b.enable(not on)
        self.exit_b.enable(on)
        if on:
            left = max(0, int(f['end'] - time.time()))
            self.big.config(text='تركيز شغال  %02d:%02d' % divmod(left, 60), fg=ACC)
            self.st.config(text='اتقفل %d برنامج لحد دلوقتي.' % f['killed'])
            if self.app.cur == self.app.idx(FocusPage):
                self.after(1000, self.refresh_ui)
        else:
            self.big.config(text='وضع التركيز مقفول', fg=TXT)
            self.st.config(text=f.get('msg', ''))


class CurfewPage(Page):
    title = 'منع السهر والتنبيهات'
    sub = 'بيفكّرك بالنوم بعد الميعاد اللي تحدده بصوت وتنبيه على الشاشة. تذكير بس، مبيقفلش الجهاز ولا بيمنعك.'

    def __init__(self, app):
        Page.__init__(self, app)
        d = app.data.setdefault('curfew', {'on': False, 'h': 0, 'm': 0, 'eh': 5, 'every': 10})
        c = card(self.body)
        c.pack(fill='x')
        self.on = tk.IntVar(value=1 if d['on'] else 0)
        chk(c, 'شغّل التذكير', self.on, command=self.save).pack(anchor='e')
        f = tk.Frame(c, bg=CARD)
        f.pack(anchor='e', pady=8)
        self.h = tk.StringVar(value=str(d['h']))
        self.m = tk.StringVar(value=str(d['m']))
        self.eh = tk.StringVar(value=str(d['eh']))
        self.ev = tk.StringVar(value=str(d['every']))
        spin(f, self.ev, 1, 120, 4, command=self.save).pack(side='left')
        lbl(f, 'كرّر كل (دقيقة)', 10, SUB).pack(side='left', padx=(4, 16))
        spin(f, self.eh, 0, 23, 4, command=self.save).pack(side='left')
        lbl(f, 'لحد الساعة', 10, SUB).pack(side='left', padx=(4, 16))
        spin(f, self.m, 0, 59, 4, command=self.save).pack(side='left')
        lbl(f, ':', 12, SUB).pack(side='left')
        spin(f, self.h, 0, 23, 4, command=self.save).pack(side='left')
        lbl(f, 'ابدأ من الساعة (24 ساعة)', 10, SUB).pack(side='left', padx=4)
        for v in (self.h, self.m, self.eh, self.ev):
            v.trace('w', lambda *a: self.save())
        self.cs = lbl(c, '', 10, SUB)
        self.cs.pack(anchor='e')
        s = card(self.body)
        s.pack(fill='x', pady=10)
        lbl(s, 'صوت التنبيه', 12, TXT, True).pack(anchor='e')
        self.wl = lbl(s, '', 10, SUB, justify='right', wraplength=640)
        self.wl.pack(anchor='e', pady=4)
        r = tk.Frame(s, bg=CARD)
        r.pack(anchor='e')
        Btn(r, 'تجربة', self.test, CARD2, TXT, 10).pack(side='right', padx=(6, 0))
        Btn(r, 'رجّع الافتراضي', self.default, CARD2, TXT, 10).pack(side='right', padx=(6, 0))
        self.rec_b = Btn(r, 'سجّل صوتك (تجريبي)', self.rec, CARD2, TXT, 10)
        self.rec_b.pack(side='right', padx=(6, 0))
        Btn(r, 'اختيار ملف WAV', self.pick, ACC, size=10).pack(side='right')
        lbl(s, 'التسجيل محتاج مايك شغال. لو مفيش مايك هيقولك. تقدر بدل كده تختار أي ملف WAV عندك.', 9, SUB, wraplength=640, justify='right').pack(anchor='e', pady=(6, 0))
        s2 = card(self.body)
        s2.pack(fill='x')
        lbl(s2, 'صوت فتح البرنامج (اختياري)', 12, TXT, True).pack(anchor='e')
        self.ol = lbl(s2, '', 10, SUB, justify='right', wraplength=640)
        self.ol.pack(anchor='e', pady=4)
        r2 = tk.Frame(s2, bg=CARD)
        r2.pack(anchor='e')
        Btn(r2, 'إلغاء', self.open_clear, CARD2, TXT, 10).pack(side='right', padx=(6, 0))
        Btn(r2, 'اختيار ملف WAV', self.open_pick, ACC, size=10).pack(side='right')
        self.recording = False
        self.show()

    def save(self):
        d = self.app.data['curfew']
        try:
            d['on'] = bool(self.on.get())
            d['h'] = max(0, min(23, int(C.to_western(self.h.get()))))
            d['m'] = max(0, min(59, int(C.to_western(self.m.get()))))
            d['eh'] = max(0, min(23, int(C.to_western(self.eh.get()))))
            d['every'] = max(1, min(120, int(C.to_western(self.ev.get()))))
        except Exception:
            return
        self.app.save()
        self.cs.config(text=('شغال: من %02d:%02d لحد %02d:00 كل %d دقيقة.' % (d['h'], d['m'], d['eh'], d['every'])) if d['on'] else 'مقفول.')

    def show(self):
        d = self.app.data
        w = d.get('warn_wav')
        self.wl.config(text=('ملف: ' + w) if w and os.path.exists(w) else 'الصوت الافتراضي (صافرة قصيرة).')
        o = d.get('open_wav')
        self.ol.config(text=('ملف: ' + o) if o and os.path.exists(o) else 'مفيش صوت عند الفتح.')
        self.save()

    def pick(self):
        p = fd.askopenfilename(filetypes=[('WAV', '*.wav')])
        if p:
            self.app.data['warn_wav'] = os.path.normpath(p)
            self.show()

    def default(self):
        self.app.data.pop('warn_wav', None)
        self.show()

    def test(self):
        self.app.play_warning()

    def rec(self):
        if not self.recording:
            if C.rec_start():
                self.recording = True
                self.rec_b.config(text='إيقاف وحفظ')
            else:
                mb.showwarning('GOO', 'مفيش مايك شغال على الجهاز ده، أو ويندوز رفض التسجيل. اختار ملف WAV بدل كده.')
        else:
            self.recording = False
            self.rec_b.config(text='سجّل صوتك (تجريبي)')
            p = os.path.join(C.DATA_DIR, 'warning.wav')
            if C.rec_stop(p):
                self.app.data['warn_wav'] = p
                self.show()
            else:
                mb.showwarning('GOO', 'التسجيل معملش ملف. جرب تاني أو اختار WAV.')

    def open_pick(self):
        p = fd.askopenfilename(filetypes=[('WAV', '*.wav')])
        if p:
            self.app.data['open_wav'] = os.path.normpath(p)
            self.show()

    def open_clear(self):
        self.app.data.pop('open_wav', None)
        self.show()


class PointsPage(Page):
    title = 'النقاط والسلسلة'
    sub = 'النقاط بتتحسب من شغلك الفعلي: جلسات المذاكرة ووقت التركيز. مفيش نقاط ببلاش.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        self.pts = lbl(c, '0', 40, ACC, True)
        self.pts.pack()
        self.lv = lbl(c, '', 12, TXT)
        self.lv.pack()
        self.bar = Bar(c, h=14)
        self.bar.pack(fill='x', pady=8)
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x', pady=10)
        self.s1 = card(r)
        self.s1.pack(side='right', fill='both', expand=True, padx=(8, 0))
        self.s2 = card(r)
        self.s2.pack(side='right', fill='both', expand=True)
        self.streak = lbl(self.s1, '', 20, OK, True)
        self.streak.pack()
        lbl(self.s1, 'أيام متتالية', 10, SUB).pack()
        self.best = lbl(self.s2, '', 20, WARN, True)
        self.best.pack()
        lbl(self.s2, 'أطول سلسلة', 10, SUB).pack()
        self.det = lbl(self.body, '', 10, SUB, bg=BG, justify='right', wraplength=700)
        self.det.pack(anchor='e')
        lbl(self.body, 'القاعدة: 10 نقاط لكل جلسة مذاكرة كاملة، و1 نقطة لكل 5 دقايق وضع تركيز. اليوم بيتحسب في السلسلة لو فيه جلسة أو 10 دقايق تركيز على الأقل.', 9, SUB, bg=BG, wraplength=700, justify='right').pack(anchor='e', pady=8)

    def on_show(self):
        a = self.app
        s = a.data.get('sessions', {})
        f = a.data.get('focus', {})
        n = sum(v.get('n', 0) for v in s.values())
        fm = int(sum(f.values()))
        pts = n * 10 + fm // 5
        self.pts.config(text=str(pts))
        self.lv.config(text='المستوى %d  ·  فاضل %d نقطة للمستوى الجاي' % (pts // 100 + 1, 100 - pts % 100))
        self.bar.set(pts % 100)
        st, best = a.streaks()
        self.streak.config(text=str(st))
        self.best.config(text=str(best))
        self.det.config(text='%d جلسة مذاكرة  ·  %d دقيقة تركيز' % (n, fm))
        if best > a.data.get('best_streak', 0):
            a.data['best_streak'] = best
            a.save()


class KeyPage(Page):
    title = 'اختبار الكيبورد والماوس'
    sub = 'اضغط أي زرار وشوف هل بيتسجل. مفيد تتأكد إن كل أزرار الكيبورد والماوس شغالة.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='x')
        self.k = lbl(c, '...', 40, ACC, True)
        self.k.pack()
        self.d = lbl(c, 'اضغط أي زرار (وانت واقف على الصفحة دي).', 10, SUB)
        self.d.pack()
        m = card(self.body)
        m.pack(fill='x', pady=10)
        self.m = lbl(m, 'جرب أزرار الماوس والعجلة فوق المربع ده.', 11, SUB)
        self.m.pack()
        self.area = tk.Frame(m, bg=CARD2, height=90, cursor='hand2')
        self.area.pack(fill='x', pady=8)
        names = {1: 'زرار الماوس الشمال', 2: 'زرار الماوس الأوسط', 3: 'زرار الماوس اليمين'}
        for i in (1, 2, 3):
            self.area.bind('<Button-%d>' % i, lambda e, i=i: self.mouse(names[i]))
        self.area.bind('<MouseWheel>', lambda e: self.mouse('العجلة ' + ('لفوق' if e.delta > 0 else 'لتحت')))
        self.area.bind('<Double-1>', lambda e: self.mouse('دبل كليك'))
        self.hist = lbl(self.body, '', 10, SUB, bg=BG, justify='right', wraplength=700)
        self.hist.pack(anchor='e')
        self.seen = set()
        self.root.bind('<Key>', self.key, add='+')

    def key(self, e):
        if self.app.cur != self.app.idx(KeyPage):
            return
        self.k.config(text=e.keysym)
        self.d.config(text='الكود %s  ·  الحرف: %r' % (e.keycode, e.char))
        self.seen.add(e.keysym)
        self.hist.config(text='اتجرب %d زرار: %s' % (len(self.seen), '  '.join(sorted(self.seen))))

    def mouse(self, t):
        self.m.config(text=t, fg=OK)


class GameNotesPage(Page):
    title = 'ملاحظات الألعاب'
    sub = 'احفظ تكتيكاتك وإعداداتك وأكواد الألعاب، كل واحدة بعنوان. بتتحفظ على جهازك.'

    def __init__(self, app):
        Page.__init__(self, app)
        row = tk.Frame(self.body, bg=BG)
        row.pack(fill='both', expand=True)
        left = tk.Frame(row, bg=BG)
        left.pack(side='left', fill='y')
        self.lb = tk.Listbox(left, width=22, bg=CARD, fg=TXT, font=(FONT, 10), relief='flat', highlightthickness=0, selectbackground=ACC, activestyle='none')
        self.lb.pack(fill='y', expand=True)
        self.lb.bind('<<ListboxSelect>>', lambda e: self.load())
        right = tk.Frame(row, bg=BG)
        right.pack(side='right', fill='both', expand=True, padx=(0, 10))
        self.t = tk.StringVar()
        ent(right, self.t).pack(fill='x', ipady=6)
        w = tk.Frame(right, bg=CARD)
        w.pack(fill='both', expand=True, pady=8)
        self.x = tk.Text(w, font=(FONT, 11), bg=CARD, fg=TXT, insertbackground=TXT, relief='flat', wrap='word', padx=10, pady=8, undo=True)
        self.x.pack(fill='both', expand=True)
        b = tk.Frame(right, bg=BG)
        b.pack(anchor='e')
        Btn(b, 'حذف', self.dele, BAD, size=10).pack(side='right', padx=(8, 0))
        Btn(b, 'حفظ', self.save, OK, size=10).pack(side='right', padx=(8, 0))
        Btn(b, 'ملاحظة جديدة', self.new, ACC, size=10).pack(side='right')
        self.st = lbl(right, '', 9, SUB, bg=BG)
        self.st.pack(anchor='e')
        self.items = app.data.setdefault('gnotes', [])
        self.sel = None
        self.fill()

    def fill(self):
        self.lb.delete(0, 'end')
        for it in self.items:
            self.lb.insert('end', it['t'])

    def new(self):
        self.sel = None
        self.t.set('')
        self.x.delete('1.0', 'end')
        self.lb.selection_clear(0, 'end')

    def load(self):
        s = self.lb.curselection()
        if s:
            self.sel = s[0]
            self.t.set(self.items[self.sel]['t'])
            self.x.delete('1.0', 'end')
            self.x.insert('1.0', self.items[self.sel]['b'])

    def save(self):
        t = self.t.get().strip() or 'ملاحظة'
        b = self.x.get('1.0', 'end-1c')
        if self.sel is None:
            self.items.append({'t': t, 'b': b})
            self.sel = len(self.items) - 1
        else:
            self.items[self.sel] = {'t': t, 'b': b}
        self.app.save()
        self.fill()
        self.lb.selection_set(self.sel)
        self.st.config(text='اتحفظت %s' % time.strftime('%H:%M:%S'))

    def dele(self):
        if self.sel is not None:
            del self.items[self.sel]
            self.app.save()
            self.new()
            self.fill()



# ================================================================ v2.1 study pages
class FlashPage(Page):
    title = 'بطاقات المراجعة'
    sub = 'اعمل مجموعات بطاقات وراجع بنظام التكرار المتباعد (كل ما تجاوب صح البطاقة تتأخر أكتر).'

    def __init__(self, app):
        Page.__init__(self, app)
        self.decks = app.data.setdefault('flash', {})
        self.cur = None
        self.v = tk.StringVar()
        top = tk.Frame(self.body, bg=BG)
        top.pack(fill='x')
        Btn(top, 'مجموعة جديدة', self.new_deck, CARD2, TXT, 10).pack(side='right', padx=(6, 0))
        Btn(top, 'حذف المجموعة', self.del_deck, BAD, size=10).pack(side='left')
        self.cb = combo(top, [], self.v, 28)
        self.cb.pack(side='right', padx=6)
        self.cb.bind('<<ComboboxSelected>>', lambda e: self.pick())
        self.info = lbl(self.body, '', 10, SUB, bg=BG)
        self.info.pack(anchor='e', pady=(6, 4))
        c = card(self.body)
        c.pack(fill='both', expand=True)
        self.q = lbl(c, 'اختار مجموعة أو اعمل واحدة جديدة.', 18, TXT, True, wraplength=600, justify='center')
        self.q.pack(pady=(16, 6), fill='x')
        self.a = lbl(c, '', 15, OK, False, wraplength=600, justify='center')
        self.a.pack(pady=6, fill='x')
        r = tk.Frame(c, bg=CARD)
        r.pack(pady=8)
        self.b_show = Btn(r, 'اظهر الإجابة', self.show_a, ACC, size=11, padx=20)
        self.b_show.pack(side='left', padx=4)
        self.b_ok = Btn(r, 'عرفتها', lambda: self.mark(True), OK, '#06251c', 11, padx=20)
        self.b_ok.pack(side='left', padx=4)
        self.b_no = Btn(r, 'لسه', lambda: self.mark(False), BAD, size=11, padx=20)
        self.b_no.pack(side='left', padx=4)
        self.txt = tk.Text(c, height=5, font=(FONT, 11), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', wrap='word')
        self.txt.pack(fill='x', pady=(10, 4))
        r2 = tk.Frame(c, bg=CARD)
        r2.pack(fill='x')
        Btn(r2, 'إضافة بطاقات', self.add_cards, CARD2, TXT, 10).pack(side='right')
        lbl(r2, 'كل بطاقة في سطر:  السؤال | الإجابة', 9, SUB).pack(side='right', padx=8)
        self.queue = []
        self.idx = None
        self.refresh_decks()

    def refresh_decks(self):
        self.cb['values'] = sorted(self.decks)
        if self.cur not in self.decks:
            self.cur = None
            self.v.set('')
        self.update_info()

    def new_deck(self):
        n = ask_text(self.root, 'اسم المجموعة')
        if n and n not in self.decks:
            self.decks[n] = []
            self.cur = n
            self.v.set(n)
            self.app.save()
            self.refresh_decks()
            self.pick()

    def del_deck(self):
        if self.cur and mb.askyesno('تأكيد', 'تحذف المجموعة "%s" بكل بطاقاتها؟' % self.cur):
            del self.decks[self.cur]
            self.cur = None
            self.app.save()
            self.refresh_decks()
            self.q.config(text='اختار مجموعة.')
            self.a.config(text='')

    def pick(self):
        self.cur = self.v.get() if self.v.get() in self.decks else None
        self.start()

    def update_info(self):
        if not self.cur:
            self.info.config(text='')
            return
        cs = self.decks[self.cur]
        self.info.config(text='%d بطاقة  ·  %d مستحقة اليوم' % (len(cs), len(S.due_cards(cs))))

    def start(self):
        cs = self.decks.get(self.cur, [])
        self.queue = S.due_cards(cs)
        self.next_card()

    def next_card(self):
        self.update_info()
        self.a.config(text='')
        cs = self.decks.get(self.cur, [])
        if not self.cur:
            return
        if not cs:
            self.q.config(text='المجموعة فاضية. ضيف بطاقات من تحت.')
            self.idx = None
            return
        if not self.queue:
            self.q.config(text='خلصت مراجعة النهاردة. برافو!')
            self.idx = None
            return
        self.idx = self.queue[0]
        self.q.config(text=cs[self.idx]['q'])

    def show_a(self):
        if self.idx is not None:
            self.a.config(text=self.decks[self.cur][self.idx]['a'])

    def mark(self, ok):
        if self.idx is None:
            return
        c = self.decks[self.cur][self.idx]
        S.grade(c, ok)
        self.queue.pop(0)
        if not ok:
            self.queue.append(self.idx)
        self.app.save()
        self.next_card()

    def add_cards(self):
        if not self.cur:
            mb.showinfo('GOO', 'اعمل مجموعة الأول.')
            return
        cs = S.parse_cards(self.txt.get('1.0', 'end-1c'))
        if not cs:
            mb.showwarning('GOO', 'مفيش بطاقات صالحة. اكتب: السؤال | الإجابة')
            return
        for q, a in cs:
            self.decks[self.cur].append(S.new_card(q, a))
        self.txt.delete('1.0', 'end')
        self.app.save()
        self.start()


def ask_text(root, title):
    r = {'v': None}
    w = tk.Toplevel(root)
    w.title(title)
    w.configure(bg=CARD)
    w.transient(root)
    lbl(w, title, 11, TXT).pack(padx=20, pady=(14, 4))
    e = ent(w, width=28)
    e.pack(padx=20, ipady=5)
    e.focus_set()

    def ok(ev=None):
        r['v'] = e.get().strip()
        w.destroy()
    e.bind('<Return>', ok)
    Btn(w, 'تمام', ok, ACC, size=10).pack(pady=12)
    w.update_idletasks()
    w.geometry('+%d+%d' % (root.winfo_x() + 200, root.winfo_y() + 160))
    w.grab_set()
    root.wait_window(w)
    return r['v']


class StudyPage(Page):
    title = 'متتبع المذاكرة'
    sub = 'سجّل ساعات مذاكرتك لكل مادة وشوف الإجماليات.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.log = app.data.setdefault('study', [])
        self.sv = tk.StringVar()
        self.mv = tk.StringVar(value='60')
        self.dv = tk.StringVar(value=datetime.date.today().strftime('%d/%m/%Y'))
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'تسجيل', self.add, ACC, size=10).pack(side='left')
        ent(r, self.dv, 11, justify='center').pack(side='left', padx=6, ipady=5)
        lbl(r, 'التاريخ', 9, SUB, bg=BG).pack(side='left')
        lbl(r, 'دقيقة', 9, SUB, bg=BG).pack(side='right')
        ent(r, self.mv, 6, justify='center').pack(side='right', padx=6, ipady=5)
        self.sc = combo_edit(r, self.sv, 16)
        self.sc.pack(side='right', padx=6)
        lbl(r, 'المادة', 9, SUB, bg=BG).pack(side='right')
        self.tot = lbl(self.body, '', 12, TXT, True, bg=BG)
        self.tot.pack(anchor='e', pady=(10, 4))
        w, self.tv = mk_tree(self.body, ('week', 'all', 'sub'), ('الأسبوع ده', 'الإجمالي', 'المادة'), (130, 130, 300), 6, ['center', 'center', 'e'])
        w.pack(fill='x')
        lbl(self.body, 'آخر التسجيلات', 10, SUB, bg=BG).pack(anchor='e', pady=(10, 2))
        w2, self.tv2 = mk_tree(self.body, ('d', 'm', 's'), ('التاريخ', 'الدقائق', 'المادة'), (120, 100, 300), 6, ['center', 'center', 'e'])
        w2.pack(fill='both', expand=True)
        Btn(self.body, 'حذف المحدد', self.dele, BAD, size=10).pack(anchor='e', pady=6)
        self.fill()

    def on_show(self):
        self.fill()

    @staticmethod
    def fmt(m):
        return '%d س %d د' % (m // 60, m % 60)

    def fill(self):
        subs = sorted(set(e['s'] for e in self.log))
        self.sc['values'] = subs
        t = datetime.date.today()
        ws = S.week_start(t)
        wk = S.study_totals(self.log, ws)
        al = S.study_totals(self.log)
        self.tot.config(text='الأسبوع ده: %s   ·   الإجمالي: %s' % (self.fmt(sum(wk.values())), self.fmt(sum(al.values()))))
        self.tv.delete(*self.tv.get_children())
        for s in sorted(al, key=lambda k: -al[k]):
            self.tv.insert('', 'end', values=(self.fmt(wk.get(s, 0)), self.fmt(al[s]), s))
        self.tv2.delete(*self.tv2.get_children())
        for i in sorted(range(len(self.log)), key=lambda k: self.log[k]['d'], reverse=True)[:60]:
            e = self.log[i]
            try:
                dd = datetime.date.fromisoformat(e['d']).strftime('%d/%m/%Y')
            except Exception:
                dd = e['d']
            self.tv2.insert('', 'end', iid=str(i), values=(dd, e['m'], e['s']))

    def add(self):
        s = self.sv.get().strip()
        try:
            m = int(float(C.to_western(self.mv.get())))
            d = C.parse_date(self.dv.get())
        except Exception:
            mb.showwarning('GOO', 'اكتب دقائق صحيحة وتاريخ زي 28/11/2026')
            return
        if not s or m <= 0 or m > 1440:
            mb.showwarning('GOO', 'اكتب اسم المادة ودقائق من 1 إلى 1440')
            return
        self.log.append({'d': d.isoformat(), 's': s, 'm': m})
        self.app.save()
        self.fill()

    def dele(self):
        sel = set(int(x) for x in self.tv2.selection())
        self.log[:] = [e for i, e in enumerate(self.log) if i not in sel]
        self.app.save()
        self.fill()


def combo_edit(parent, var, width=16):
    return ttk.Combobox(parent, textvariable=var, width=width, font=(FONT, 10), justify='right')


class PlanPage(Page):
    title = 'خطة المذاكرة الأسبوعية'
    sub = 'حدد ساعات مستهدفة لكل مادة، والتقدم بيتحسب من متتبع المذاكرة (الأسبوع بيبدأ السبت).'

    def __init__(self, app):
        Page.__init__(self, app)
        self.plan = app.data.setdefault('plan', {})
        self.log = app.data.setdefault('study', [])
        self.sv = tk.StringVar()
        self.hv = tk.StringVar(value='5')
        r = tk.Frame(self.body, bg=BG)
        r.pack(fill='x')
        Btn(r, 'حفظ الهدف', self.add, ACC, size=10).pack(side='left')
        lbl(r, 'ساعة', 9, SUB, bg=BG).pack(side='right')
        ent(r, self.hv, 6, justify='center').pack(side='right', padx=6, ipady=5)
        self.sc = combo_edit(r, self.sv, 18)
        self.sc.pack(side='right', padx=6)
        lbl(r, 'المادة', 9, SUB, bg=BG).pack(side='right')
        self.box = tk.Frame(self.body, bg=BG)
        self.box.pack(fill='both', expand=True, pady=10)
        self.fill()

    def on_show(self):
        self.fill()

    def fill(self):
        for w in self.box.winfo_children():
            w.destroy()
        self.sc['values'] = sorted(set(list(self.plan) + [e['s'] for e in self.log]))
        rows = S.plan_progress(self.plan, self.log)
        if not rows:
            lbl(self.box, 'ضيف مادة وهدف ساعات.', 11, SUB, bg=BG).pack(pady=20)
        tot_t = tot_d = 0
        for s, h, m, pct in rows:
            c = card(self.box)
            c.pack(fill='x', pady=3)
            top = tk.Frame(c, bg=CARD)
            top.pack(fill='x')
            Btn(top, 'حذف', lambda s=s: self.dele(s), CARD2, BAD, 9, padx=8, pady=2).pack(side='left')
            lbl(top, '%s   %d%%' % (s, pct), 11, TXT, True).pack(side='right')
            b = Bar(c, h=10)
            b.pack(fill='x', pady=4)
            b.set(pct)
            lbl(c, '%d د من %s ساعة' % (m, g_(h)), 9, SUB).pack(anchor='e')
            tot_t += h * 60
            tot_d += min(m, h * 60)
        if rows:
            lbl(self.box, 'الإجمالي: %d%% من خطة الأسبوع' % int(tot_d * 100 / tot_t) if tot_t else '', 11, OK, True, bg=BG).pack(anchor='e', pady=6)

    def add(self):
        s = self.sv.get().strip()
        try:
            h = float(C.to_western(self.hv.get()))
        except Exception:
            h = 0
        if not s or not 0 < h <= 100:
            mb.showwarning('GOO', 'اكتب المادة وعدد ساعات من 0.5 إلى 100')
            return
        self.plan[s] = h
        self.app.save()
        self.fill()

    def dele(self, s):
        self.plan.pop(s, None)
        self.app.save()
        self.fill()


def g_(x):
    return str(int(x)) if x == int(x) else str(x)


# ================================================================ image / pdf pages
class ImgBase(Page):
    op = None

    def __init__(self, app):
        _i, t, d, fn, params = self.op
        self.title = t
        self.sub = d + '. الصور الأصلية ما بتتغيرش، والنتيجة بتتحفظ في فولدر GOO-out جنبها.'
        Page.__init__(self, app)
        self.fn = fn
        self.files = []
        self.vars = {}
        c = card(self.body)
        c.pack(fill='both', expand=True)
        r = tk.Frame(c, bg=CARD)
        r.pack(fill='x')
        Btn(r, 'اختيار صور', self.pick, ACC, size=10).pack(side='right')
        self.cnt = lbl(r, 'لسه ما اخترتش', 10, SUB)
        self.cnt.pack(side='right', padx=10)
        if params:
            pr = tk.Frame(c, bg=CARD)
            pr.pack(fill='x', pady=8)
            for key, label, ch in params:
                v = tk.StringVar(value=ch[0])
                self.vars[key] = v
                w = ent(pr, v, 10, justify='center') if len(ch) == 1 else combo(pr, ch, v, 16)
                w.pack(side='right', padx=(6, 0))
                lbl(pr, label, 10, SUB).pack(side='right', padx=(10, 0))
        row = tk.Frame(c, bg=CARD)
        row.pack(fill='x', pady=6)
        self.go_b = Btn(row, 'تنفيذ', self.run, ACC, size=11, padx=26)
        self.go_b.pack(side='right')
        self.st = lbl(row, '', 10, SUB)
        self.st.pack(side='right', padx=10)
        self.out = tk.Text(c, height=10, font=(FONT, 10), bg=BG, fg=TXT, relief='flat', wrap='word')
        self.out.pack(fill='both', expand=True, pady=(6, 0))

    def pick(self):
        fs = fd.askopenfilenames(title='اختار صور', filetypes=[('صور', '*.png *.jpg *.jpeg *.bmp *.gif *.webp'), ('كل الملفات', '*.*')])
        if fs:
            self.set_files(list(fs))

    def set_files(self, fs):
        self.files = fs
        self.cnt.config(text='%d صورة' % len(fs))

    def log(self, s):
        self.out.insert('end', s + '\n')
        self.out.see('end')

    def run(self):
        if not self.files:
            mb.showinfo('GOO', 'اختار صور الأول.')
            return
        self.go_b.enable(False)
        self.out.delete('1.0', 'end')
        files = list(self.files)
        params = dict((k, v.get()) for k, v in self.vars.items())
        fn = self.fn

        def work():
            res = []
            for f in files:
                try:
                    o, m = fn(f, os.path.join(os.path.dirname(f), 'GOO-out'), params)
                    res.append((True, os.path.basename(f), m))
                except ValueError as e:
                    res.append((False, os.path.basename(f), str(e)))
                except Exception as e:
                    res.append((False, os.path.basename(f), 'فشل: %s' % type(e).__name__))
            return res

        def done(res):
            self.go_b.enable(True)
            res = res or []
            ok = 0
            for g_ok, n, m in res:
                ok += g_ok
                self.log(('تم  ' if g_ok else 'فشل  ') + n + '  ' + m)
            self.st.config(text='تم %d من %d' % (ok, len(res)), fg=OK if ok == len(res) else WARN)
        self.bg_task(work, done)


def img_cls(op):
    return type('Img_' + op[0], (ImgBase,), {'op': op})


class PdfMakePage(Page):
    title = 'صور إلى PDF'
    sub = 'اجمع صورك في ملف PDF واحد بترتيب الاختيار.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.files = []
        c = card(self.body)
        c.pack(fill='both', expand=True)
        r = tk.Frame(c, bg=CARD)
        r.pack(fill='x')
        Btn(r, 'اختيار صور', self.pick, ACC, size=10).pack(side='right')
        self.cnt = lbl(r, 'لسه ما اخترتش', 10, SUB)
        self.cnt.pack(side='right', padx=10)
        self.go_b = Btn(r, 'اعمل PDF', self.run, OK, '#06251c', 11, padx=20)
        self.go_b.pack(side='left')
        self.out = tk.Text(c, height=12, font=(FONT, 10), bg=BG, fg=TXT, relief='flat', wrap='word')
        self.out.pack(fill='both', expand=True, pady=8)

    def pick(self):
        fs = fd.askopenfilenames(title='اختار صور', filetypes=[('صور', '*.png *.jpg *.jpeg *.bmp *.gif *.webp')])
        if fs:
            self.set_files(list(fs))

    def set_files(self, fs):
        self.files = fs
        self.cnt.config(text='%d صورة' % len(fs))
        self.out.delete('1.0', 'end')
        self.out.insert('1.0', '\n'.join(os.path.basename(f) for f in fs))

    def run(self):
        if not self.files:
            mb.showinfo('GOO', 'اختار صور الأول.')
            return
        fs = list(self.files)
        o = os.path.join(os.path.dirname(fs[0]), 'GOO-out', 'صور.pdf')
        base = o
        n = 1
        while os.path.exists(o):
            n += 1
            o = base[:-4] + '_%d.pdf' % n
        self.go_b.enable(False)

        def work():
            try:
                import gt_img as I
                return (True, I.images_to_pdf(fs, o))
            except ValueError as e:
                return (False, str(e))
            except Exception as e:
                return (False, 'فشل: %s' % type(e).__name__)

        def done(r):
            self.go_b.enable(True)
            r = r or (False, 'فشل')
            self.out.delete('1.0', 'end')
            self.out.insert('1.0', ('تم. الملف: ' if r[0] else 'مشكلة: ') + r[1])
            if r[0]:
                open_loc(r[1])
        self.bg_task(work, done)


class PdfInfoPage(Page):
    title = 'معلومات PDF'
    sub = 'الحجم والإصدار وعدد الصفحات. العدد تقريبي لو الملف مضغوط بطريقة خاصة.'

    def __init__(self, app):
        Page.__init__(self, app)
        c = card(self.body)
        c.pack(fill='both', expand=True)
        Btn(c, 'اختيار ملف PDF', self.pick, ACC, size=10).pack(anchor='e')
        self.out = tk.Text(c, height=10, font=(FONT, 12), bg=BG, fg=TXT, relief='flat', wrap='word')
        self.out.pack(fill='both', expand=True, pady=8)

    def pick(self):
        f = fd.askopenfilename(title='اختار PDF', filetypes=[('PDF', '*.pdf')])
        if f:
            self.show(f)

    def show(self, f):
        import gt_img as I
        self.out.delete('1.0', 'end')
        try:
            r = I.pdf_info(f)
            s = 'الملف: %s\nالحجم: %s\nالإصدار: %s\nعدد الصفحات: %s\nمشفّر: %s' % (os.path.basename(f), C.fmt_size(r['size']), r['version'], r['pages'], 'أيوه' if r['encrypted'] else 'لأ')
            if r['title']:
                s += '\nالعنوان: ' + r['title']
            if r.get('note'):
                s += '\n(%s)' % r['note']
        except ValueError as e:
            s = str(e)
        except Exception as e:
            s = 'فشل في قراءة الملف'
        self.out.insert('1.0', s)


# ================================================================ v2.2 pages: lucky wheel + QR
WHEEL_COLORS = ['#7c4dff', '#2d8cff', '#2ecc9a', '#ffb84d', '#ff5d73', '#19b5c9', '#c15bd8', '#8bc34a']


class WheelPage(Page):
    title = 'عجلة الحظ'
    sub = 'اكتب خياراتك (كل خيار في سطر) ودوّر العجلة. النتيجة عشوائية حقيقية.'

    def __init__(self, app):
        Page.__init__(self, app)
        self.rot = 90.0
        self.spinning = False
        self.opts = []
        self.last = -1
        main = tk.Frame(self.body, bg=BG)
        main.pack(fill='both', expand=True)
        side = card(main)
        side.pack(side='right', fill='y', padx=(12, 0))
        lbl(side, 'الخيارات', 11, TXT, True).pack(anchor='e')
        self.txt = tk.Text(side, width=24, height=11, font=(FONT, 11), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', wrap='none')
        self.txt.pack(pady=6, fill='y', expand=True)
        self.txt.insert('1.0', app.data.get('wheel_opts', 'أيوه\nلأ\nمش عارف'))
        self.txt.bind('<KeyRelease>', lambda e: self.opts_changed())
        self.rm = tk.IntVar(value=0)
        chk(side, 'شيل الفائز بعد كل لفة', self.rm).pack(anchor='e')
        self.go = Btn(side, 'لفّ العجلة', self.spin, ACC, size=13, padx=24, pady=8)
        self.go.pack(pady=8, fill='x')
        lbl(side, 'آخر النتائج', 9, SUB).pack(anchor='e')
        self.hist = lbl(side, '', 9, TXT, wraplength=190, justify='right')
        self.hist.pack(anchor='e')
        self.cv = tk.Canvas(main, width=400, height=400, bg=BG, highlightthickness=0)
        self.cv.pack(side='left', expand=True)
        self.res = lbl(self.body, '', 20, OK, True, bg=BG)
        self.res.pack(pady=(4, 0))
        self.items = []
        self.opts_changed()

    def on_hide(self):
        self.app.data['wheel_opts'] = self.txt.get('1.0', 'end-1c')

    def opts_changed(self):
        if self.spinning:
            return
        self.opts = W.parse_options(self.txt.get('1.0', 'end-1c'))
        self.draw()

    def draw(self):
        cv = self.cv
        cv.delete('all')
        self.items = []
        cx = cy = 200
        R = 175
        n = len(self.opts)
        if n < 2:
            cv.create_oval(cx - R, cy - R, cx + R, cy + R, fill=CARD, outline=CARD2, width=4)
            cv.create_text(cx, cy, text='اكتب خيارين على الأقل', fill=SUB, font=(FONT, 13))
            self.pointer()
            return
        w = 360.0 / n
        fs = 13 if n <= 8 else 11 if n <= 14 else 9
        for i, o in enumerate(self.opts):
            col = WHEEL_COLORS[i % len(WHEEL_COLORS)]
            if n % len(WHEEL_COLORS) == 1 and i == n - 1:
                col = '#5b6b9e'
            a = cv.create_arc(cx - R, cy - R, cx + R, cy + R, start=self.rot + i * w, extent=w, fill=col, outline=BG, width=2)
            t = cv.create_text(cx, cy, text=o if len(o) <= 14 else o[:13] + '…', fill='white', font=(FONT, fs, 'bold'))
            self.items.append((a, t))
        cv.create_oval(cx - 22, cy - 22, cx + 22, cy + 22, fill=BG, outline=CARD2, width=3, tags='hub')
        self.place_labels()
        self.pointer()

    def place_labels(self):
        n = len(self.opts)
        w = 360.0 / n
        for i, (a, t) in enumerate(self.items):
            self.cv.itemconfigure(a, start=self.rot + i * w)
            ang = math.radians(self.rot + (i + 0.5) * w)
            r = 175 * (0.66 if n <= 10 else 0.72)
            self.cv.coords(t, 200 + r * math.cos(ang), 200 - r * math.sin(ang))

    def pointer(self):
        self.cv.delete('ptr')
        self.cv.create_polygon(200, 14, 184, -8, 216, -8, fill=WARN, outline='', tags='ptr')
        self.cv.create_polygon(200, 34, 186, 4, 214, 4, fill=WARN, outline=BG, width=2, tags='ptr')

    def spin(self):
        if self.spinning:
            return
        n = len(self.opts)
        if n < 2:
            mb.showinfo('GOO', 'اكتب خيارين على الأقل (كل خيار في سطر).')
            return
        k, final = W.plan_spin(n, self.rot)
        self.k = k
        self.r0 = self.rot
        self.r1 = final
        self.t0 = time.time()
        self.dur = 4.2 + 0.6 * (n > 6)
        self.spinning = True
        self.go.enable(False)
        self.res.config(text='')
        self.step()

    def step(self):
        t = (time.time() - self.t0) / self.dur
        self.rot = self.r0 + (self.r1 - self.r0) * W.ease(t)
        self.place_labels()
        if t < 1.0:
            self.after(16, self.step)
            return
        self.rot = self.r1
        self.place_labels()
        self.spinning = False
        self.go.enable(True)
        win = self.opts[W.winner_at(len(self.opts), self.rot)]
        self.winner = win
        self.res.config(text=win)
        beep('work')
        h = self.app.data.setdefault('wheel_hist', [])
        h.insert(0, win)
        del h[10:]
        self.hist.config(text='\n'.join(h[:6]))
        if self.rm.get():
            ls = [o for o in self.txt.get('1.0', 'end-1c').split('\n') if o.strip() != win]
            self.txt.delete('1.0', 'end')
            self.txt.insert('1.0', '\n'.join(ls))
            self.after(900, self.opts_changed)
        self.app.dirty = True


class QrPage(Page):
    title = 'مولد QR'
    sub = 'اكتب نص أو رابط أو بيانات واي فاي. بيتولد على جهازك من غير إنترنت.'

    def __init__(self, app):
        Page.__init__(self, app)
        main = tk.Frame(self.body, bg=BG)
        main.pack(fill='both', expand=True)
        side = card(main)
        side.pack(side='right', fill='y', padx=(12, 0))
        self.mode = tk.StringVar(value='نص أو رابط')
        c = combo(side, ['نص أو رابط', 'شبكة واي فاي'], self.mode, 20)
        c.pack(anchor='e', pady=(0, 6))
        c.bind('<<ComboboxSelected>>', lambda e: self.swap())
        self.f_txt = tk.Frame(side, bg=CARD)
        self.txt = tk.Text(self.f_txt, width=30, height=7, font=(FONT, 11), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', wrap='word')
        self.txt.pack()
        self.txt.insert('1.0', 'https://')
        self.f_txt.pack(anchor='e')
        self.f_wifi = tk.Frame(side, bg=CARD)
        self.ssid = tk.StringVar()
        self.pwd = tk.StringVar()
        self.sec = tk.StringVar(value='WPA')
        lbl(self.f_wifi, 'اسم الشبكة', 9, SUB).pack(anchor='e')
        ent(self.f_wifi, self.ssid, 28).pack(ipady=4)
        lbl(self.f_wifi, 'كلمة السر', 9, SUB).pack(anchor='e')
        ent(self.f_wifi, self.pwd, 28).pack(ipady=4)
        combo(self.f_wifi, ['WPA', 'WEP', 'بدون'], self.sec, 10).pack(anchor='e', pady=4)
        r = tk.Frame(side, bg=CARD)
        r.pack(fill='x', pady=8)
        self.lv = tk.StringVar(value='M')
        combo(r, ['L', 'M', 'Q', 'H'], self.lv, 4).pack(side='right')
        lbl(r, 'التصحيح', 9, SUB).pack(side='right', padx=6)
        Btn(side, 'ولّد', self.gen, ACC, size=12, padx=24).pack(fill='x')
        Btn(side, 'حفظ PNG', self.save, CARD2, TXT, 10).pack(fill='x', pady=(6, 0))
        self.st = lbl(side, '', 9, SUB, wraplength=220, justify='right')
        self.st.pack(anchor='e', pady=4)
        self.cv = tk.Canvas(main, width=380, height=380, bg='white', highlightthickness=0)
        self.cv.pack(side='left', expand=True)
        self.M = None
        self.gen()

    def swap(self):
        if self.mode.get() == 'نص أو رابط':
            self.f_wifi.pack_forget()
            self.f_txt.pack(anchor='e')
        else:
            self.f_txt.pack_forget()
            self.f_wifi.pack(anchor='e')

    def payload(self):
        if self.mode.get() == 'نص أو رابط':
            return self.txt.get('1.0', 'end-1c').strip()
        return Q.wifi_string(self.ssid.get().strip(), self.pwd.get(), self.sec.get())

    def gen(self):
        self.cv.delete('all')
        try:
            self.M = Q.encode(self.payload(), self.lv.get())
        except ValueError as e:
            self.M = None
            self.st.config(text=str(e), fg=BAD)
            return
        n = len(self.M)
        s = max(2, 360 // (n + 8))
        off = (380 - s * n) // 2
        for r, row in enumerate(self.M):
            c = 0
            while c < n:
                if row[c]:
                    e = c
                    while e < n and row[e]:
                        e += 1
                    self.cv.create_rectangle(off + c * s, off + r * s, off + e * s, off + (r + 1) * s, fill='black', outline='black')
                    c = e
                else:
                    c += 1
        self.st.config(text='جاهز: %dx%d وحدة' % (n, n), fg=OK)

    def save(self):
        if not self.M:
            mb.showinfo('GOO', 'ولّد QR الأول.')
            return
        f = fd.asksaveasfilename(defaultextension='.png', filetypes=[('PNG', '*.png')], initialfile='qr.png')
        if f:
            try:
                Q.save_png(self.M, f)
                self.st.config(text='اتحفظ: ' + os.path.basename(f), fg=OK)
            except Exception:
                self.st.config(text='ما قدرتش أحفظ الصورة', fg=BAD)


# ================================================================ toolbox pages (table driven)
class BoxBase(Page):
    spec = None

    def __init__(self, app):
        cat, tid, title, desc, fn, params, hint, multi = self.spec
        self.title = title
        self.sub = desc
        Page.__init__(self, app)
        self.fn = fn
        self.vars = {}
        c = card(self.body)
        c.pack(fill='both', expand=True)
        if params:
            pr = tk.Frame(c, bg=CARD)
            pr.pack(fill='x', pady=(0, 8))
            for key, label, ch in params:
                v = tk.StringVar(value=ch[0])
                self.vars[key] = v
                if len(ch) == 1:
                    w = tk.Entry(pr, textvariable=v, width=8, font=(FONT, 11), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', justify='center')
                else:
                    w = combo(pr, ch, v, 22)
                w.pack(side='right', padx=(6, 0))
                lbl(pr, label, 10, SUB).pack(side='right', padx=(10, 0))
        lbl(c, 'المدخل', 10, SUB).pack(anchor='e')
        if multi:
            self.inp = tk.Text(c, height=7, font=(FONT, 11), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', wrap='word', undo=True)
            self.inp.pack(fill='both', expand=True, pady=(2, 8))
        else:
            self.inp = tk.Entry(c, font=(FONT, 13), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat')
            self.inp.pack(fill='x', pady=(2, 8), ipady=6)
            self.inp.bind('<Return>', lambda e: self.run())
        self.multi = multi
        if hint:
            self.put(hint)
        row = tk.Frame(c, bg=CARD)
        row.pack(fill='x')
        Btn(row, 'تنفيذ', self.run, ACC, size=11, padx=26).pack(side='right')
        Btn(row, 'نسخ النتيجة', self.cp, CARD2, TXT, 10, padx=14).pack(side='right', padx=6)
        Btn(row, 'مسح', self.clear, CARD2, TXT, 10, padx=14).pack(side='right')
        self.st = lbl(row, '', 10, SUB)
        self.st.pack(side='left')
        lbl(c, 'النتيجة', 10, SUB).pack(anchor='e', pady=(8, 0))
        self.out = tk.Text(c, height=8, font=(FONT, 11), bg=BG, fg=TXT, relief='flat', wrap='word')
        self.out.pack(fill='both', expand=True, pady=(2, 0))

    def put(self, s):
        if self.multi:
            self.inp.delete('1.0', 'end')
            self.inp.insert('1.0', s)
        else:
            self.inp.delete(0, 'end')
            self.inp.insert(0, s)

    def get_in(self):
        return self.inp.get('1.0', 'end-1c') if self.multi else self.inp.get()

    def set_out(self, s):
        self.out.config(state='normal')
        self.out.delete('1.0', 'end')
        self.out.insert('1.0', s)

    def run(self):
        try:
            r = self.fn(self.get_in(), dict((k, v.get()) for k, v in self.vars.items()))
            self.set_out(r)
            self.st.config(text='تم', fg=OK)
        except ValueError as e:
            self.set_out('')
            self.st.config(text=str(e), fg=BAD)
        except Exception as e:
            self.set_out('')
            self.st.config(text='خطأ في المدخل', fg=BAD)

    def cp(self):
        t = self.out.get('1.0', 'end-1c')
        if t:
            self.app.copy(t)
            self.st.config(text='اتنسخ', fg=OK)

    def clear(self):
        self.put('')
        self.set_out('')
        self.st.config(text='')


def box_cls(spec):
    return type('Box_' + spec[1], (BoxBase,), {'spec': spec})


BOX_CATS = ['نصوص', 'مطور', 'حاسبات', 'خصوصية', 'إنتاجية']
BOX_ITEMS = dict((c, []) for c in BOX_CATS)
for _s in B.TOOLS:
    BOX_ITEMS[_s[0]].append((_s[2], box_cls(_s)))


# ================================================================ app
NAV = [
    ('الصيانة', [('الرئيسية', Home), ('تنظيف الرام', RamPage), ('الملفات المؤقتة', JunkPage), ('العمليات', ProcPage),
                 ('خدمات ويندوز', SvcPage), ('بدء التشغيل', StartPage), ('معلومات الجهاز', SysPage)]),
    ('الملفات', [('منظم التحميلات', OrgPage), ('أكبر الملفات', BigPage), ('حجم الفولدرات', FolderPage), ('ملفات مكررة', DupPage),
                 ('فولدرات فاضية', EmptyPage), ('بحث عن ملفات', SearchPage), ('إعادة تسمية', RenamePage),
                 ('بصمة الملف', HashPage), ('ضغط وفك ZIP', ZipPage)]),
    ('أدوات', [('الآلة الحاسبة', CalcPage), ('محوّل الوحدات', UnitsPage), ('أدوات النصوص', TextPage), ('حاسبة التاريخ', DatePage),
               ('مولد كلمات السر', PassPage), ('سجل الحافظة', ClipPage), ('إيقاف الجهاز بموعد', ShutPage),
               ('اختصاراتي', LaunchPage), ('اختبار الكيبورد', KeyPage)]),
    ('المذاكرة', [('تايمر المذاكرة', TimerPage), ('وضع التركيز', FocusPage), ('النقاط والسلسلة', PointsPage), ('المهام', TasksPage),
                  ('عدّاد الامتحانات', ExamPage), ('حاسبة المعدل', GpaPage), ('ساعة إيقاف وعد', StopPage),
                  ('مواقيت الصلاة', PrayerPage), ('ملاحظات', NotesPage),
                  ('بطاقات المراجعة', FlashPage), ('متتبع المذاكرة', StudyPage), ('خطة أسبوعية', PlanPage)]),
    ('الألعاب', [('مراقبة الألعاب', GamePage), ('ملاحظات الألعاب', GameNotesPage), ('منع السهر والتنبيهات', CurfewPage)]),
    ('نصوص (تفصيلي)', BOX_ITEMS['نصوص']),
    ('مطور', BOX_ITEMS['مطور']),
    ('حاسبات', BOX_ITEMS['حاسبات']),
    ('خصوصية وأمان', BOX_ITEMS['خصوصية']),
    ('إنتاجية', BOX_ITEMS['إنتاجية']),
    ('صور و PDF', [(o[1], img_cls(o)) for o in GI.OPS] + [('صور إلى PDF', PdfMakePage), ('معلومات PDF', PdfInfoPage)]),
    ('أدوات إضافية', [('عجلة الحظ', WheelPage), ('مولد QR', QrPage)]),
    ('', [('عن البرنامج', AboutPage)]),
]
PAGES = [it for _g, items in NAV for it in items]


class App:
    def __init__(self, page=0, size=None, splash=False):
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
        ww, wh = min(980, sw - 20), min(660, sh - 70)
        root.geometry('%dx%d+%d+%d' % (ww, wh, max(0, (sw - ww) // 2), 5))
        root.minsize(min(840, sw - 20), min(560, sh - 70))
        if size:
            root.geometry('%dx%d+0+0' % size)
        try:
            root.iconbitmap(res_path('icon.ico'))
        except Exception:
            pass
        self.data = C.load_data()
        self.focus = {'on': False, 'end': 0.0, 'killed': 0, 'last': 0.0, 'acc': 0.0, 'msg': ''}
        self.live = set()
        self.t_game = time.time()
        self.t_cur = 0.0
        self.last_warn = 0.0
        self.dirty = False
        self.t_save = time.time()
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
        st.configure('TCombobox', fieldbackground=CARD2, background=CARD2, foreground=TXT, arrowcolor=SUB, bordercolor=CARD2,
                     lightcolor=CARD2, darkcolor=CARD2, selectbackground=CARD2, selectforeground=TXT)
        st.map('TCombobox', fieldbackground=[('readonly', CARD2)], foreground=[('readonly', TXT)],
               selectbackground=[('readonly', CARD2)], selectforeground=[('readonly', TXT)])
        root.option_add('*TCombobox*Listbox.background', CARD2)
        root.option_add('*TCombobox*Listbox.foreground', TXT)
        root.option_add('*TCombobox*Listbox.selectBackground', ACC)

        self.side = tk.Frame(root, bg=SIDE, width=214)
        self.side.pack(side='right', fill='y')
        self.side.pack_propagate(False)
        self.content = tk.Frame(root, bg=BG)
        self.content.pack(side='left', fill='both', expand=True)
        try:
            self.logo = tk.PhotoImage(file=res_path('logo.png'))
            tk.Label(self.side, image=self.logo, bg=SIDE).pack(pady=(12, 2))
        except Exception:
            self.logo = None
        tk.Label(self.side, text='GOO', bg=SIDE, fg=TXT, font=(FONT, 18, 'bold')).pack()
        tk.Label(self.side, text='الأدوات الذكية', bg=SIDE, fg=SUB, font=(FONT, 9)).pack(pady=(0, 6))
        tk.Label(self.side, text='تطوير: المصري Goo', bg=SIDE, fg=SUB, font=(FONT, 8)).pack(side='bottom', pady=6)
        self.q = tk.StringVar()
        se = tk.Entry(self.side, textvariable=self.q, font=(FONT, 10), bg=CARD2, fg=TXT, insertbackground=TXT, relief='flat', justify='right')
        se.pack(side='top', fill='x', padx=10, pady=(0, 6), ipady=4)
        self.q.trace('w', lambda *a: self.filt())
        self.sc = sc = tk.Canvas(self.side, bg=SIDE, highlightthickness=0, yscrollincrement=24)
        sc.pack(side='top', fill='both', expand=True)
        nav = tk.Frame(sc, bg=SIDE)
        self.nav = nav
        self.navwin = sc.create_window((0, 0), window=nav, anchor='nw')
        nav.bind('<Configure>', lambda e: sc.configure(scrollregion=sc.bbox('all')))
        sc.bind('<Configure>', lambda e: sc.itemconfigure(self.navwin, width=e.width))
        self.navs = []
        self.groups = []
        self.pages = []
        i = 0
        for gname, items in NAV:
            gl = None
            if gname:
                gl = tk.Label(nav, text=gname, bg=SIDE, fg=ACC, font=(FONT, 9, 'bold'), anchor='e', padx=14)
                gl.pack(fill='x', pady=(10, 1))
            self.groups.append((gl, []))
            for name, cls in items:
                f = tk.Frame(nav, bg=SIDE, cursor='hand2')
                f.pack(fill='x', pady=0)
                self.groups[-1][1].append((f, name))
                bar = tk.Frame(f, bg=SIDE, width=4)
                bar.pack(side='right', fill='y')
                l = tk.Label(f, text=name, bg=SIDE, fg=SUB, font=(FONT, 10), anchor='e', padx=12, pady=5)
                l.pack(side='right', fill='x', expand=True)
                for w in (f, l):
                    w.bind('<Button-1>', lambda e, i=i: self.show(i))
                    w.bind('<Enter>', lambda e, i=i: self.hov(i, True))
                    w.bind('<Leave>', lambda e, i=i: self.hov(i, False))
                self.navs.append((f, bar, l))
                self.pages.append(None)
                i += 1
        wheel = lambda e: sc.yview_scroll(int(-e.delta / 120) * 2, 'units')
        for w in [sc, nav] + list(nav.winfo_children()) + [x for c in nav.winfo_children() for x in c.winfo_children()]:
            w.bind('<MouseWheel>', wheel)
        root.bind('<Control-f>', lambda e: (se.focus_set(), se.select_range(0, 'end')))
        self.cur = -1
        self.show(page)
        root.protocol('WM_DELETE_WINDOW', self.close)
        if splash:
            self.do_splash()
        o = self.data.get('open_wav')
        if o and os.path.exists(o):
            C.play_wav(o)
        root.after(1000, self.bg)

    def filt(self):
        q = self.q.get().strip().lower()
        for gl, items in self.groups:
            if gl is not None:
                gl.pack_forget()
            for f, n in items:
                f.pack_forget()
        for gl, items in self.groups:
            vis = [f for f, n in items if not q or q in n.lower()]
            if not vis:
                continue
            if gl is not None:
                gl.pack(fill='x', pady=(10, 1))
            for f in vis:
                f.pack(fill='x', pady=0)
        self.sc.yview_moveto(0)

    def idx(self, cls):
        for i, (_n, c) in enumerate(PAGES):
            if c is cls:
                return i
        return 0

    def do_splash(self):
        root = self.root
        root.withdraw()
        sp = tk.Toplevel(root)
        sp.overrideredirect(True)
        sp.configure(bg=BG)
        w, h = 340, 200
        sp.geometry('%dx%d+%d+%d' % (w, h, (root.winfo_screenwidth() - w) // 2, (root.winfo_screenheight() - h) // 3))
        if self.logo:
            tk.Label(sp, image=self.logo, bg=BG).pack(pady=(26, 4))
        tk.Label(sp, text='GOO', bg=BG, fg=TXT, font=(FONT, 22, 'bold')).pack()
        tk.Label(sp, text='الأدوات الذكية', bg=BG, fg=SUB, font=(FONT, 11)).pack()

        def done():
            try:
                sp.destroy()
            except Exception:
                pass
            root.deiconify()
        sp.after(900, done)
        sp.update()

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
        nm = PAGES[i][0]
        if nm not in ('الرئيسية', 'عن البرنامج'):
            rc = self.data.setdefault('recent', [])
            if nm in rc:
                rc.remove(nm)
            rc.insert(0, nm)
            del rc[8:]
            self.dirty = True
        self.pages[i].on_show()
        try:
            self.root.update_idletasks()
            total = max(1, self.nav.winfo_height())
            y = f.winfo_y()
            top = self.sc.canvasy(0)
            vis = self.sc.winfo_height()
            if y < top or y + 40 > top + vis:
                self.sc.yview_moveto(max(0.0, (y - vis / 3.0) / total))
        except Exception:
            pass

    def save(self):
        return C.save_data(self.data)

    def copy(self, text):
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
        except Exception:
            pass

    # ---- background features (work from any page while the app is open)
    def focus_start(self, minutes):
        n = time.time()
        self.focus.update({'on': True, 'end': n + minutes * 60, 'killed': 0, 'last': 0.0, 'acc': n, 'msg': ''})

    def focus_stop(self, done):
        self.focus['on'] = False
        self.focus['msg'] = 'خلص التركيز. شغل ممتاز!' if done else 'خرجت من وضع التركيز.'
        self.save()
        if done:
            beep('work')
            self.root.bell()

    def play_warning(self):
        w = self.data.get('warn_wav')
        if not (w and os.path.exists(w) and C.play_wav(w)):
            beep('break')

    def streaks(self):
        days = set(d for d, v in self.data.get('sessions', {}).items() if v.get('n', 0) > 0)
        days |= set(d for d, m in self.data.get('focus', {}).items() if m >= 10)
        try:
            ds = sorted(datetime.date.fromisoformat(d) for d in days)
        except Exception:
            ds = []
        best = run = 0
        prev = None
        for d in ds:
            run = run + 1 if prev and (d - prev).days == 1 else 1
            best = max(best, run)
            prev = d
        t = datetime.date.today()
        cur = 0
        d = t if t in ds else t - datetime.timedelta(days=1)
        s = set(ds)
        while d in s:
            cur += 1
            d -= datetime.timedelta(days=1)
        return cur, max(best, self.data.get('best_streak', 0))

    def banner(self, text):
        try:
            b = tk.Toplevel(self.root)
            b.title('GOO')
            b.configure(bg=CARD)
            b.attributes('-topmost', True)
            b.geometry('420x150+%d+%d' % ((self.root.winfo_screenwidth() - 420) // 2, 60))
            tk.Label(b, text=text, bg=CARD, fg=TXT, font=(FONT, 14, 'bold'), wraplength=380, justify='center').pack(expand=True, padx=20, pady=(16, 6))
            Btn(b, 'تمام', b.destroy, ACC, size=11).pack(pady=(0, 14))
        except Exception:
            pass

    def bg(self):
        now = time.time()
        try:
            f = self.focus
            if f['on']:
                if now >= f['end']:
                    self.focus_stop(True)
                else:
                    if now - f['last'] >= 2 and self.data.get('block'):
                        f['last'] = now
                        for pid, nm in C.find_pids(self.data['block']):
                            ok, _m = C.kill_process(pid, nm)
                            if ok:
                                f['killed'] += 1
                    if now - f['acc'] >= 60:
                        f['acc'] = now
                        fm = self.data.setdefault('focus', {})
                        fm[today_str()] = fm.get(today_str(), 0) + 1
                        self.dirty = True
            games = self.data.get('games')
            if games and now - self.t_game >= 5:
                dt = min(15.0, now - self.t_game)
                self.t_game = now
                live = set(nm.lower() for _p, nm in C.find_pids(games))
                self.live = live
                if live:
                    gs = self.data.setdefault('gsec', {}).setdefault(today_str(), {})
                    for g in live:
                        gs[g] = gs.get(g, 0) + dt
                    self.dirty = True
            elif not games:
                self.live = set()
            if now - self.t_cur >= 30:
                self.t_cur = now
                d = self.data.get('curfew')
                if d and d.get('on'):
                    n = datetime.datetime.now()
                    nm_ = n.hour * 60 + n.minute
                    s_, e_ = d['h'] * 60 + d['m'], d['eh'] * 60
                    inwin = (nm_ >= s_ or nm_ < e_) if s_ > e_ else (s_ <= nm_ < e_ if s_ < e_ else False)
                    if inwin and now - self.last_warn >= d.get('every', 10) * 60:
                        self.last_warn = now
                        self.play_warning()
                        self.banner('الوقت اتأخر. روّح نام وكمّل بكرة بدماغ فايقة.')
            if self.dirty and now - self.t_save >= 60:
                self.t_save = now
                self.dirty = False
                self.save()
        except Exception:
            import traceback
            C.log_crash(traceback.format_exc())
        self.root.after(1000, self.bg)

    def close(self):
        try:
            p = self.pages[self.idx(TimerPage)]
            if p is not None:
                p.apply_cfg()
            n = self.pages[self.idx(NotesPage)]
            if n is not None:
                self.data['notes'] = n.t.get('1.0', 'end-1c')
            self.save()
        except Exception:
            pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def today_str():
    return datetime.date.today().isoformat()


def main():
    page = 0
    size = None
    explicit = False
    a = sys.argv[1:]
    for i, x in enumerate(a):
        try:
            if x == '--page':
                page = int(a[i + 1])
                explicit = True
            elif x == '--size':
                size = tuple(int(v) for v in a[i + 1].split('x'))
        except Exception:
            pass
    try:
        App(page, size, splash=not explicit).run()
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
        print('selftest ok', t > 0, len(C.list_processes()) > 0, len(PAGES))
        sys.exit(0)
    main()
