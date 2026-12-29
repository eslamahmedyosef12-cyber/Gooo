#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examsheet و /examnote في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-es2-")
os.environ["DB_PATH"] = str(Path(TMP) / "es2.db")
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
    uid = 8041
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    td = plus.today()

    txt = plus.exam_note_text(uid)
    check("من غير ملاحظات بيقول", "مفيش ملاحظات" in txt, txt[:140])

    ok, msg = plus.exam_note_set(uid, 2, "متنساش تراجع الوضوء")
    check("اتسجلت الملاحظة", ok, msg[:120])
    check("بترجع", plus.exam_note_get(uid, 2) == "متنساش تراجع الوضوء",
          plus.exam_note_get(uid, 2))
    txt = plus.exam_note_text(uid)
    check("النص فيه الملاحظة", "الوضوء" in txt, txt[:200])
    txt2 = plus.exam_note_text(uid, 2)
    check("ملاحظة مستوى واحد", "الوضوء" in txt2, txt2[:200])

    ok, msg = plus.exam_note_set(uid, 2, "")
    check("اتشالت", ok and plus.exam_note_get(uid, 2) == "", msg[:120])
    ok2, _m2 = plus.exam_note_set(uid, "x", "نص")
    check("رقم غلط مرفوض", not ok2, _m2[:80])

    # ورقة المراجعة
    path, info = plus.exam_sheet(uid, 1)
    check("الورقة اتعملت", bool(path) and os.path.exists(path), info)
    check("اسم الورقة", info == "exam_sheet_1.txt", info)

    plus.exam_note_set(uid, 1, "ركز على الفروض")
    plus.set_level_exam(uid, 1, (td + dt.timedelta(days=2)).isoformat())
    plus.set_exam_time(uid, 1, "08:30")
    plus._ensure_lesson_notes()
    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_lesson_notes(user_id,level,lesson,note,updated) "
                  "VALUES(?,?,?,?,?)", (uid, 1, 1, "ملاحظة درس مهمة", td.isoformat()))
    path2, _i2 = plus.exam_sheet(uid, 1)
    body = Path(path2).read_text(encoding="utf-8")
    check("فيه المستوى", "المستوى 1" in body, body[:120])
    check("فيه الملاحظة الحرة", "الفروض" in body, body[:400])
    check("فيه ملاحظة الدرس", "ملاحظة درس مهمة" in body, body[:600])
    check("فيه الوقت", "08:30" in body, body[:300])
    check("فيه الشنطة", "الشنطة" in body, body[-400:])

    path3, info3 = plus.exam_sheet(uid, "x")
    check("رقم غلط مرفوض", path3 is None, info3)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ورقة المراجعة وملاحظة الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
