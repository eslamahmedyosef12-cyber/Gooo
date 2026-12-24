#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار سجل المشتتات /distract و أسباب الأخطاء /miss (البوت الخاص).

    python yosefbot/tests/distract_miss_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-dm-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    st["distractions"] = []
    st["misses"] = []
    plus.save(st)

    # ---------- المشتتات
    text = plus.distraction_text(7)
    check("مفيش مشتتات", "مفيش مشتتات مسجلة" in text, text[:200])
    check("النص فيه الأمر", "/distract" in text, text)

    ok, msg = plus.add_distraction("", 5)
    check("سبب فاضي مرفوض", not ok, msg)
    ok, msg = plus.add_distraction("الموبايل", "abc")
    check("دقايق غلط مرفوضة", not ok, msg)
    ok, msg = plus.add_distraction("الموبايل", 5000)
    check("دقايق كبيرة مرفوضة", not ok, msg)

    ok, msg = plus.add_distraction("الموبايل", 10)
    check("اتسجل مشتت", ok and len(plus.load()["distractions"]) == 1, msg)
    plus.add_distraction("الموبايل", 5)
    plus.add_distraction("يوتيوب", 20)
    rows = plus.distraction_rows(7)
    check("٣ صفوف", len(rows) == 3, rows)
    s = plus.distraction_stats(7)
    check("العدد ٣", s["count"] == 3, s)
    check("الدقايق ٣٥", s["minutes"] == 35, s)
    check("الموبايل الأول", s["top"][0]["w"] == "الموبايل" and s["top"][0]["n"] == 2, s["top"])

    text = plus.distraction_text(7)
    check("النص فيه الموبايل", "الموبايل" in text, text)
    check("النص فيه الدقايق", "35" in text, text)
    check("النص فيه نصيحة", "💡" in text, text)

    # قديم مش بيتحسب في ٧ أيام
    st = plus.load()
    old = (plus.dt.date.fromisoformat(plus.today()) - plus.dt.timedelta(days=20)).isoformat()
    st["distractions"].append({"d": old, "t": old + "T10:00:00", "w": "قديم", "m": 60})
    plus.save(st)
    s = plus.distraction_stats(7)
    check("القديم برّه الأسبوع", s["count"] == 3 and s["minutes"] == 35, s)
    s30 = plus.distraction_stats(30)
    check("القديم داخل في ٣٠ يوم", s30["count"] == 4 and s30["minutes"] == 95, s30)

    # ---------- أسباب الأخطاء
    text = plus.miss_text()
    check("مفيش غلطات", "مفيش غلطات مسجلة" in text, text[:200])
    check("النص فيه مثال", "/miss" in text, text)

    ok, msg = plus.add_miss("مش_موجودة", "غفلة")
    check("مادة غلط مرفوضة", not ok, msg)
    ok, msg = plus.add_miss("fiqh", "")
    check("سبب فاضي مرفوض", not ok, msg)

    ok, msg = plus.add_miss("fiqh", "غفلة")
    check("اتسجلت غلطة", ok, msg)
    plus.add_miss("fiqh", "غفله")
    plus.add_miss("fiqh", "استعجلت في الحل")
    plus.add_miss("fiqh", "مش فاهم")
    plus.add_miss("alg", "نسيت القانون")

    check("تحويل الغفلة", plus._miss_reason_key("غفله") == "غفلة", plus._miss_reason_key("غفله"))
    check("تحويل مش فاهم", plus._miss_reason_key("مش فاهم") == "مش فاهم",
          plus._miss_reason_key("مش فاهم"))
    check("سبب حر بيفضل", plus._miss_reason_key("حاجة تانية") == "حاجة تانية",
          plus._miss_reason_key("حاجة تانية"))

    stats = plus.miss_reason_stats()
    check("٥ غلطات", stats["total"] == 5, stats)
    check("الغفلة الأول", stats["rows"][0] == ("غفلة", 3), stats["rows"])
    check("نسبة الغفلة ٦٠٪", int(round(stats["pct"]["غفلة"])) == 60, stats["pct"])

    text = plus.miss_text()
    check("النص فيه الإجمالي", "5" in text, text[:300])
    check("النص فيه الغفلة", "غفلة" in text, text)
    check("النص فيه نصيحة", "💡" in text, text)

    alg_stats = plus.miss_reason_stats("alg")
    check("فلترة المادة", alg_stats["total"] == 1, alg_stats)

    # ---------- الأوامر
    res = plus.handle_command("/distract الموبايل 15")
    check("الأمر /distract شغال", res and res[0] and "الموبايل" in res[0], (res or [None])[0])
    check("اتزاد في الحفظ", len(plus.load()["distractions"]) == 5, len(plus.load()["distractions"]))
    res = plus.handle_command("/distractstats")
    check("الأمر /distractstats شغال", res and res[0] and "سجل المشتتات" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/miss fiqh قراءة السؤال")
    check("الأمر /miss شغال", res and res[0] and "اتسجلت" in res[0], (res or [None])[0])
    res = plus.handle_command("/missstats")
    check("الأمر /missstats شغال", res and res[0] and "أسباب أخطائك" in res[0],
          (res or [None])[0])

    hl = plus.help_text()
    for cmd in ("/distract", "/miss", "/missstats"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المشتتات وأسباب الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
