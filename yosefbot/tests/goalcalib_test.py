#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /goalcalib (أهدافك على مقاسك) + /remindaudit (تدقيق تذكيراتك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gc-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش حصيلة
    b = plus.goal_calib_rows(4, plus.load())
    check("١ أربع أسابيع", len(b["rows"]) == 4, b)
    check("١ صفر", b["files_sug"] == 0 and b["min_sug"] == 0, b)
    txt = plus.goal_calib_text(4, plus.load())
    check("١ العنوان", "أهدافك على مقاسك" in txt, txt[:80])
    check("١ مفيش بيانات", "مفيش حصيلة" in txt, txt)

    # ---------- ٢) حصيلة أسبوعين
    st = plus.load()
    st.setdefault("items", {})
    today_s = t.isoformat()
    last_week = (t - dt.timedelta(days=7)).isoformat()
    st["items"]["fiqh::الوضوء"] = {"done": today_s}
    st["items"]["fiqh::الصلاة"] = {"done": today_s}
    st["items"]["nahw::المرفوعات"] = {"done": last_week}
    st.setdefault("minutes_by_day", {})
    st["minutes_by_day"][today_s] = 90
    st["minutes_by_day"][last_week] = 50
    plus.save(st)
    b = plus.goal_calib_rows(4, plus.load())
    total_files = sum(r["files"] for r in b["rows"])
    check("٢ الملفات", total_files == 3, b)
    check("٢ الدقايق", sum(r["min"] for r in b["rows"]) == 140, b)
    check("٢ الاقتراح", b["files_sug"] >= 1, b)
    check("٢ اقتراح الدقايق", b["min_sug"] >= 50, b)
    txt = plus.goal_calib_text(4, plus.load())
    check("٢ النص", "الاقتراح الواقعي" in txt, txt)
    check("٢ هدف غير محدد", "لسه محددتش هدف ملفات" in txt, txt)

    # ---------- ٣) هدف أعلى من الحصيلة
    st = plus.load()
    st["files_week_goal"] = 40
    st["focus_goal_week"] = 10
    plus.save(st)
    txt = plus.goal_calib_text(4, plus.load())
    check("٣ أعلى", "أعلى من حصيلتك" in txt, txt)

    # ---------- ٤) هدف أقل من الحصيلة
    st = plus.load()
    st["files_week_goal"] = 1
    st["focus_goal_week"] = 140
    plus.save(st)
    txt = plus.goal_calib_text(4, plus.load())
    check("٤ أقل", "أقل من اللي بتعمله" in txt, txt)

    # ---------- ٥) تدقيق التذكيرات — مفيش
    rows = plus.reminder_audit_rows(plus.load())
    check("٥ فاضي", rows == [], rows)
    txt = plus.reminder_audit_text(plus.load())
    check("٥ العنوان", "تدقيق تذكيراتك" in txt, txt[:80])
    check("٥ مفيش", "مفيش تذكيرات" in txt, txt)

    # ---------- ٦) تذكيرات بحالات مختلفة
    st = plus.load()
    st["reminders"] = [
        {"at": "18:30", "t": "فقه", "on": True, "last": today_s},
        {"at": "07:00", "t": "النحو", "on": True, "last": ""},
        {"at": "21:00", "t": "مراجعة", "on": False, "last": ""},
        {"at": "22:00", "t": "قصة", "on": True, "last": (t - dt.timedelta(days=30)).isoformat()},
    ]
    plus.save(st)
    rows = plus.reminder_audit_rows(plus.load())
    check("٦ أربعة", len(rows) == 4, rows)
    check("٦ أول", rows[0]["t"] == "فقه", rows[0])
    check("٦ أيام", rows[0]["days"] == 0, rows[0])
    check("٦ مقفول", rows[2]["on"] is False, rows[2])
    txt = plus.reminder_audit_text(plus.load())
    check("٦ الشغال", "شغال:" in txt, txt)
    check("٦ المقفول", "مقفول" in txt, txt)
    check("٦ مش اتبعت", "مبعتتش ولا مرة" in txt, txt)
    check("٦ قديم", "أكتر من أسبوعين" in txt, txt)

    # ---------- ٧) الهيلب
    blob = repr(getattr(plus, "HELP_GROUPS", ""))
    check("٧ هيلب goalcalib", "/goalcalib" in blob, "")
    check("٧ هيلب remindaudit", "/remindaudit" in blob, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
