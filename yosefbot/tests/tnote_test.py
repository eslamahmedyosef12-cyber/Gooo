#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظات المدرس /tnote + /tnotes وقفل كذا سؤال /doubtsdone (البوت الخاص).

    python yosefbot/tests/tnote_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tn-")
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

    # فاضي
    t = plus.tnotes_text()
    check("مفيش ملاحظات", "مفيش ملاحظات مسجلة" in t, t[:200])

    # إضافة
    ok, msg = plus.tnote_add("fiqh", "ركز على أحكام السهو")
    check("اتسجلت", ok, msg)
    check("فيه العدد", "1" in msg, msg)
    ok, msg = plus.tnote_add("alg", "القانون العام مش هيجي في الامتحان")
    check("اتسجلت تاني", ok, msg)
    check("مادة غلط", plus.tnote_add("zzz", "حاجة")[0] is False)
    check("نص قصير", plus.tnote_add("fiqh", "؟")[0] is False)

    rows = plus.tnote_rows()
    check("اتنين", len(rows) == 2, rows)
    check("المادة صح", rows[0]["sid"] in ("fiqh", "alg"), rows[0])
    check("فلتر مادة", len(plus.tnote_rows("fiqh")) == 1, plus.tnote_rows("fiqh"))

    t = plus.tnotes_text()
    check("فيه النص", "أحكام السهو" in t, t[:500])
    check("فيه المادة", "الفقه" in t, t[:500])
    check("فيه العدد", "2" in t, t[:600])

    t2 = plus.tnotes_text("alg")
    check("فلتر النص", "القانون العام" in t2 and "أحكام السهو" not in t2, t2[:400])

    # قبل الحصة
    today_d = plus.now_local().date()
    plus.class_add(plus.DAY_AR[today_d.weekday()], 1, "fiqh")
    rows = plus.tnotes_before_class()
    check("قبل الحصة", len(rows) == 1 and rows[0]["sid"] == "fiqh", rows)
    check("فيه الملاحظة", "السهو" in rows[0]["notes"][0]["t"], rows[0])

    # مادة بعيدة في الجدول مش بتظهر
    far = (today_d.weekday() + 4) % 7
    plus.class_add(plus.DAY_AR[far], 2, "alg")
    rows = plus.tnotes_before_class()
    check("البعيد مش ظاهر", all(r["sid"] != "alg" for r in rows), rows)

    # قفل كذا سؤال
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    plus.doubt_add("alg", "إمتى أستخدم القانون العام؟")
    plus.doubt_add("fiqh", "إيه شروط صحة الوضوء؟")
    check("٣ مفتوحة", len([r for r in plus.doubt_rows() if not r["done"]]) == 3,
          plus.doubt_rows())

    ok, msg = plus.doubts_done_many("1,3")
    check("اتقفلوا", ok and "2" in msg, msg)
    check("فاضل واحد", len([r for r in plus.doubt_rows() if not r["done"]]) == 1,
          plus.doubt_rows())

    ok, msg = plus.doubts_done_many("1، 9")
    check("جزئي", ok and "9" in msg, msg)
    ok, msg = plus.doubts_done_many("7")
    check("كله غلط", ok is False, msg)
    ok, msg = plus.doubts_done_many("س")
    check("حروف", ok is False, msg)

    # من الأوامر
    out = plus.handle_command("/tnote fiqh ذاكر صفحة ٢٠")
    check("أمر tnote", out and "اتسجلت" in out[0], (out or [None])[0])
    out = plus.handle_command("/tnotes")
    check("أمر tnotes", out and "ملاحظات المدرس" in out[0], (out or [None])[0])
    out = plus.handle_command("/doubtsdone 1")
    check("أمر doubtsdone", out and ("اتقفل" in out[0] or "مفيش" in out[0]),
          (out or [None])[0])

    st = plus.load()
    check("محفوظ", len(st.get("teacher_notes") or []) == 3, st.get("teacher_notes"))

    h = plus.help_text()
    for c in ("/tnote", "/tnotes", "/doubtsdone"):
        check("الدليل فيه %s" % c, c in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات-المدرس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
