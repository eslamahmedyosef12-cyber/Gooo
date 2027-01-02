#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classtime (دقايق الفصل) + /timefit (دقايقك مقابل الفصل) — كوريو.

    python tests/classtime_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ct-")
os.environ["DB_PATH"] = str(Path(TMP) / "ct.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 396511
U2 = 396512
U3 = 396513


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000066")
    db.touch_student(U, "يوسف", "يوسف")
    db.register_user(U2, "سارة", "تالتة ثانوي", "معهد", "01000000067")
    db.touch_student(U2, "سارة", "سارة")
    db.register_user(U3, "أحمد", "تالتة ثانوي", "معهد", "01000000068")
    db.touch_student(U3, "أحمد", "أحمد")
    t = plus.today()

    # ---------- ١) مفيش دقايق
    b = plus.class_time_rows(7)
    check("١ فاضي", b["rows"] == [], b)
    check("١ طلبة", b["students"] == 3, b)
    check("١ نشطين", b["active"] == 0, b)
    txt = plus.class_time_text(7)
    check("١ العنوان", "دقايق مذاكرة الفصل" in txt, txt[:80])
    check("١ مفيش", "مفيش دقايق" in txt, txt)

    # ---------- ٢) دقايق لطلاب
    plus.note_event(U, "study_minutes", "60")
    plus.note_event(U, "study_minutes", "30")
    plus.note_event(U2, "study_minutes", "45")
    b = plus.class_time_rows(7)
    check("٢ صفين", len(b["rows"]) == 2, b)
    check("٢ الأول", b["rows"][0][0] == U, b["rows"])
    check("٢ دقايق الأول", b["rows"][0][1] == 90, b["rows"])
    check("٢ الإجمالي", b["total"] == 135, b)
    check("٢ نشطين", b["active"] == 2, b)
    txt = plus.class_time_text(7)
    check("٢ الاسم", "يوسف" in txt, txt)
    check("٢ ساعة", "ساعة" in txt, txt)
    check("٢ الساكت", "مفيش له دقايق" in txt, txt)

    # ---------- ٣) دقايق قديمة بره النافذة
    old_ts = (t - dt.timedelta(days=20)).isoformat() + " 12:00:00"
    plus._exec("INSERT INTO px_events(user_id, kind, data, ts) VALUES (?,?,?,?)",
               (U3, "study_minutes", "300", old_ts))
    b = plus.class_time_rows(7)
    check("٣ بره النافذة", b["total"] == 135, b)
    b30 = plus.class_time_rows(30)
    check("٣ في النافذة الكبيرة", b30["total"] == 435, b30)

    # ---------- ٤) دقايقك مقابل الفصل
    f = plus.time_fit(U, 7)
    check("٤ دقايقي", f["mine"] == 90, f)
    check("٤ المتوسط", abs(f["avg"] - 45.0) < 0.01, f)
    check("٤ ترتيبي", f["rank"] == 1, f)
    check("٤ الفرق", f["diff"] == 100, f)
    txt = plus.time_fit_text(U, 7)
    check("٤ العنوان", "دقايقك مقابل الفصل" in txt, txt[:80])
    check("٤ فوق", "فوق المتوسط" in txt, txt)
    check("٤ الترتيب", "ترتيبك" in txt, txt)

    # ---------- ٥) طالب تحت المتوسط
    f2 = plus.time_fit(U2, 7)
    check("٥ دقايق سارة", f2["mine"] == 45, f2)
    check("٥ ترتيبها", f2["rank"] == 2, f2)
    txt = plus.time_fit_text(U2, 7)
    check("٥ تحت", "تحت المتوسط" in txt or "فوق المتوسط" in txt, txt)

    # ---------- ٦) طالب مفيش له دقايق
    f3 = plus.time_fit(U3, 7)
    check("٦ صفر", f3["mine"] == 0, f3)
    check("٦ مفيش ترتيب", f3["rank"] is None, f3)
    txt = plus.time_fit_text(U3, 7)
    check("٦ ابدأ", "ابدأ النهارده" in txt, txt)

    # ---------- ٧) الأوامر
    cmds = set()
    for h in plus.command_handlers():
        cmds.update(h.commands)
    check("٧ classtime", "classtime" in cmds, "")
    check("٧ timefit", "timefit" in cmds, "")
    check("٧ القديم", "classduel" in cmds, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
