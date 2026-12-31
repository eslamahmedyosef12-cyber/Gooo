#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /studentstreak (سلسلة النشاط) + /examkitimport (شنطة دفعة) — كوريو.

    python tests/studentstreak_examkitimport_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ssk-")
os.environ["DB_PATH"] = str(Path(TMP) / "ssk.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 360501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش نشاط
    txt = plus.activity_streak_text(U)
    check("مفيش نشاط: رسالة", "مفيش نشاط مسجل" in txt, txt[:200])
    d = plus.activity_streak(U)
    check("السلسلة صفر", d["cur"] == 0 and d["days"] == 0, d)
    check("النهارده مش نشط", d["today"] is False, d)

    # ---------- ٢) نشاط النهارده وامبارح
    ts = plus.now().strftime("%Y-%m-%d %H:%M:%S")
    y = (t - dt.timedelta(days=1)).isoformat()
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (U, "qotd", "ok", ts))
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (U, "qotd", "ok", y + " 10:00:00"))
    d = plus.activity_streak(U)
    check("سلسلة ٢", d["cur"] == 2, d)
    check("أيام ٢", d["days"] == 2, d)
    check("النهارده نشط", d["today"] is True, d)

    txt = plus.activity_streak_text(U)
    check("النص فيه السلسلة", "سلسلتك دلوقتي" in txt, txt[:300])
    check("النص فيه أمان", "في أمان" in txt, txt[:400])

    # ---------- ٣) فجوة تكسر السلسلة
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (U, "qotd", "ok", (t - dt.timedelta(days=4)).isoformat() + " 09:00:00"))
    d = plus.activity_streak(U)
    check("السلسلة لسه ٢", d["cur"] == 2, d)
    check("أطول سلسلة ٢", d["best"] == 2, d)

    # ---------- ٤) النهارده مش نشط
    V = 360502
    db.register_user(V, "مريم", "تالتة ثانوي", "معهد", "01000000002")
    db.touch_student(V, "مريم", "مريم")
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (V, "qotd", "ok", y + " 11:00:00"))
    d = plus.activity_streak(V)
    check("مريم: سلسلة يوم واحد", d["cur"] == 1, d)
    check("مريم: النهارده لأ", d["today"] is False, d)
    txt = plus.activity_streak_text(V)
    check("النص بيحث على النشاط", "لسه مفيش نشاط" in txt, txt[:400])

    # ---------- ٥) شنطة دفعة واحدة
    ok, msg = plus.kit_import(U, "")
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.kit_import(U, "كوباية شاي | ساعة يد")
    check("حاجتين اتضافوا", ok is True and "<b>2</b>" in msg, msg)
    items = [it["t"] for it in plus.kit_items(U)]
    check("الحاجات في الشنطة", "كوباية شاي" in items and "ساعة يد" in items, items)
    check("الرسالة فيها الناقص", "ناقص في الشنطة" in msg, msg)

    ok, msg = plus.kit_import(U, "كوباية شاي | ساعة يد")
    check("كله موجود مرفوض", ok is False, msg)
    ok, msg = plus.kit_import(U, "كوباية شاي | مقلمة")
    check("المختلط بيضيف الجديد", ok is True and "<b>1</b>" in msg, msg)
    check("مقلمة اتضافت", "مقلمة" in [it["t"] for it in plus.kit_items(U)],
          plus.kit_items(U))

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
