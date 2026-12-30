#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicpace + /todaydone في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tp-")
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
    t = plus.now_local().date()

    # ---------- 1) سرعة المنهج
    txt = plus.topic_pace_text(plus.load())
    check("من غير مواضيع بيقول", "/topic fiqh" in txt, txt[:200])

    st = plus.load()
    st["topics"] = {"fiqh": {
        "الوضوء": {"c": 3, "d": t.isoformat()},
        "الصلاة": {"c": 2, "d": t.isoformat()},
        "الزكاة": {"c": 1, "d": (t - dt.timedelta(days=8)).isoformat()},
    }}
    st["exams"] = {"fiqh": (t + dt.timedelta(days=14)).isoformat()}
    plus.save(st)

    rows = plus.topic_pace_rows(plus.load())
    check("٤ أسابيع", len(rows) == 4, len(rows))
    check("الأسبوع ده ٢", rows[0]["n"] == 2, rows[0])
    check("اللي فات ١", rows[1]["n"] == 1, rows[1])
    txt = plus.topic_pace_text(plus.load())
    check("النص فيه الإيقاع", "إيقاعك" in txt, txt[:400])
    check("النص فيه أقرب امتحان", "أقرب امتحان" in txt, txt[:500])

    # ---------- 2) حصيلة النهاردة
    txt = plus.today_done_text(plus.load())
    check("من غير حاجة بيقول", "لسه مفيش" in txt, txt[:200])

    st = plus.load()
    st["items"] = {"fiqh::الوضوء": {"done": t.isoformat(), "reviews": 1,
                                    "next": "", "saved": False}}
    st["grades"] = {"fiqh": [{"s": 18, "m": 20, "w": 0, "t": "أ", "d": t.isoformat()}]}
    st["sessions_log"] = [{"ts": t.isoformat() + "T10:00:00", "min": 40},
                          {"ts": t.isoformat() + "T18:00:00", "min": 30}]
    plus.save(st)

    d = plus.today_done()
    check("ملف واحد", d["files"] == 1, d)
    check("درجة واحدة", d["grades"] == 1, d)
    check("جلستين", d["sessions"] == 2, d)
    check("٧٠ دقيقة", d["minutes"] == 70, d)
    txt = plus.today_done_text(plus.load())
    check("النص فيه الملفات", "ملفات خلصتها" in txt, txt[:400])
    check("النص فيه ساعة", "ساعة تركيز" in txt, txt[:500])

    res = plus.handle_command("/topicpace")
    check("أمر المنهج شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/todaydone")
    check("أمر الحصيلة شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سرعة المنهج وحصيلة النهاردة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
