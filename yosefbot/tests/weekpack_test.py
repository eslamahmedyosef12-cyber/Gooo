#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /weekpack (حزمة الأسبوع) + /misspack (حزمة الأخطاء) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-wp-")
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

    # ---------- ١) حزمة أسبوع فاضية
    d = plus.week_pack(plus.load())
    check("١ مفيش نية", d["intent"] == "", d)
    check("١ الفاضل", d["left"] == 3, d)
    txt = plus.week_pack_text(plus.load())
    check("١ عنوان", "حزمة الأسبوع" in txt, txt)
    check("١ نص النية", "مش متحددة" in txt, txt)

    # ---------- ٢) حزمة أسبوع مليانة
    plus.set_week_intent("أخلص الفقه", plus.load())
    plus.set_files_week_goal(6, plus.load())
    plus.set_review_goal(3, plus.load())
    plus.set_exam("nahw", (t + dt.timedelta(days=2)).isoformat())
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الوضوء"), {})["done"] = t.isoformat()
    plus.save(st)
    d = plus.week_pack(plus.load())
    check("٢ النية", d["intent"] == "أخلص الفقه", d)
    check("٢ الفاضل قل", d["left"] == 2, d)
    check("٢ الامتحانات", len(d["exams"]) == 1, d)
    check("٢ هدف المراجعة", d["review_goal"] == 3, d)
    txt = plus.week_pack_text(plus.load())
    check("٢ نص النية", "أخلص الفقه" in txt, txt)
    check("٢ نص الامتحان", "النحو" in txt, txt)
    check("٢ نص الفاضل", "فاضل عليك: <b>2</b> ملف" in txt, txt)

    # ---------- ٣) حزمة أخطاء فاضية
    d2 = plus.miss_pack(plus.load())
    check("٣ صفر", d2["open"] == 0, d2)
    check("٣ نص", "مفيش غلطات مفتوحة" in plus.miss_pack_text(plus.load()),
          plus.miss_pack_text(plus.load()))

    # ---------- ٤) حزمة أخطاء مليانة
    st = plus.load()
    bank = st.setdefault("mistake_bank", [])
    bank.append({"sid": "fiqh", "what": "غلطة 1", "d": (t - dt.timedelta(days=20)).isoformat(),
                 "note": "", "fixed": ""})
    bank.append({"sid": "fiqh", "what": "غلطة 2", "d": (t - dt.timedelta(days=1)).isoformat(),
                 "note": "", "fixed": ""})
    bank.append({"sid": "nahw", "what": "غلطة 3", "d": t.isoformat(), "note": "", "fixed": ""})
    plus.save(st)
    d2 = plus.miss_pack(plus.load())
    check("٤ العدد", d2["open"] == 3, d2)
    check("٤ القديمة", d2["old"] == 1, d2)
    check("٤ الأقدم", d2["oldest"] == (t - dt.timedelta(days=20)).isoformat(), d2)
    check("٤ التوزيع", d2["subs"] and d2["subs"][0]["count"] == 2, d2)
    check("٤ الوتيرة", d2["per_day"] == 2, d2)
    txt = plus.miss_pack_text(plus.load())
    check("٤ نص العدد", "مفتوح: <b>3</b>" in txt, txt)
    check("٤ نص التوزيع", "الفقه" in txt, txt)

    # ---------- ٥) الأوامر متسجلة
    for cmd in ("/weekpack", "/misspack"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/weekpack", "/misspack"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
