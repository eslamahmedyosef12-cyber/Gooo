#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mix (جلسة منوّعة) + /parenttermfile (تقرير الترم كملف) — كوريو.

    python tests/mix_parenttermfile_test.py
"""
import datetime as dt
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mxt-")
os.environ["DB_PATH"] = str(Path(TMP) / "mxt.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 370901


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

    # ---------- ١) جلسة من غير بيانات
    txt = plus.mix_text(U, 30)
    check("جلسة: فيه العنوان", "جلسة مذاكرة 30 دقيقة" in txt, txt[:200])
    check("جلسة: فيه توجيه للبداية", "/daily" in txt or "/lessonmap" in txt, txt[:300])

    # ---------- ٢) جلسة ببلوكات من بيانات محفوظة
    db.mark_lesson(U, 3, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=3 AND lesson=1",
               ((t - dt.timedelta(days=5)).isoformat(), U))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 7, 2, 0, t.isoformat()))
    txt = plus.mix_text(U, 30)
    check("جلسة: بلوك الدروس", "مراجعة دروس مستحقة" in txt, txt[:600])
    check("جلسة: أمر الدروس", "/lessonreview" in txt, txt[:600])
    check("جلسة: بلوك الأخطاء", "غلطات مفتوحة" in txt, txt[:700])
    check("جلسة: أمر الأخطاء", "/oldmistakes" in txt, txt[:700])
    mins = [int(x) for x in re.findall(r"— (\d+) دقيقة", txt)]
    check("بلوكين على الأقل", len(mins) >= 2, mins)
    tot = int(re.search(r"إجمالي: <b>(\d+)</b>", txt).group(1))
    check("الإجمالي = مجموع البلوكات", tot == sum(mins), (tot, mins))
    check("مدة 45 بتتطبّق", "جلسة مذاكرة 45 دقيقة" in plus.mix_text(U, 45), "")
    check("مدة غلط ترجع 30", "جلسة مذاكرة 30 دقيقة" in plus.mix_text(U, "كلام"), "")

    # ---------- ٣) تقرير الترم
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
               (U, 3, 0, 1))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
               (U, 3, 1, 0))
    plus._exec("UPDATE mistakes SET mastered=1 WHERE user_id=? AND qidx=7", (U,))
    plus._ensure_attend()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               ("%s 10:00:00.000" % t.isoformat(), U, "%s 10:02:00" % t.isoformat()))
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=4)).isoformat())

    path, info = plus.parent_term_file(U)
    check("التقرير اتجهّز", bool(path), info)
    check("اسم الملف", info == "parent-term.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "تقرير الترم للأهل" in body, body[:200])
    check("فيه التاريخ", t.isoformat() in body, body[:200])
    check("فيه الدروس", "الدروس اللي فتحها: 1" in body, body[:400])
    check("فيه الأسئلة", "الأسئلة: 2 · دقة 50%" in body, body[:400])
    check("فيه الأخطاء", "الأخطاء: 1 · اتقفل منها 1 (100%)" in body, body[:500])
    check("فيه الحضور", "حضر 1 من 1 حصة (100%)" in body, body[:600])
    check("فيه الامتحان", "مستوى 3" in body and "فاضل 4 يوم" in body, body[:700])
    check("فيه نصيحة للبيت", "نصيحة للبيت" in body, body[-300:])
    check("الأمر متسجل", plus.cmd_parenttermfile in [getattr(h, "callback", None)
                                                    for h in plus.command_handlers()])
    check("أمر mix متسجل", plus.cmd_mix in [getattr(h, "callback", None)
                                           for h in plus.command_handlers()])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
