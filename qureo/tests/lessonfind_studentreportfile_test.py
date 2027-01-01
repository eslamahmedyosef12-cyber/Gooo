#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /lessonfind (بحث في الدروس) + /studentreportfile (تقرير طالب) — كوريو.

    python tests/lessonfind_studentreportfile_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lsf-")
os.environ["DB_PATH"] = str(Path(TMP) / "lsf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371501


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

    # ---------- ١) بحث في الدروس: كلمة قصيرة
    txt = plus.lesson_search_text("a")
    check("بحث: فيه العنوان", "بحث في الدروس" in txt, txt[:200])
    check("بحث: كلمة قصيرة", "كلمتين على الأقل" in txt, txt[:300])
    check("بحث: نتيجته فاضية", plus.lesson_search("a") == [], plus.lesson_search("a"))

    # ---------- ٢) بحث في الدروس: كلمة موجودة
    title, pts = plus.lesson_points(1, 1)
    check("الدرس ١-١ ليه عنوان", bool(title), title)
    word = str(title).split()[0] if title else ""
    rows = plus.lesson_search(word, 8)
    check("بحث: لقى نتيجة", bool(rows), (word, rows[:2]))
    if rows:
        check("بحث: النتيجة فيها المستوى والدرس", "lv" in rows[0] and "lesson" in rows[0], rows[0])
        check("بحث: فيه مقتطف", bool(rows[0]["snippet"]), rows[0])
    txt = plus.lesson_search_text(word, 8)
    check("بحث: النص فيه العنوان", "بحث في الدروس" in txt, txt[:200])
    check("بحث: النص فيه عدد النتايج", "عدد النتايج" in txt, txt[:800])
    check("بحث: النص فيه أمر الملخص", "/lessonrecap" in txt, txt[:900])

    # ---------- ٣) بحث في الدروس: كلمة مش موجودة
    txt = plus.lesson_search_text("zzzzqqq", 8)
    check("بحث: مفيش نتايج", "مفيش نتايج" in txt, txt[:300])
    check("بحث: توجيه للفهرس", "/lessonmap" in txt, txt[:400])

    # ---------- ٤) تقرير طالب: اسم مش موجود
    path, info = plus.student_report_file("مش_موجود_خالص")
    check("تقرير: اسم غلط", path is None, info)
    check("تقرير: توجيه للروستر", "/roster" in info, info)

    # ---------- ٥) تقرير طالب: طالب موجود
    db.mark_lesson(U, 3, 1)
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
               (U, 3, 0, 1))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 2, 1, 0, t.isoformat()))
    plus._ensure_attend()
    sess = "%s 10:00:00.000" % t.isoformat()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)", (sess, U, sess[:19]))
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=3)).isoformat())
    path, info = plus.student_report_file("يوسف")
    check("تقرير: اتجهّز", bool(path), info)
    check("تقرير: اسم الملف", info == "student-report.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("تقرير: فيه الاسم", "يوسف" in body, body[:200])
    check("تقرير: فيه التاريخ", t.isoformat() in body, body[:200])
    check("تقرير: فيه المستوى 3", "م3 — دروس 1/" in body, body[:400])
    check("تقرير: فيه الدقة", "دقة 100%" in body, body[:400])
    check("تقرير: فيه الحضور", "الحضور: 1 من 1 حصة" in body, body[:500])
    check("تقرير: فيه الأخطاء", "الأخطاء المفتوحة: 1" in body, body[:600])
    check("تقرير: فيه الامتحان", "فاضل 3 يوم" in body, body[:700])

    # ---------- ٦) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر lessonfind متسجل", plus.cmd_lessonfind in cbs, "")
    check("أمر studentreportfile متسجل", plus.cmd_studentreportfile in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
