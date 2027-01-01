#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /misspace (وتيرة الغلطات) + /plancatch (لمّ الفايت) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-msp-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش غلطات
    d = plus.miss_pace(plus.load())
    check("١ صفر", d["open"] == 0, d)
    check("١ نص", "بنك أخطائك نضيف" in plus.miss_pace_text(plus.load()), plus.miss_pace_text(plus.load()))

    # ---------- ٢) غلطات مفتوحة
    st = plus.load()
    bank = st.setdefault("mistake_bank", [])
    for i in range(4):
        bank.append({"sid": "fiqh", "what": "غلطة %d" % (i + 1),
                     "d": (t - dt.timedelta(days=4 - i)).isoformat(), "note": "", "fixed": ""})
    plus.save(st)
    d = plus.miss_pace(plus.load())
    check("٢ العدد", d["open"] == 4, d)
    check("٢ الأقدم", d["oldest"] == (t - dt.timedelta(days=4)).isoformat(), d)
    check("٢ مفيش امتحان", d["days"] is None, d)
    check("٢ نص أسبوع", "في اليوم" in plus.miss_pace_text(plus.load()), plus.miss_pace_text(plus.load()))

    # ---------- ٣) مع امتحان قريب
    plus.set_exam("fiqh", (t + dt.timedelta(days=2)).isoformat())
    d = plus.miss_pace(plus.load())
    check("٣ الأيام", d["days"] == 2, d)
    check("٣ في اليوم", d["per_day"] == 2, d)
    txt = plus.miss_pace_text(plus.load())
    check("٣ نص الوتيرة", "غلطة في اليوم" in txt, txt)
    check("٣ اسم الامتحان", "الفقه" in txt, txt)

    # ---------- ٤) صلّح واحدة → العدد قل
    st = plus.load()
    st["mistake_bank"][0]["fixed"] = t.isoformat()
    plus.save(st)
    d = plus.miss_pace(plus.load())
    check("٤ العدد", d["open"] == 3, d)

    # ---------- ٥) لمّ الفايت: مفيش فايت
    moved, msg = plus.plan_catch_up(plus.load())
    check("٥ مفيش نقل", moved == 0, msg)
    check("٥ نص", "مفيش حاجة فاتت" in plus.plan_catch_text(plus.load()), plus.plan_catch_text(plus.load()))

    # ---------- ٦) فايت → بيتنقل للنهارده
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("fiqh", "الوضوء")] = (t - dt.timedelta(days=3)).isoformat()
    st["plan_assigned"][plus.key("nahw", "المرفوعات")] = (t - dt.timedelta(days=1)).isoformat()
    st["plan_assigned"][plus.key("fiqh", "الصلاة")] = t.isoformat()
    plus.save(st)
    moved, msg = plus.plan_catch_up(plus.load())
    check("٦ نُقل اتنين", moved == 2, msg)
    st = plus.load()
    iso = t.isoformat()
    check("٦ التاريخ النهارده",
          str(st["plan_assigned"][plus.key("fiqh", "الوضوء")])[:10] == iso
          and str(st["plan_assigned"][plus.key("nahw", "المرفوعات")])[:10] == iso,
          st["plan_assigned"])
    check("٦ النهارده زي ما هو",
          str(st["plan_assigned"][plus.key("fiqh", "الصلاة")])[:10] == iso, st["plan_assigned"])
    check("٦ مفيش فايت بعدها", plus.plan_missed_rows(st) == [], plus.plan_missed_rows(st))
    check("٦ رسالة", "2" in msg, msg)

    # ---------- ٧) نص اللم قبل التنفيذ
    st = plus.load()
    st["plan_assigned"][plus.key("fiqh", "الزكاة")] = (t - dt.timedelta(days=5)).isoformat()
    plus.save(st)
    txt = plus.plan_catch_text(plus.load())
    check("٧ نص الفايت", "فايت <b>1</b>" in txt, txt)
    check("٧ نص الأمر", "/plancatch" in txt, txt)

    # ---------- ٨) الأوامر متسجلة
    for cmd in ("/misspace", "/plancatch"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/misspace", "/plancatch"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
