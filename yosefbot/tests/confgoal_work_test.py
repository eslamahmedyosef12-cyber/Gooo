#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confgoal (هدف الثقة) و /confwork (الثقة مقابل الوقت)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cgw-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    check("الهدف الافتراضي", plus.conf_goal_get() == 2, plus.conf_goal_get())
    ok, msg = plus.set_conf_goal(1)
    check("اتحدد", ok and plus.conf_goal_get() == 1, msg)
    ok2, msg2 = plus.set_conf_goal(99)
    check("هدف غلط", not ok2, msg2)
    ok3, msg3 = plus.set_conf_goal("x")
    check("نص مرفوض", not ok3, msg3)

    plus.set_subject_conf("fiqh", 2)
    st = plus.load()
    check("لسه محتاج", plus.conf_goal_stats(st)["still"] == ["fiqh"], plus.conf_goal_stats(st))

    plus.set_subject_conf("fiqh", 4)
    stats = plus.conf_goal_stats()
    check("اتحسن", stats["improved"] == ["fiqh"] and not stats["still"], stats)
    t = plus.conf_goal_text()
    check("خلص الهدف", "خلّصت هدفك" in t, t[:400])

    t = plus.conf_work_text()
    check("فيه المقارنة", "ثقتك مقابل وقتك" in t and "الفقه" in t, t[:400])
    st = plus.load()
    today_s = plus.today()
    st["sessions_log"] = [{"ts": today_s + "T09:00:00", "min": 60, "sid": "alg"}]
    plus.save(st)
    plus.set_subject_conf("alg", 1)
    t = plus.conf_work_text()
    check("فيه تحذير", "ثقة ضعيفة" in t, t[:600])
    check("فيه اقتراح جلسة", "/focus alg 25" in t, t[:600])

    res = plus.handle_command("/confwork")
    check("الأمر شغال", res and "ثقتك مقابل وقتك" in res[0], (res or [""])[0][:200])
    res = plus.handle_command("/confgoal")
    check("أمر الهدف شغال", res and "هدف الثقة" in res[0], (res or [""])[0][:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الهدف والوقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
