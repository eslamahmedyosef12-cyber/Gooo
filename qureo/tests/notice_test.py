#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notice (لوحة إعلانات الفصل) + /mooddel (مسح طاقة غلط)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-notice-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8827029


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب إعلان", "الثالث الثانوي", "الأزهر", "01000000100")
    db.touch_student(UID, "طالب إعلان", "طالب إعلان")
    ds = plus.today().isoformat()

    # ---------- ١) مفيش إعلان
    check("مفيش إعلان", plus.notice_get() is None)
    txt = plus.notice_text()
    check("نص فاضي للطالب", "مفيش إعلان دلوقتي" in txt, txt[:200])
    txt_o = plus.notice_text(True)
    check("نص فاضي للمشرف", "/notice" in txt_o, txt_o[:250])

    # ---------- ٢) نشر إعلان
    ok, msg = plus.notice_set("مراجعة بكرة الساعة ٦")
    check("الإعلان اتنشر", ok, msg)
    n = plus.notice_get()
    check("الإعلان محفوظ", n and n["t"] == "مراجعة بكرة الساعة ٦", n)
    check("تاريخ النشر", n["d"] == ds, n)
    bad, _ = plus.notice_set("   ")
    check("إعلان فاضي مرفوض", not bad)

    txt = plus.notice_text()
    check("الطالب شايف الإعلان", "مراجعة بكرة" in txt, txt[:300])
    check("الطالب مش شايف أمر المسح", "/notice clear" not in txt, txt[:300])
    txt_o = plus.notice_text(True)
    check("المشرف شايف أمر المسح", "/notice clear" in txt_o, txt_o[:400])

    # ---------- ٣) مسح الإعلان
    check("اتمسح", plus.notice_clear() is True)
    check("مفيش إعلان بعد المسح", plus.notice_get() is None)
    check("مسح تاني مفيش حاجة", plus.notice_clear() is False)

    # ---------- ٤) مسح تسجيل الطاقة
    bad2, _ = plus.mood_delete(UID)
    check("مفيش طاقة", not bad2)
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UID, ds, 4, "", ds + " 08:00:00"))
    ok3, msg3 = plus.mood_delete(UID)
    check("الطاقة اتمسحت", ok3, msg3)
    check("مفيش صف", plus._scalar("SELECT COUNT(*) FROM px_mood WHERE user_id=?", (UID,)) == 0)

    yday = (plus.today() - dt.timedelta(days=1)).isoformat()
    plus._exec("INSERT OR REPLACE INTO px_mood(user_id,day,mood,note,ts) VALUES(?,?,?,?,?)",
               (UID, yday, 2, "", yday + " 08:00:00"))
    ok4, _ = plus.mood_delete(UID, yday)
    check("مسح يوم محدد", ok4)
    bad3, _ = plus.mood_delete(UID, "مش تاريخ")
    check("تاريخ غلط مرفوض", not bad3)

    # ---------- ٥) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر notice مسجل", "notice" in names)
    check("أمر mooddel مسجل", "mooddel" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات لوحة الإعلانات ومسح الطاقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
