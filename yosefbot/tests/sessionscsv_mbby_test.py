#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: جلساتك CSV /sessionscsv + غلطاتك مادة بمادة /mbby (الخاص).

    python yosefbot/tests/sessionscsv_mbby_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sc-")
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
    today = plus.now_local().date()

    # ---------- CSV الجلسات
    data = plus.sessions_csv()
    check("هيدر بس", data.decode("utf-8").strip() == "ts,minutes,file,note",
          data.decode("utf-8")[:80])

    plus.log_minutes(25)
    plus.session_note("خلصت أول ٣ صفحات")
    plus.log_minutes(40)
    rows = plus.sessions_csv().decode("utf-8").strip().splitlines()
    check("٣ سطور", len(rows) == 3, rows)
    check("الهيدر", rows[0] == "ts,minutes,file,note", rows[0])
    check("الدقايق", ",25," in rows[1] or rows[1].split(",")[1] == "25", rows[1])
    check("الملاحظة", "خلصت أول ٣ صفحات" in rows[1], rows[1])
    check("التاني ٤٠", rows[2].split(",")[1] == "40", rows[2])

    # علامات التنصيص متعالجة
    plus.session_note('فيها "علامات" تنصيص')
    rows = plus.sessions_csv().decode("utf-8").strip().splitlines()
    check("التنصيص متنضف", '"علامات"' not in rows[-1] and "علامات" in rows[-1], rows[-1])

    # ---------- غلطاتي بمادة
    txt = plus.mb_by_subject_text()
    check("مفيش غلطات", "مفيش غلطات مسجلة" in txt, txt[:150])

    plus.add_mistake_item("fiqh", "ترتيب الخطوات", "نسيان", st=plus.load())
    plus.add_mistake_item("fiqh", "النية", "", st=plus.load())
    plus.add_mistake_item("nahw", "الفاعل", "", st=plus.load())
    st = plus.load()
    st["mistake_bank"][0]["fixed"] = today.isoformat()
    plus.save(st)

    rows = plus.mb_by_subject()
    check("مادتين", len(rows) == 2, rows)
    check("الفقه الأول", rows[0]["sid"] == "fiqh", rows[0])
    check("مفتوح ١ مقفول ١", (rows[0]["open"], rows[0]["closed"]) == (1, 1), rows[0])
    check("النحو", [r for r in rows if r["sid"] == "nahw"][0]["open"] == 1, rows)

    txt = plus.mb_by_subject_text()
    check("عنوان", "غلطاتك مادة بمادة" in txt, txt[:150])
    check("فيه الإجمالي", "مفتوح: <b>2</b>" in txt and "مقفول: <b>1</b>" in txt, txt[:300])
    check("فيه الاسم", "الفقه" in txt and "النحو" in txt, txt[:500])
    check("فيه التلميح", "/mb" in txt, txt[:600])

    # ---------- من الأوامر
    out = plus.handle_command("/sessionscsv")
    check("أمر sessionscsv", out and out[2] == "sessions", (out or [None])[0:3])
    out = plus.handle_command("/جلساتي_كملف")
    check("العربي جلساتي_كملف", out and out[2] == "sessions", (out or [None])[0:3])
    out = plus.handle_command("/mbby")
    check("أمر mbby", out and "غلطاتك مادة بمادة" in out[0], (out or [None])[0])
    out = plus.handle_command("/غلطاتي_بمادة")
    check("العربي غلطاتي", out and "غلطاتك مادة بمادة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه sessionscsv", "/sessionscsv" in h, "")
    check("الدليل فيه mbby", "/mbby" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الجلسات-كملف والغلطات-بمادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
