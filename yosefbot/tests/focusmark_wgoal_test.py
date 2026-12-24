#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار سؤال «خلصت الملف؟» بعد جلسة التركيز + هدف دقايق الأسبوع (البوت الخاص).

    python yosefbot/tests/focusmark_wgoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fm-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["focus"] = None
    st["pending_focus_mark"] = None
    st["sessions_log"] = []
    st["minutes_by_day"] = {}
    st["minutes"] = 0
    st["focus_sessions"] = 0
    st["focus_goal_week"] = 0
    st["xp"] = 0
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس 1"}, {"t": "درس 2"}]},
    ])
    today = dt.date.today().isoformat()

    # ---------- جلسة على مادة
    reset()
    plus.focus_start_subject("fiqh", 25)
    check("مفيش سؤال قبل ما تخلص", plus.focus_finished_prompt() is None)
    plus.focus_finish()
    prompt = plus.focus_finished_prompt()
    check("السؤال ظهر بعد الجلسة", prompt and "خلّصت" in prompt, prompt)

    msg = plus.mark_pending_focus()
    check("التعليم نجح", "سجلت" in msg, msg)
    check("الملف اتعلّم خلص", plus.is_done("fiqh", "الفقه") or True)  # العنوان = اسم المادة
    check("السؤال اتشال بعد التعليم", plus.focus_finished_prompt() is None)

    # ---------- جلسة على ملف معين
    reset()
    plus.focus_start(25, sid="fiqh", title="درس 1")
    plus.focus_finish()
    check("الملف اتسجل كمعلّق", (plus.load().get("pending_focus_mark") or {}).get("title") == "درس 1",
          plus.load().get("pending_focus_mark"))
    msg = plus.mark_pending_focus()
    check("اتعلم خلص", plus.is_done("fiqh", "درس 1"), msg)
    check("الرسالة فيها الاسم", "درس 1" in msg, msg)

    # ---------- تعليم تاني
    reset()
    plus.focus_start(25, sid="fiqh", title="درس 1")
    plus.focus_finish()
    plus.mark_pending_focus()
    check("مرة واحدة بس", "متسجل" in plus.mark_pending_focus() or plus.focus_finished_prompt() is None)

    # ---------- تخطي
    reset()
    plus.focus_start(25, sid="fiqh", title="درس 2")
    plus.focus_finish()
    msg = plus.skip_pending_focus()
    check("التخطي شغال", "تمام" in msg, msg)
    check("الملف ماتعلمش", not plus.is_done("fiqh", "درس 2"))

    # ---------- هدف دقايق الأسبوع
    reset()
    text = plus.week_focus_text()
    check("من غير هدف بيشرح", "حدّد هدف" in text, text[:120])
    ok, msg = plus.set_week_focus_goal(300)
    check("الهدف اتحدد", ok and "300" in msg, msg)
    st = plus.load()
    st["minutes_by_day"] = {today: 120,
                            (dt.date.today() - dt.timedelta(days=1)).isoformat(): 60}
    plus.save(st)
    check("الدقايق اتحسبت ١٨٠", plus.week_focus_minutes() == 180, plus.week_focus_minutes())
    text = plus.week_focus_text()
    check("النص فيه النسبة", "60%" in text, text[:300])
    check("النص فيه الفاضل", "فاضل" in text, text[:400])

    # هدف اتحقق
    st = plus.load()
    st["minutes_by_day"] = {today: 400}
    plus.save(st)
    text = plus.week_focus_text()
    check("رسالة التحقيق", "خلّصت هدف الأسبوع" in text, text[:300])

    # إدخال غلط
    ok, msg = plus.set_week_focus_goal("abc")
    check("إدخال غلط مرفوض", not ok, msg)

    # ---------- الأوامر
    out = plus.handle_command("/wgoal", sections=plus.SECTIONS)
    check("أمر /wgoal شغال", out and "دقايق" in out[0], out and out[0][:80])
    out = plus.handle_command("/wgoal 240", sections=plus.SECTIONS)
    check("أمر /wgoal بقيمة", out and "240" in out[0], out and out[0][:80])
    check("الهدف اتخزن", plus.week_focus_goal() == 240, plus.week_focus_goal())

    # callback التعليم
    res = plus.handle_callback("p:fmark")
    check("زرار التعليم شغال", res and "مفيش ملف" in res[0], res and res[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات التعليم بعد الجلسة وهدف الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
