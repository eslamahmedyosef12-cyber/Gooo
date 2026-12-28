#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملف تحضير الامتحان /exampack + مسح ملاحظة مدرس /tnotedel (البوت الخاص).

    python yosefbot/tests/exampack_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ep-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # مادة غلط
    payload, err = plus.exam_pack_txt("zzz")
    check("مادة غلط", payload is None and "مش موجودة" in err, err)

    # مادة من غير أي بيانات
    payload, err = plus.exam_pack_txt("fiqh")
    check("اتجهز", payload is not None and err == "", err)
    body = payload.decode("utf-8")
    check("فيه العنوان", "ملف تحضير" in body, body[:200])
    check("فيه الامتحان", "الامتحان" in body, body[:400])
    check("فيه الملفات", "الملفات" in body, body[:600])
    check("فيه فاضل ملفين", "فاضل 2" in body, body[:600])

    # بعد إضافة بيانات
    plus.set_exam("fiqh", (plus.now_local().date() + dt.timedelta(days=6)).isoformat())
    st = plus.load()
    st["targets"] = {"fiqh": 90}
    st["grades"] = {"fiqh": [{"s": 17, "m": 20, "w": 1, "t": "شهري", "d": "2026-12-20"}]}
    st["topics"] = {"fiqh": {"الميراث": {"c": 1, "d": "2026-12-20"},
                             "الوضوء": {"c": 5, "d": "2026-12-20"}}}
    st["mistake_bank"] = [{"d": "2026-12-20", "sid": "fiqh",
                           "what": "نسيت ترتيب الأركان", "why": "", "fixed": ""}]
    st["items"]["fiqh::الوضوء"] = {"done": plus.today(), "reviews": 0, "next": "", "saved": False}
    plus.save(st)
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    plus.tnote_add("fiqh", "ركز على أحكام السهو")
    plus.book_add("fiqh", "الفقه الميسر", 100)
    plus.book_set_page(1, 40)

    payload, _e = plus.exam_pack_txt("fiqh")
    body = payload.decode("utf-8")
    check("فيه الأيام", "بعد 6 يوم" in body, body[:400])
    check("فيه الهدف", "90" in body, body[:500])
    check("فيه آخر درجة", "17/20" in body, body[:600])
    check("فيه ٨٥", "85%" in body, body[:600])
    check("فيه فاضل ملف واحد", "فاضل 1 ملف" in body, body[:800])
    check("فيه الموضوع الضعيف", "الميراث" in body, body[:1000])
    check("مش فيه القوي", "الوضوء (ثقة" not in body, body[:1200])
    check("فيه الغلطات", "ترتيب الأركان" in body, body[:1200])
    check("فيه الأسئلة", "نصيب الأم" in body, body[:1400])
    check("فيه كلام المدرس", "أحكام السهو" in body, body[:1600])
    check("فيه الكتب", "الفقه الميسر" in body, body[:1800])
    check("فيه فاضل الصفحات", "فاضل 60" in body, body[:1800])

    # مسح ملاحظة مدرس
    plus.tnote_add("alg", "القانون العام مهم")
    rows = plus.tnote_rows(None, plus.load(), 100)
    check("ملاحظتين", len(rows) == 2, rows)

    ok, msg = plus.tnote_del(1)
    check("اتشالت", ok, msg)
    check("فاضلة واحدة", len(plus.tnote_rows(None, plus.load(), 100)) == 1,
          plus.tnote_rows(None, plus.load(), 100))
    check("رقم غلط", plus.tnote_del(9)[0] is False)
    check("حروف", plus.tnote_del("س")[0] is False)

    # من الأوامر
    out = plus.handle_command("/exampack fiqh")
    check("أمر exampack", out and out[2] == ("exampack:fiqh"), (out or [None])[2])
    out = plus.handle_command("/tnotedel 1")
    check("أمر tnotedel", out and "اتشالت" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه exampack", "/exampack" in h)
    check("الدليل فيه tnotedel", "/tnotedel" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملف-الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
