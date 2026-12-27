#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بتذاكر امتى /latenight (كوريو).

    python tests/latenight_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ln-")
os.environ["DB_PATH"] = str(Path(TMP) / "ln.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399501


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_event(kind, ts):
    plus._exec("INSERT INTO px_events(user_id, kind, data, ts) VALUES(?,?,?,?)",
               (A, kind, "", ts))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "رنا٤١", "أولى ثانوي", "معهد", "01000000034")
    db.touch_student(A, "رنا٤١", "رنا٤١")

    today = plus.today()

    d = plus.activity_hours(A)
    check("مفيش نشاط", d["total"] == 0, d)
    txt = plus.latenight_text(A)
    check("رسالة فاضية", "مفيش نشاط مسجل" in txt, txt[:150])

    # نشاط نهاري بس
    for h in (9, 10, 14, 16, 20):
        add_event("mock_start", "%sT%02d:00:00" % (today.isoformat(), h))
    d = plus.activity_hours(A)
    check("٥ أحداث", d["total"] == 5, d)
    check("صبح ٢", d["buckets"]["صبح (٦-١٢)"] == 2, d["buckets"])
    check("ضهر ٢", d["buckets"]["ضهر (١٢-٦)"] == 2, d["buckets"])
    check("مغرب ١", d["buckets"]["مغرب (٦-١٠)"] == 1, d["buckets"])
    check("ليل ٠", d["buckets"]["ليل (١٠-٦)"] == 0, d["buckets"])
    check("سهر ٠", d["late"] == 0, d)
    txt = plus.latenight_text(A)
    check("بيقول عادة كويسة", "عادة كويسة" in txt, txt[:400])
    check("فيه الفترات", "صبح" in txt and "ليل" in txt, txt[:400])

    # سهر كتير
    for h in (23, 0, 1, 2):
        add_event("q", "%sT%02d:00:00" % (today.isoformat(), h))
    d = plus.activity_hours(A)
    check("٩ أحداث", d["total"] == 9, d)
    check("ليل ٤", d["buckets"]["ليل (١٠-٦)"] == 4, d["buckets"])
    check("سهر ٤", d["late"] == 4, d)
    check("نسبة السهر ٤٤", d["late_pct"] == 44, d["late_pct"])
    txt = plus.latenight_text(A)
    check("تحذير السهر", "بعد ١١ بالليل" in txt, txt[:500])
    check("فيه أكتر وقت", "أكتر وقت بتشتغل فيه" in txt, txt[:600])

    # الأحداث القديمة مش بتتحسب
    old = (today - plus.dt.timedelta(days=20)).isoformat()
    add_event("q", old + "T23:00:00")
    d = plus.activity_hours(A)
    check("القديم مستبعد", d["total"] == 9, d["total"])
    d30 = plus.activity_hours(A, 30)
    check("٣٠ يوم بيجيب القديم", d30["total"] == 10, d30["total"])

    h = plus.help_lines()
    check("الدليل فيه latenight", "/latenight" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات بتذاكر-امتى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
