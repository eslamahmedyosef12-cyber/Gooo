#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسئلة المدرس /doubt و /doubts و /doubtdone (البوت الخاص).

    python yosefbot/tests/doubts_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-db-")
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
    t = plus.doubts_text()
    check("مفيش أسئلة", "مفيش أسئلة مفتوحة" in t, t[:150])

    # إضافة
    ok, msg = plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    check("اتسجل", ok, msg)
    check("فيه العدد", "1" in msg, msg)
    ok, msg = plus.doubt_add("alg", "إمتى أستخدم القانون العام؟")
    check("اتسجل تاني", ok, msg)

    check("مادة غلط", plus.doubt_add("zzz", "سؤال")[0] is False)
    check("نص قصير", plus.doubt_add("fiqh", "؟")[0] is False)
    check("نص فاضي", plus.doubt_add("fiqh", "   ")[0] is False)

    rows = plus.doubt_rows()
    check("سؤالين", len(rows) == 2, rows)
    check("المادة صح", rows[0]["sid"] == "fiqh", rows[0])
    check("التاريخ", rows[0]["d"] == plus.today(), rows[0])
    check("مفتوح", rows[0]["done"] == "", rows[0])

    check("فلتر مادة", len(plus.doubt_rows(sid="alg")) == 1, plus.doubt_rows(sid="alg"))

    t = plus.doubts_text()
    check("فيه السؤال", "نصيب الأم" in t, t[:400])
    check("فيه العدد", "2" in t and "سؤال مستني" in t, t[:500])
    check("فيه اسم المادة", "الفقه" in t, t[:400])

    t2 = plus.doubts_text(sid="alg")
    check("فلتر في النص", "القانون العام" in t2 and "نصيب الأم" not in t2, t2[:300])

    # قفل سؤال
    ok, msg = plus.doubt_done(1)
    check("اتقفل", ok, msg)
    check("فاضل واحد مفتوح", len([r for r in plus.doubt_rows() if not r["done"]]) == 1,
          plus.doubt_rows())
    check("تاريخ القفل", plus.doubt_rows()[0]["done"] == plus.today(), plus.doubt_rows()[0])
    check("رقم غلط", plus.doubt_done(9)[0] is False)
    check("حروف", plus.doubt_done("س")[0] is False)

    t = plus.doubts_text()
    check("المقفول مش ظاهر", "نصيب الأم" not in t, t[:400])

    # من الأوامر
    out = plus.handle_command("/doubt fiqh إيه حكم السهو؟")
    check("أمر doubt", out and "اتسجل" in out[0], (out or [None])[0])
    out = plus.handle_command("/doubts")
    check("أمر doubts", out and "أسئلتك للمدرس" in out[0], (out or [None])[0])
    out = plus.handle_command("/doubtdone 1")
    check("أمر doubtdone", out and "اتقفل" in out[0], (out or [None])[0])
    out = plus.handle_command("/doubt")
    check("doubt لوحده", out and "أسئلتك للمدرس" in out[0], (out or [None])[0])

    st = plus.load()
    check("محفوظ", len(st.get("doubts") or []) == 3, st.get("doubts"))

    h = plus.help_text()
    for c in ("/doubt", "/doubts", "/doubtdone"):
        check("الدليل فيه %s" % c, c in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسئلة-المدرس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
