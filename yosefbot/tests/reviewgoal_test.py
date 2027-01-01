#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /reviewgoal (هدف مراجعة يومي) + /todayplan (خطة النهارده) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-rg-")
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

    # ---------- ١) مفيش هدف
    check("١ صفر", plus.review_goal(plus.load()) == 0, plus.review_goal(plus.load()))
    txt = plus.review_goal_text(plus.load())
    check("١ نص", "مفيش هدف مراجعة" in txt, txt)
    check("١ الأمر", "/reviewgoal 5" in txt, txt)

    # ---------- ٢) تحديد هدف
    ok, msg = plus.set_review_goal(3, plus.load())
    check("٢ اتحدد", ok and "3" in msg, msg)
    check("٢ القيمة", plus.review_goal(plus.load()) == 3, plus.review_goal(plus.load()))
    check("٢ رفض", plus.set_review_goal(99, plus.load())[0] is False,
          plus.set_review_goal(99, plus.load()))

    # ---------- ٣) التقدم من البطاقات المراجعة النهارده
    st = plus.load()
    st.setdefault("notes", {})
    st["notes"][plus.key("fiqh", "الوضوء")] = "شروط"
    st["notes"][plus.key("nahw", "المرفوعات")] = "الفاعل"
    st.setdefault("notes_srs", {})
    st["notes_srs"][plus.key("fiqh", "الوضوء")] = {"due": t.isoformat(), "reps": 1,
                                                    "last": t.isoformat()}
    st["notes_srs"][plus.key("nahw", "المرفوعات")] = {"due": (t + dt.timedelta(days=3)).isoformat(),
                                                       "reps": 1, "last": ""}
    plus.save(st)
    check("٣ راجع واحد", plus.reviewed_today(plus.load()) == 1, plus.reviewed_today(plus.load()))
    txt = plus.review_goal_text(plus.load())
    check("٣ نص 1/3", "<b>1/3</b>" in txt, txt)

    # ---------- ٤) الهدف اتحقق
    st = plus.load()
    st["notes"][plus.key("fiqh", "الصلاة")] = "أركان"
    st["notes_srs"][plus.key("fiqh", "الصلاة")] = {"due": t.isoformat(), "reps": 1,
                                                   "last": t.isoformat()}
    plus.save(st)
    plus.set_review_goal(2, plus.load())
    txt = plus.review_goal_text(plus.load())
    check("٤ خلص", "خلصت هدف المراجعة" in txt, txt)

    # ---------- ٥) خطة النهارده: مفيش حاجة
    steps = plus.today_plan_steps(plus.load())
    check("٥ خطوة واحدة على الأقل", len(steps) >= 1, steps)
    txt = plus.today_plan_text(plus.load())
    check("٥ عنوان", "خطة النهارده" in txt, txt)
    check("٥ فيه أمر", "<code>" in txt, txt)

    # ---------- ٦) خطة النهارده بخطوات حقيقية
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("nahw", "المرفوعات")] = t.isoformat()
    st.setdefault("mistake_bank", []).append({"sid": "fiqh", "what": "غلطة",
                                              "d": t.isoformat(), "note": "", "fixed": ""})
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الوضوء"), {})["done"] = t.isoformat()
    plus.save(st)
    plus.set_review_goal(5, plus.load())
    steps = plus.today_plan_steps(plus.load())
    check("٦ تلات خطوات", len(steps) == 3, steps)
    cmds = [s2["cmd"] for s2 in steps]
    check("٦ فيهم planquick", "/planquick" in cmds, cmds)
    check("٦ فيهم mb", "/mb" in cmds, cmds)
    check("٦ فيهم flash", "/flash" in cmds, cmds)

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/reviewgoal", "/todayplan"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/reviewgoal", "/todayplan"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
