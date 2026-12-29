#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notesstale و /mockplan في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ns-")
os.environ["DB_PATH"] = str(Path(TMP) / "ns.db")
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
    uid = 7901
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    txt = plus.stale_notes_text(uid)
    check("من غير ملاحظات بيقول", "مفيش ملاحظات قديمة" in txt, txt[:140])

    plus._ensure_lesson_notes()
    with plus.db.connection() as c:
        old = (plus.today() - dt.timedelta(days=40)).isoformat()
        c.execute("INSERT OR REPLACE INTO px_lesson_notes(user_id,level,lesson,note,updated) "
                  "VALUES(?,?,?,?,?)", (uid, 2, 1, "ملاحظة قديمة", old))
        c.execute("INSERT OR REPLACE INTO px_lesson_notes(user_id,level,lesson,note,updated) "
                  "VALUES(?,?,?,?,?)", (uid, 2, 2, "ملاحظة جديدة", plus.today().isoformat()))

    rows = plus.stale_notes(uid)
    check("لقى القديمة بس", len(rows) == 1, rows)
    check("المستوى صح", rows[0]["lv"] == 2, rows)
    check("الدرس صح", rows[0]["lesson"] == 1, rows)
    txt = plus.stale_notes_text(uid)
    check("النص فيه الملاحظة", "ملاحظة قديمة" in txt, txt[:200])

    plus.set_level_exam(uid, 2, (plus.today() + dt.timedelta(days=4)).isoformat())
    rows = plus.stale_notes(uid)
    check("بيشوف الامتحان القريب", rows[0]["days_left"] == 4, rows[0])
    txt = plus.stale_notes_text(uid)
    check("بيقول الامتحان بعد كام", "الامتحان بعد 4 يوم" in txt, txt[:300])

    ok, msg = plus.mock_plan(uid, 5)
    check("مستوى من غير موعد مرفوض", not ok and "/examdate 5" in msg, msg[:120])
    ok, msg = plus.mock_plan(uid, 2)
    check("الجدول اتظبط", ok and "الجدول المقترح" in msg, msg[:200])
    check("فاضل 4 أيام", "فاضل <b>4</b> يوم" in msg, msg[:200])
    check("بيطلب محاكاة", "/mocklevel 2" in msg, msg[:300])

    ok, msg = plus.mock_plan(uid, "كلام")
    check("رقم غلط مرفوض", not ok, msg[:100])

    plus.set_level_exam(uid, 3, (plus.today() - dt.timedelta(days=2)).isoformat())
    ok, msg = plus.mock_plan(uid, 3)
    check("موعد فات مرفوض", not ok and "فات" in msg, msg[:140])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الملاحظات القديمة وجدول المحاكاة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
