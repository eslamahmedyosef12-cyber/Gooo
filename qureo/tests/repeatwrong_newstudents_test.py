#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسئلة غلطتها أكتر من مرة /repeatwrong + الطلاب الجدد /newstudents (كوريو).

    python tests/repeatwrong_newstudents_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rw-")
os.environ["DB_PATH"] = str(Path(TMP) / "rw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210601
B = 210602
C = 210603


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "رنا"), (B, "زياد"), (C, "مريم")):
        db.register_user(uid, name, "ثالثة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- أسئلة غلطتها أكتر من مرة
    check("من غير تكرار", "مفيش سؤال اتكرر" in plus.repeat_wrong_text(A),
          plus.repeat_wrong_text(A)[:200])

    for lv, qi, hits, mastered in ((1, 4, 3, 0), (1, 7, 2, 1), (2, 2, 5, 0), (2, 9, 1, 0)):
        plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered) VALUES(?,?,?,?,?)",
                   (A, lv, qi, hits, mastered))

    check("٣ أسئلة متكررة", plus.repeat_wrong_total(A) == 3, plus.repeat_wrong_total(A))
    rows = plus.repeat_wrong_rows(A)
    check("الترتيب بالأكتر تكرار", rows[0]["hits"] == 5 and rows[0]["qidx"] == 2, rows[0])
    check("اللي مرة واحدة مش موجود", not any(r["hits"] == 1 for r in rows), rows)
    check("حالة الإصلاح صح", [r for r in rows if r["qidx"] == 7][0]["mastered"] is True, rows)

    txt = plus.repeat_wrong_text(A)
    check("النص فيه العدد", "3" in txt, txt[:300])
    check("النص فيه المفتوح", "مفتوح" in txt, txt[:400])
    check("النص فيه أصعب سؤال", "أصعب سؤال" in txt, txt[:600])
    check("النص فيه mmock", "mmock" in txt, txt[:700])

    # ---------- الطلاب الجدد
    old = (td - dt.timedelta(days=20)).isoformat()
    plus._exec("UPDATE registrations SET created=? WHERE user_id=?", (old + " 10:00:00", B))
    txt = plus.new_students_text(7)
    check("الطالب القديم مش في القائمة", "زياد" not in txt, txt[:400])
    check("الطالب الجديد في القائمة", "رنا" in txt or "مريم" in txt, txt[:400])

    rows = plus.new_students(7)
    names = [r["name"] for r in rows]
    check("قائمة الجدد فيها الاتنين", len(rows) == 2 and "زياد" not in names, names)
    check("عمر التسجيل يوم أو صفر", all(r["age"] in (0, 1) for r in rows), rows)
    check("مفيش دروس لسه", all(r["lessons"] == 0 for r in rows), rows)

    plus._exec("INSERT INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
               (A, 1, 1, "%s 12:00:00" % td.isoformat()))
    plus._exec("INSERT INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
               (A, 1, 2, "%s 12:00:00" % td.isoformat()))
    rows = plus.new_students(7)
    mine = [r for r in rows if r["uid"] == A][0]
    check("دروس الطالب الجديد ٢", mine["lessons"] == 2, mine)

    txt = plus.new_students_text(7)
    check("النص فيه عدد المسجلين", "سجلوا" in txt, txt[:300])
    check("النص فيه تحذير من اللي ما بدأوش", "لسه ما فتحوش" in txt, txt[:500])

    txt = plus.new_students_text(1)
    check("آخر يوم فيه الطلاب", "سجلوا" in txt or "مفيش تسجيل" in txt, txt[:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الأسئلة المتكررة والطلاب الجدد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
