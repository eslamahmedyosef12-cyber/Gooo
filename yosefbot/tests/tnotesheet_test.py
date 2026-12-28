#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة كلام المدرس /tnotesheet + حصيلة أسئلتك /doubtstats (البوت الخاص).

    python yosefbot/tests/tnotesheet_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ts-")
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

    # ورقة فاضية
    raw = plus.tnotes_sheet_txt()
    check("بايتس", isinstance(raw, bytes), type(raw))
    body = raw.decode("utf-8")
    check("فيه العنوان", "كلام المدرس" in body, body[:150])
    check("فيه مفيش", "مفيش ملاحظات" in body, body[:200])
    check("فيه عدد", "عدد الملاحظات: 0" in body, body[:200])

    # ملاحظات
    plus.tnote_add("fiqh", "ركز على أحكام السهو")
    plus.tnote_add("alg", "القانون العام مش هيجي")
    plus.tnote_add("fiqh", "الواجب صفحة ٢٠")

    body = plus.tnotes_sheet_txt().decode("utf-8")
    check("عدد ٣", "عدد الملاحظات: 3" in body, body[:300])
    check("فيه الفقه", "الفقه" in body, body[:500])
    check("فيه الجبر", "الجبر" in body, body[:500])
    check("فيه الملاحظتين", "أحكام السهو" in body and "صفحة ٢٠" in body, body[:700])

    # ترتيب بأقرب حصة
    today_d = plus.now_local().date()
    plus.class_add(plus.DAY_AR[today_d.weekday()], 1, "alg")
    body = plus.tnotes_sheet_txt().decode("utf-8")
    check("فيه النهارده", "الحصة النهارده" in body, body[:700])
    check("فيه مفيش حصة", "مفيش حصة في الجدول" in body, body[:700])
    check("الترتيب", body.index("الجبر") < body.index("الفقه"), body[:700])

    # حصيلة الأسئلة
    t = plus.doubt_stats_text()
    check("مفيش أسئلة", "مسجلتش أي سؤال" in t, t[:200])

    plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟")
    plus.doubt_add("fiqh", "إيه شروط صحة الوضوء؟")
    plus.doubt_add("alg", "إمتى أستخدم القانون العام؟")
    plus.doubt_done(1)

    s = plus.doubt_stats()
    check("٣ إجمالي", s["total"] == 3, s)
    check("١ مقفول", s["closed"] == 1, s)
    check("٢ مفتوح", s["open"] == 2, s)
    check("العمر صفر", s["avg_age"] == 0.0, s["avg_age"])

    t = plus.doubt_stats_text()
    check("فيه الإجمالي", "3" in t, t[:400])
    check("فيه المقفول", "قفلت" in t, t[:400])
    check("فيه المواد", "الفقه" in t, t[:600])
    check("فيه الجبر", "الجبر" in t, t[:600])

    # سؤال قديم
    st = plus.load()
    for r in st["doubts"]:
        if not r.get("done"):
            r["d"] = (today_d - dt.timedelta(days=9)).isoformat()
    plus.save(st)
    s = plus.doubt_stats()
    check("الأقدم ٩", s["oldest"] == 9, s)
    t = plus.doubt_stats_text()
    check("فيه تحذير القديم", "doubtstale" in t, t[:700])

    # كل حاجة اتقفلت
    st = plus.load()
    for r in st["doubts"]:
        r["done"] = plus.today()
    plus.save(st)
    t = plus.doubt_stats_text()
    check("كله اتقفل", "كل أسئلتك اتقفلت" in t, t[:400])

    # من الأوامر
    out = plus.handle_command("/tnotesheet")
    check("أمر tnotesheet", out and out[2] == "tnotesheet", (out or [None])[0])
    out = plus.handle_command("/doubtstats")
    check("أمر doubtstats", out and "حصيلة أسئلتك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه tnotesheet", "/tnotesheet" in h)
    check("الدليل فيه doubtstats", "/doubtstats" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ورقة-كلام-المدرس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
