#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mixweek (أسبوع منوّع) + /classplancheck (فحص خطة الحصص) — كوريو.

    python tests/mixweek_classplancheck_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mwc-")
os.environ["DB_PATH"] = str(Path(TMP) / "mwc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371001
U2 = 371002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (U2, "سارة")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "01000000001")
        db.touch_student(uid, name, name)
    t = plus.today()

    # ---------- ١) أسبوع منوّع: مفيش بيانات
    txt = plus.mix_week_text(U, 7)
    check("أسبوع: فيه العنوان", "خطة أسبوع منوّعة" in txt, txt[:200])
    check("أسبوع: رسالة فاضية", "مفيش حاجة مستحقة" in txt, txt[:300])

    # ---------- ٢) أسبوع منوّع: بلوكات
    db.mark_lesson(U, 3, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=3 AND lesson=1",
               ((t - dt.timedelta(days=6)).isoformat(), U))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 4, 1, 0, t.isoformat()))
    txt = plus.mix_week_text(U, 7)
    check("أسبوع: النهارده موجود", "النهارده" in txt, txt[:400])
    check("أسبوع: بكرة موجود", "بكرة" in txt, txt[:600])
    check("أسبوع: أمر الدروس", "/lessonreview" in txt, txt[:600])
    check("أسبوع: أمر الأخطاء", "/oldmistakes" in txt, txt[:800])
    check("أسبوع: ٧ أيام", txt.count("ابدأ:") == 7, txt.count("ابدأ:"))
    txt3 = plus.mix_week_text(U, 3)
    check("أسبوع ٣ أيام", txt3.count("ابدأ:") == 3, txt3.count("ابدأ:"))
    check("أسبوع: تاريخ النهارده", t.strftime("%m-%d") in txt, txt[:300])

    # ---------- ٣) فحص الخطة: مفيش حصص
    txt = plus.classplan_check_text(30)
    check("فحص: مفيش حصص", "مفيش حصص مخططة" in txt, txt[:200])

    # ---------- ٤) فحص الخطة: حصص من غير امتحانات
    plus.classplan_add(t.isoformat(), "مراجعة الوحدة 2")
    txt = plus.classplan_check_text(30)
    check("فحص: مفيش امتحانات", "مفيش امتحانات فصل" in txt, txt[:300])

    # ---------- ٥) فحص الخطة: تعارض
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=2)).isoformat())
    plus.classplan_add((t + dt.timedelta(days=2)).isoformat(), "حصة عادية")
    d = plus.classplan_check(30)
    check("فحص: تعارض يوم الامتحان", len(d["issues"]) == 1, d["issues"])
    check("فحص: التعارض فيه عدد الطلاب", d["issues"][0]["students"] == 1, d["issues"])
    check("فحص: مفيش فجوة (فيه حصة النهارده)", d["gaps"] == [], d["gaps"])
    txt = plus.classplan_check_text(30)
    check("فحص: نص التعارض", "حصة في يوم امتحان" in txt, txt[:400])
    check("فحص: نص التعارض بس", "من غير حصة مراجعة" not in txt, txt[:600])
    check("فحص: عدد الحصص", "حصص مخططة: <b>2</b>" in txt, txt[:300])

    # ---------- ٦) فجوة: امتحان قريب ومفيش حصة قبله
    plus.classplan_save([])
    plus.classplan_add((t + dt.timedelta(days=6)).isoformat(), "حصة بعيدة")
    d = plus.classplan_check(30)
    check("فحص: فجوة مراجعة", len(d["gaps"]) == 1, d["gaps"])
    txt = plus.classplan_check_text(30)
    check("فحص: نص الفجوة", "من غير حصة مراجعة" in txt, txt[:500])

    # ---------- ٧) فحص الخطة: مفيش تعارض
    plus.classplan_save([])
    plus.classplan_add((t + dt.timedelta(days=1)).isoformat(), "مراجعة قبل الامتحان")
    txt = plus.classplan_check_text(30)
    check("فحص: مفيش تعارض", "مفيش تعارضات" in txt, txt[:400])
    check("الأوامر متسجلة",
          plus.cmd_mixweek in [getattr(h, "callback", None) for h in plus.command_handlers()]
          and plus.cmd_classplancheck in [getattr(h, "callback", None)
                                          for h in plus.command_handlers()])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
