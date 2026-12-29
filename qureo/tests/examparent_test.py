#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examparent و /examkitfile في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ep-")
os.environ["DB_PATH"] = str(Path(TMP) / "ep.db")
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
    uid = 7981
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    ok, msg = plus.exam_parent(uid, 3)
    check("من غير موعد مرفوض", not ok and "/examdate 3" in msg, msg[:120])

    plus.set_level_exam(uid, 3, (plus.today() + dt.timedelta(days=4)).isoformat())
    ok, msg = plus.exam_parent(uid, 3)
    check("الرسالة اتظبطت", ok and "رسالة للأهل" in msg, msg[:200])
    check("فيها الأيام", "بعد 4 يوم" in msg, msg[:200])
    check("فيها الشنطة", "الشنطة" in msg, msg[:400])

    plus.set_exam_time(uid, 3, "09:00")
    plus.set_exam_place(uid, 3, "قاعة 3")
    ok, msg = plus.exam_parent(uid, 3)
    check("فيها الوقت", "09:00" in msg, msg[:400])
    check("فيها المكان", "قاعة 3" in msg, msg[:400])

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
                  "VALUES(?,?,?,?,0)", (uid, 3, 1, 2))
    ok, msg = plus.exam_parent(uid, 3)
    check("فيها الأخطاء", "غلطة" in msg, msg[:500])

    ok, msg = plus.exam_parent(uid, "x")
    check("رقم غلط مرفوض", not ok, msg[:100])

    path, info = plus.exam_kit_file(uid)
    check("الملف اتعمل", bool(path) and os.path.exists(path), info)
    check("اسم الملف", info == "exam_kit.txt", info)
    if path:
        body = Path(path).read_text(encoding="utf-8")
        check("فيه مستوى 3", "مستوى 3" in body, body[:200])
        check("فيه الوقت", "09:00" in body, body[:300])
        check("فيه الشنطة", "الشنطة" in body, body[:600])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات رسالة الأهل وملف الشنطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
