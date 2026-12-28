#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أثقل يوم /classload + بحث في الأسئلة /doubtfind (البوت الخاص).

    python yosefbot/tests/classload_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cl-")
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
    check("مفيش جدول", "مفيش حصص في جدولك" in plus.class_load_text())

    today_d = plus.now_local().date()
    # يوم مزحوم: نفس يوم الأسبوع بتاع النهارده، ٣ حصص
    plus.class_add(plus.DAY_AR[today_d.weekday()], 1, "fiqh")
    plus.class_add(plus.DAY_AR[today_d.weekday()], 2, "alg")
    plus.class_add(plus.DAY_AR[today_d.weekday()], 3, "fiqh")

    rows = plus.class_load_rows()
    check("٧ أيام", len(rows) == 7, len(rows))
    today_row = [r for r in rows if r["d"] == today_d.weekday()][0]
    check("٣ حصص النهارده", today_row["lessons"] == 3, today_row)
    check("تركيز صفر", today_row["focus"] == 0, today_row)

    t = plus.class_load_text()
    check("فيه التحذير", "٣ حصص أو أكتر" in t, t[:600])
    check("فيه اليوم", plus.DAY_AR[today_d.weekday()] in t, t[:500])
    check("فيه أثقل يوم", "أثقل يوم" in t, t[:700])

    # تركيز في نفس اليوم
    st = plus.load()
    st["minutes_by_day"] = {today_d.isoformat(): 45}
    st["items"]["alg::المعادلات"] = {"done": today_d.isoformat(), "reviews": 0,
                                     "next": "", "saved": False}
    plus.save(st)

    rows = plus.class_load_rows()
    today_row = [r for r in rows if r["d"] == today_d.weekday()][0]
    check("التركيز ظهر", today_row["focus"] == 45, today_row)
    check("الملف ظهر", today_row["files"] == 1, today_row)
    t = plus.class_load_text()
    check("التحذير راح", "ما فيش تركيز مسجل" not in t, t[:600])
    check("فيه أكتر يوم بتذاكر", "أكتر يوم بتذاكر" in t, t[:700])

    # بحث في الأسئلة
    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم في الميراث؟")
    plus.doubt_add("alg", "إمتى أستخدم القانون العام؟")
    plus.doubt_add("fiqh", "إيه شروط صحة الوضوء؟")

    rows, err = plus.doubt_find("ميراث")
    check("مفيش خطأ", err == "", err)
    check("لقى واحد", len(rows) == 1, rows)
    check("النص صح", "الميراث" in rows[0]["q"], rows)

    rows, _e = plus.doubt_find("وضوء")
    check("لقى الوضوء", len(rows) == 1, rows)

    rows, _e = plus.doubt_find("الفقه")
    check("بحث باسم المادة", len(rows) == 2, rows)

    rows, err = plus.doubt_find("س")
    check("كلمة قصيرة", rows == [] and "اكتب كلمة" in err, err)

    t = plus.doubt_find_text("قانون")
    check("فيه العنوان", "فيها «قانون»" in t, t[:300])
    check("فيه النص", "القانون العام" in t, t[:400])

    t = plus.doubt_find_text("كيمياء")
    check("مفيش نتايج", "مفيش سؤال فيه الكلمة" in t, t[:300])

    # المقفول بيبان مع علامة
    plus.doubt_done(1)
    t = plus.doubt_find_text("ميراث")
    check("المقفول بعلامة", "✅" in t, t[:400])

    # من الأوامر
    out = plus.handle_command("/classload")
    check("أمر classload", out and "جدولك مقابل مذاكرتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/doubtfind ميراث")
    check("أمر doubtfind", out and "ميراث" in out[0], (out or [None])[0])
    out = plus.handle_command("/doubtfind")
    check("doubtfind لوحده", out and "اكتب كلمة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه classload", "/classload" in h)
    check("الدليل فيه doubtfind", "/doubtfind" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حمولة-الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
