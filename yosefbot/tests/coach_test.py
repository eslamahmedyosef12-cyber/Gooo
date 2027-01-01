#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /coach (ملخص المدرب) + /notesweekplan (مراجعة الملاحظات أسبوعيًا) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-co-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) ملخص فاضي
    c = plus.coach_board(plus.load())
    check("١ الإجمالي", c["total"] == 3 and c["done"] == 0, c)
    check("١ مفيش تحت الهدف", c["behind"] == 0, c)
    check("١ مفيش امتحانات", c["exams_week"] == 0, c)
    txt = plus.coach_text(plus.load())
    check("١ عنوان", "ملخص المدرب" in txt, txt)
    check("١ الخطوة", "الخطوة:" in txt, txt)

    # ---------- ٢) تقدم + هدف يومي
    plus.set_daily_goal_files(2, plus.load())
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الوضوء"), {})["done"] = t.isoformat()
    plus.save(st)
    c = plus.coach_board(plus.load())
    check("٢ خلص واحد", c["done"] == 1, c)
    check("٢ هدف اليوم", c["day_goal"] == 2 and c["day_done"] == 1, c)
    txt = plus.coach_text(plus.load())
    check("٢ نص اليوم", "<b>1/2</b>" in txt, txt)

    # ---------- ٣) مادة تحت الهدف
    plus.set_target("fiqh", 90, plus.load())
    plus.add_grade("fiqh", "10/20", "اختبار", plus.load())
    c = plus.coach_board(plus.load())
    check("٣ تحت الهدف", c["behind"] == 1, c)
    check("٣ الأضعف", c["worst"] == "الفقه", c)
    check("٣ الفرق", c["worst_gap"] == 40, c)
    txt = plus.coach_text(plus.load())
    check("٣ نص تحت الهدف", "تحت هدفك" in txt, txt)

    # ---------- ٤) امتحان الأسبوع
    plus.set_exam("nahw", (t + dt.timedelta(days=2)).isoformat())
    c = plus.coach_board(plus.load())
    check("٤ امتحان واحد", c["exams_week"] == 1, c)
    check("٤ نص الامتحانات", "امتحانات الأسبوع: <b>1</b>" in plus.coach_text(plus.load()),
          plus.coach_text(plus.load()))

    # ---------- ٥) مراجعة الملاحظات: مفيش ملاحظات
    b = plus.notes_plan_rows(plus.load())
    check("٥ صفر", b["cards"] == 0, b)
    check("٥ نص", "مفيش ملاحظات" in plus.notes_plan_text(plus.load()), plus.notes_plan_text(plus.load()))

    # ---------- ٦) توزيع الملاحظات
    st = plus.load()
    st.setdefault("notes", {})
    st["notes"][plus.key("fiqh", "الوضوء")] = "الوضوء: شروط الطهارة"
    st["notes"][plus.key("nahw", "المرفوعات")] = "المرفوعات: الفاعل"
    st.setdefault("notes_srs", {})
    st["notes_srs"][plus.key("fiqh", "الوضوء")] = {"due": (t - dt.timedelta(days=1)).isoformat(),
                                                    "reps": 0, "last": ""}
    st["notes_srs"][plus.key("nahw", "المرفوعات")] = {"due": (t + dt.timedelta(days=3)).isoformat(),
                                                       "reps": 1, "last": t.isoformat()}
    plus.save(st)
    b = plus.notes_plan_rows(plus.load())
    check("٦ البطاقات", b["cards"] == 2, b)
    check("٦ فايت", b["late"] == 1, b)
    check("٦ النهارده", b["days"][0]["n"] == 1, b)
    check("٦ بعد ٣ أيام", b["days"][3]["n"] == 1, b)
    txt = plus.notes_plan_text(plus.load())
    check("٦ نص الإجمالي", "عندك <b>2</b> ملاحظة" in txt, txt)
    check("٦ نص فايت", "فايت <b>1</b>" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/coach", "/notesweekplan"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/coach", "/notesweekplan"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
