#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mbquick (غلطة سريعة) + /daypack (حزمة النهارده) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mq-")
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

    # ---------- ١) مفيش ملف خلص
    ok, msg = plus.mb_quick("غلطة", plus.load())
    check("١ رفض", ok is False and "/did" in msg, msg)

    # ---------- ٢) غلطة سريعة على آخر ملف
    st = plus.load()
    st.setdefault("items", {})
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": (t - dt.timedelta(days=3)).isoformat(),
                                               "reviews": 0, "next": "", "saved": False}
    st["items"][plus.key("nahw", "المرفوعات")] = {"done": t.isoformat(), "reviews": 0,
                                                  "next": "", "saved": False}
    plus.save(st)
    ok, msg = plus.mb_quick("نسيت شرط الترتيب", plus.load())
    check("٢ اتحفظت", ok is True, msg)
    check("٢ النص", "المرفوعات" in msg, msg)
    bank = plus.load().get("mistake_bank") or []
    check("٢ في البنك", len(bank) == 1 and bank[0]["sid"] == "nahw", bank)
    check("٢ التاريخ", bank and bank[0]["d"] == t.isoformat(), bank)
    ok, msg = plus.mb_quick("   ", plus.load())
    check("٢ نص فاضي مرفوض", ok is False, msg)

    # ---------- ٣) حزمة النهارده فاضية
    d = plus.day_pack(plus.load())
    check("٣ الخطة صفر", d["plan_total"] == 0, d)
    check("٣ هدف اليوم", d["goal_day"] == 1 and d["done_day"] == 1, d)
    txt = plus.day_pack_text(plus.load())
    check("٣ عنوان", "حزمة النهارده" in txt, txt)
    check("٣ نص الخطة", "مفيش ملفات مظبوطة" in txt, txt)

    # ---------- ٤) حزمة النهارده بأرقام
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("fiqh", "الصلاة")] = t.isoformat()
    st["plan_assigned"][plus.key("fiqh", "الوضوء")] = t.isoformat()
    st.setdefault("minutes_by_day", {})[t.isoformat()] = 35
    plus.save(st)
    plus.set_review_goal(3, plus.load())
    plus.set_mb_goal(2, plus.load())
    d = plus.day_pack(plus.load())
    check("٤ الخطة", d["plan_total"] == 2, d)
    check("٤ المنجز", d["plan_done"] == 1 and d["plan_left"] == 1, d)
    check("٤ الدقايق", d["minutes"] == 35, d)
    check("٤ المراجعة", d["review_goal"] == 3, d)
    check("٤ الغلطات", d["mb_goal"] == 2 and d["mb_fixed"] == 0, d)
    txt = plus.day_pack_text(plus.load())
    check("٤ نص الخطة", "الخطة: <b>1/2</b>" in txt, txt)
    check("٤ نص الدقايق", "دقايق التركيز: <b>35</b>" in txt, txt)
    check("٤ نص المراجعة", "مراجعة الملاحظات" in txt, txt)
    check("٤ نص الغلطات", "غلطات اتقفلت" in txt, txt)

    # ---------- ٥) الأوامر متسجلة
    for cmd in ("/mbquick", "/daypack"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/mbquick", "/daypack"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
