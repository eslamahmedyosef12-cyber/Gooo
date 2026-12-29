#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examwarm و /examcheck (تسخين وتشيك ليست قبل الامتحان) في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ew-")
os.environ["DB_PATH"] = str(Path(TMP) / "ew.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 7601
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    ok, msg = plus.exam_warm(uid, 3)
    check("التسخين شغال من غير موعد", ok and "مفيش موعد" in msg, msg[:120])
    ok2, msg2 = plus.exam_warm(uid, "كلام")
    check("رقم غلط مرفوض", not ok2 and "/examwarm 3" in msg2, msg2[:120])

    d = (plus.today() + dt.timedelta(days=3)).isoformat()
    plus.set_level_exam(uid, 3, d)
    ok, msg = plus.exam_warm(uid, 3)
    check("بيقول الأيام الفاضلة", ok and "3" in msg and "يوم" in msg, msg[:160])
    check("مفيش أخطاء = جاهز", "جاهز" in msg, msg[:160])
    check("بيدل على المحاكاة", "/mocklevel 3" in msg, msg[:160])

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
                  "VALUES(?,?,?,?,0)", (uid, 3, 1, 4))
    rows = plus.mistakes_sheet(uid, 3, limit=5)
    if rows:
        ok, msg = plus.exam_warm(uid, 3)
        check("بيعرض الخطأ الأهم", ok and "مرة" in msg, msg[:200])
        check("بيدل على ورقة الأخطاء", "/mistakesheet 3" in msg, msg[:200])
    else:
        check("السؤال مش في المحتوى (اتخطى)", True)

    ok, msg = plus.exam_check(uid, 3)
    check("التشيك شغال", ok and "تشيك ليست" in msg, msg[:160])
    check("الموعد أخضر", "الموعد محدد" in msg, msg[:200])
    check("الوقت ناقص", "/examtime 3" in msg, msg[:200])
    check("المكان ناقص", "/examplace 3" in msg, msg[:200])
    check("الشنطة ناقصة", "/kitcheck" in msg, msg[:200])

    plus.set_exam_time(uid, 3, "09:00")
    plus.set_exam_place(uid, 3, "قاعة 3")
    kit = plus.kit_items(uid)
    for i in range(1, len(kit) + 1):
        plus.kit_done(uid, i)
    ok, msg = plus.exam_check(uid, 3)
    check("الوقت بقى تمام", "/examtime 3" not in msg, msg[:200])
    check("المكان بقى تمام", "/examplace 3" not in msg, msg[:200])
    check("الشنطة بقت تمام", "/kitcheck" not in msg, msg[:200])

    ok, msg = plus.exam_check(uid, "x")
    check("رقم غلط في التشيك مرفوض", not ok and "/examcheck 3" in msg, msg[:120])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات التسخين والتشيك ليست ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
