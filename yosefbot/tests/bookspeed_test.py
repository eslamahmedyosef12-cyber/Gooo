#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سرعة كتبك /bookspeed + بحث في كلام المدرس /tnotefind (البوت الخاص).

    python yosefbot/tests/bookspeed_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bs-")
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
    t = plus.book_speed_text()
    check("مفيش كتب", "مفيش كتب مسجلة" in t, t[:150])
    check("مفيش صفوف", plus.book_speed_rows() == [], plus.book_speed_rows())

    # كتاب من غير تحديث
    plus.book_add("fiqh", "الفقه الميسر", 120)
    rows = plus.book_speed_rows()
    check("سطر واحد", len(rows) == 1, rows)
    check("مفيش أيام", rows[0]["days"] == 0, rows[0])
    t = plus.book_speed_text()
    check("بيقول حدّث", "ما حدّثتش" in t, t[:400])

    # تحديثات في أيام مختلفة
    st = plus.load()
    d1 = (plus.now_local().date() - dt.timedelta(days=3)).isoformat()
    d2 = (plus.now_local().date() - dt.timedelta(days=1)).isoformat()
    st["book_log"] = [{"d": d1, "name": "الفقه الميسر", "page": 10},
                      {"d": d2, "name": "الفقه الميسر", "page": 46}]
    st["books"][0]["page"] = 46
    plus.save(st)

    rows = plus.book_speed_rows()
    check("يومين", rows[0]["days"] == 2, rows[0])
    check("اتحرك ٣٦", rows[0]["speed"] == 18.0, rows[0])
    check("فاضل ٧٤", rows[0]["left"] == 74, rows[0])
    check("إمتى يخلص", rows[0]["eta"] == 5, rows[0])

    t = plus.book_speed_text()
    check("فيه السرعة", "18" in t, t[:400])
    check("فيه التخلص", "تخلص في" in t, t[:500])

    # كتاب بطيء
    plus.book_add("alg", "جبر الصف الأول", 200)
    st = plus.load()
    st["book_log"].append({"d": (plus.now_local().date() - dt.timedelta(days=2)).isoformat(),
                           "name": "جبر الصف الأول", "page": 2})
    st["books"][1]["page"] = 2
    plus.save(st)
    t = plus.book_speed_text()
    check("تحذير البطيء", "بطيء في" in t, t[:700])

    # بحث في كلام المدرس
    plus.tnote_add("fiqh", "ركز على أحكام السهو")
    plus.tnote_add("alg", "القانون العام مش مهم")

    rows, err = plus.tnote_find("سهو")
    check("مفيش خطأ", err == "", err)
    check("لقى واحد", len(rows) == 1, rows)
    check("النص صح", "السهو" in rows[0]["t"], rows[0])

    rows, _e = plus.tnote_find("الفقه")
    check("بحث بالمادة", len(rows) == 1, rows)

    rows, err = plus.tnote_find("س")
    check("كلمة قصيرة", rows == [] and "اكتب كلمة" in err, err)

    t = plus.tnote_find_text("قانون")
    check("فيه العنوان", "«قانون»" in t, t[:300])
    check("فيه النص", "القانون العام" in t, t[:400])

    t = plus.tnote_find_text("كيمياء")
    check("مفيش نتايج", "مفيش ملاحظة فيها" in t, t[:300])

    # من الأوامر
    out = plus.handle_command("/bookspeed")
    check("أمر bookspeed", out and "سرعة كتبك" in out[0], (out or [None])[0])
    out = plus.handle_command("/tnotefind سهو")
    check("أمر tnotefind", out and "سهو" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه bookspeed", "/bookspeed" in h)
    check("الدليل فيه tnotefind", "/tnotefind" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سرعة-الكتب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
