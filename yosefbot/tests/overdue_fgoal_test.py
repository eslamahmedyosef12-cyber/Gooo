#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار المتأخرات وهدف التركيز اليومي (البوت الخاص).

    python yosefbot/tests/overdue_fgoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-of-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # ---------------- المتأخرات
    check("مفيش متأخرات في الأول", plus.overdue_items() == [], plus.overdue_items())
    txt, kb = plus.overdue_text()
    check("رسالة مفيش متأخرات", "مفيش حاجة متأخرة" in txt, txt[:120])

    assigned = plus.assign_plan_days()
    check("كل الملفات اتسجلت النهارده", len(assigned) == 3, assigned)
    check("التاريخ النهارده", all(v == plus.today() for v in assigned.values()), assigned)
    check("لسه مفيش متأخر", plus.overdue_items() == [], plus.overdue_items())

    # نأخّر تاريخ ملفين ليوم فات
    st = plus.load()
    yesterday = (plus.now_local().date() - dt.timedelta(days=1)).isoformat()
    st["plan_assigned"][plus.key("fiqh", "درس ١")] = yesterday
    st["plan_assigned"][plus.key("alg", "درس ١")] = yesterday
    plus.save(st)

    rows = plus.overdue_items()
    check("اتنين متأخرين", len(rows) == 2, rows)
    check("المتأخر فيه التاريخ", rows[0][3] == yesterday, rows[0])

    txt, kb = plus.overdue_text()
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("النص فيه العدد", "2" in txt and "خطتك" in txt, txt[:200])
    check("زرار يفتح الملف", any(k.startswith("p:item:") for k in keys), keys)

    # خلص واحد → يطلع من المتأخرات
    plus.mark("fiqh", "درس ١")
    rows = plus.overdue_items()
    check("المخلص مش متأخر", len(rows) == 1 and rows[0][0] == "alg", rows)

    # ملف جديد بيتسجل النهارده ومش متأخر
    st = plus.load()
    st["plan_assigned"][plus.key("fiqh", "درس ٢")] = plus.today()
    plus.save(st)
    check("الجديد مش متأخر", all(r[2] != "درس ٢" for r in plus.overdue_items()), plus.overdue_items())

    # ---------------- هدف التركيز اليومي
    check("مفيش هدف في الأول", plus.focus_goal() == 0, plus.focus_goal())
    txt, kb = plus.focus_goal_text()
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("شاشة الهدف بتقول ظبط", "مفيش هدف" in txt, txt[:120])
    check("اختيارات الهدف", "p:fgoal:60" in keys, keys)

    plus.set_focus_goal(60)
    check("الهدف اتسجل", plus.focus_goal() == 60, plus.focus_goal())
    txt, kb = plus.focus_goal_text()
    check("النص فيه الهدف", "60 دقيقة" in txt, txt[:200])
    check("فاضل 60", "فاضل" in txt and "60" in txt, txt[:300])

    # سجّل ٣٠ دقيقة النهارده
    plus.focus_start(30)
    plus.focus_finish()
    check("دقايق النهارده 30", plus.focus_minutes_today() == 30, plus.focus_minutes_today())
    txt, kb = plus.focus_goal_text()
    check("النص فيه التقدم", "30 دقيقة" in txt, txt[:300])
    check("لسه ما وصلش", "فاضل" in txt, txt[:400])
    check("مفيش سلسلة لسه", plus.focus_goal_streak() == 0, plus.focus_goal_streak())

    plus.focus_start(45)
    plus.focus_finish()
    check("دقايق النهارده 75", plus.focus_minutes_today() == 75, plus.focus_minutes_today())
    txt, kb = plus.focus_goal_text()
    check("وصل الهدف", "وصلت هدف النهارده" in txt, txt[:400])
    check("السلسلة بقت يوم", plus.focus_goal_streak() == 1, plus.focus_goal_streak())

    # يوم فات وصل فيه الهدف → سلسلة 2
    st = plus.load()
    yday = (plus.now_local().date() - dt.timedelta(days=1)).isoformat()
    st["minutes_by_day"][yday] = 70
    plus.save(st)
    check("السلسلة بقت يومين", plus.focus_goal_streak() == 2, plus.focus_goal_streak())

    # ---------------- الواجهة
    txt, kb, doc = plus.handle_callback("p:overdue")
    check("زر المتأخرات شغال", "خطتي" in txt, txt[:60])
    txt, kb, doc = plus.handle_callback("p:fgoal")
    check("زر هدف التركيز شغال", "هدف التركيز" in txt, txt[:60])
    txt, kb, doc = plus.handle_callback("p:fgoal:90")
    check("تغيير الهدف من الزرار", plus.focus_goal() == 90, plus.focus_goal())
    txt, kb, doc = plus.handle_callback("p:fgoal:0")
    check("إلغاء الهدف", plus.focus_goal() == 0, plus.focus_goal())
    txt, kb, doc = plus.handle_command("/overdue")
    check("أمر /overdue شغال", "خطتي" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/fgoal")
    check("أمر /fgoal شغال", "هدف التركيز" in txt, txt[:60])

    keys = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("زر المتأخرات في المنيو", "p:overdue" in keys, keys[-8:])
    check("زر هدف التركيز في المنيو", "p:fgoal" in keys, keys[-8:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المتأخرات وهدف التركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
