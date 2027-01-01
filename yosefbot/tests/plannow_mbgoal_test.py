#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /plannow (خطة الـ٢٠ دقيقة) + /mbgoal (هدف إغلاق الغلطات) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pnm-")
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

    # ---------- ١) خطة من غير حاجة
    steps = plus.plan_now_steps(plus.load())
    check("١ خطوة على الأقل", len(steps) >= 1, steps)
    txt = plus.plan_now_text(plus.load())
    check("١ عنوان", "خطة الـ٢٠ دقيقة" in txt, txt)

    # ---------- ٢) خطة بخطة وغلطة وملاحظة
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("nahw", "المرفوعات")] = t.isoformat()
    st.setdefault("mistake_bank", []).append({"sid": "fiqh", "what": "الوضوء شروطه",
                                              "d": t.isoformat(), "note": "", "fixed": ""})
    st.setdefault("notes", {})[plus.key("fiqh", "الوضوء")] = "شروط"
    st.setdefault("notes_srs", {})[plus.key("fiqh", "الوضوء")] = {
        "due": t.isoformat(), "reps": 0, "last": ""}
    plus.save(st)
    steps = plus.plan_now_steps(plus.load())
    cmds = [s2["cmd"] for s2 in steps]
    check("٢ ٣ خطوات", len(steps) == 3, steps)
    check("٢ فيه planquick", "/planquick" in cmds, cmds)
    check("٢ فيه mbfix", "/mbfix 1" in cmds, cmds)
    check("٢ فيه flash", "/flash" in cmds, cmds)

    # ---------- ٣) هدف الغلطات: مفيش هدف
    check("٣ صفر", plus.mb_goal(plus.load()) == 0, plus.mb_goal(plus.load()))
    txt = plus.mb_goal_text(plus.load())
    check("٣ نص", "مفيش هدف متحدد" in txt, txt)
    check("٣ الأمر", "/mbgoal 2" in txt, txt)

    # ---------- ٤) تحديد الهدف
    ok, msg = plus.set_mb_goal(2, plus.load())
    check("٤ اتحدد", ok and "2" in msg, msg)
    check("٤ القيمة", plus.mb_goal(plus.load()) == 2, plus.mb_goal(plus.load()))
    check("٤ رفض", plus.set_mb_goal(50, plus.load())[0] is False, plus.set_mb_goal(50, plus.load()))
    txt = plus.mb_goal_text(plus.load())
    check("٤ نص 0/2", "<b>0/2</b>" in txt, txt)

    # ---------- ٥) إغلاق غلطة النهارده
    st = plus.load()
    st["mistake_bank"][0]["fixed"] = t.isoformat()
    plus.save(st)
    check("٥ اغلقت واحدة", plus.mb_fixed_today(plus.load()) == 1, plus.mb_fixed_today(plus.load()))
    txt = plus.mb_goal_text(plus.load())
    check("٥ نص 1/2", "<b>1/2</b>" in txt, txt)
    check("٥ فاضل", "فاضل <b>1</b>" in txt, txt)

    # ---------- ٦) الهدف اتحقق
    plus.set_mb_goal(1, plus.load())
    txt = plus.mb_goal_text(plus.load())
    check("٦ خلص", "قفلت هدف النهارده" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    for cmd in ("/plannow", "/mbgoal"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/plannow", "/mbgoal"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
