#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار دليل الأوامر /help وهدف السلسلة /streakgoal (البوت الخاص).

    python yosefbot/tests/help_streakgoal_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hs-")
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
    # ---------- دليل الأوامر
    text = plus.help_text()
    check("النص فيه العنوان", "دليل الأوامر" in text, text[:120])
    check("فيه المجموعات", "المذاكرة اليومية" in text and "الأهداف" in text, text[:400])
    check("فيه /plan", "/plan" in text, text)
    check("فيه /goals", "/goals" in text, text)
    check("فيه /flash", "/flash" in text, text)

    all_cmds = [c for _t, rows in plus.HELP_GROUPS for c, _w in rows]
    check("عدد الأوامر معقول", len(all_cmds) >= 40, len(all_cmds))
    check("كلها بتبدأ بشرطة", all(c.startswith("/") for c in all_cmds), all_cmds[:3])
    check("مفيش تكرار", len(set(all_cmds)) == len(all_cmds),
          [c for c in all_cmds if all_cmds.count(c) > 1])
    # كل أمر مذكور لازم يكون متسجل فعلاً في الكود
    import io
    src = io.open(str(HERE / "plus.py"), encoding="utf-8").read()
    if (HERE / "bot.py").exists():
        src += io.open(str(HERE / "bot.py"), encoding="utf-8").read()
    missing = [c for c in all_cmds if '"%s"' % c not in src]
    check("كل الأوامر موجودة فعلاً", missing == [], missing)

    # ---------- هدف السلسلة
    st = plus.load()
    st["streak_goal"] = 0
    st["streak"] = 0
    st["best_streak"] = 0
    plus.save(st)

    text = plus.streakgoal_text()
    check("مفيش هدف", "لسه محددتش" in text, text[:150])
    check("فيه الصيغة", "/streakgoal" in text, text)

    ok, msg = plus.set_streak_goal(10)
    check("الهدف اتحدد", ok and plus.load()["streak_goal"] == 10, msg)
    ok2, _m = plus.set_streak_goal(1)
    check("هدف صغير مرفوض", not ok2, ok2)
    ok3, _m = plus.set_streak_goal("x")
    check("مش رقم مرفوض", not ok3, ok3)

    st = plus.load()
    st["streak"] = 4
    st["best_streak"] = 7
    plus.save(st)
    text = plus.streakgoal_text()
    check("النص فيه التقدم", "من" in text and "10" in text, text)
    check("النص فيه فاضل", "فاضل" in text, text)
    check("النص فيه الأفضل", "أفضل سلسلة" in text and "7" in text, text)
    check("النص فيه بار", "█" in text or "░" in text, text)

    # ---------- وصل الهدف
    st = plus.load()
    st["streak"] = 12
    plus.save(st)
    text = plus.streakgoal_text()
    check("النص بيقول وصلت", "وصلت هدفك" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/help")
    check("الأمر /help شغال", res is not None and res[0] and "دليل" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/streakgoal")
    check("الأمر /streakgoal شغال", res is not None and res[0] and "السلسلة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/streakgoal 20")
    check("تحديد الهدف بالأمر", plus.load()["streak_goal"] == 20, res and res[0][:60])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الدليل وهدف السلسلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
