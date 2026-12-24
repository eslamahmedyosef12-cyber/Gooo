#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ملاحظات محتاجة مراجعة /notesstale وجاهزيتك للامتحان /examready (البوت الخاص).

    python yosefbot/tests/notesstale_examready_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ns-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["notes"] = {}
    st["notes_reviewed"] = {}
    st["exams"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()
    today = plus.now_local().date()

    # ---------- ملاحظات: مفيش
    check("مفيش ملاحظات", plus.stale_notes() == [], plus.stale_notes())
    text = plus.stale_notes_text()
    check("النص بيقول تمام", "ات راجعت قريب" in text or "كل ملاحظاتك" in text, text[:150])

    # ---------- ملاحظة ما اتراجعتش + ملاحظة حديثة + ملاحظة قديمة
    st = plus.load()
    st["notes"] = {"fiqh::درس 1": "النية شرط", "fiqh::درس 2": "الوضوء",
                   "alg::درس 1": "قانون الجمع"}
    st["notes_reviewed"] = {"fiqh::درس 2": today.isoformat(),
                            "alg::درس 1": (today - dt.timedelta(days=40)).isoformat()}
    plus.save(st)

    rows = plus.stale_notes(30)
    keys = [r["k"] for r in rows]
    check("اتنين محتاجين مراجعة", len(rows) == 2, rows)
    check("اللي ما اتراجعش موجود", "fiqh::درس 1" in keys, keys)
    check("القديم موجود", "alg::درس 1" in keys, keys)
    check("الحديث مش موجود", "fiqh::درس 2" not in keys, keys)
    check("اللي ما اتراجعش الأول", rows[0]["k"] == "fiqh::درس 1", rows[0])
    check("عمر القديم ٤٠", [r["age"] for r in rows if r["k"] == "alg::درس 1"][0] == 40, rows)

    text = plus.stale_notes_text()
    check("النص فيه ما اتراجعتش", "ما اتراجعتش" in text, text[:300])
    check("النص فيه القديمة", "مر عليها" in text, text)
    check("النص فيه العدد", "من" in text and "3" in text, text)
    check("النص فيه النصيحة", "/notesreview" in text, text)

    # ---------- جاهزية الامتحانات
    check("مفيش امتحانات", plus.exam_readiness() == [], plus.exam_readiness())
    text = plus.exam_ready_text()
    check("النص بيشرح التسجيل", "/exam" in text, text[:150])

    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=4)).isoformat(),
                   "alg": (today + dt.timedelta(days=1)).isoformat(),
                   "old": (today - dt.timedelta(days=2)).isoformat()}
    st["items"]["fiqh::درس 1"] = {"done": today.isoformat()}
    st["items"]["fiqh::درس 2"] = {"done": today.isoformat()}
    plus.save(st)

    rows = plus.exam_readiness()
    check("امتحانين جايين (القديم مستبعد)", len(rows) == 2, rows)
    check("الأقرب الأول", rows[0]["k"] == "alg", rows[0])
    check("الجبر ٠٪", rows[0]["pct"] == 0 and rows[0]["done"] == 0, rows[0])
    check("الفقه ٥٠٪", rows[1]["pct"] == 50 and rows[1]["done"] == 2, rows[1])
    check("الجبر محتاج ملفين في يوم", abs(rows[0]["per_day"] - 2.0) < 0.01, rows[0])
    check("الفقه محتاج ٠.٥ في اليوم", abs(rows[1]["per_day"] - 0.5) < 0.01, rows[1])

    text = plus.exam_ready_text()
    check("النص فيه بكرة", "بكرة" in text, text[:300])
    check("النص فيه بعد ٤ يوم", "بعد 4 يوم" in text, text)
    check("النص فيه النسبة", "50%" in text, text)
    check("النص فيه المعدل اليومي", "كل يوم" in text, text)
    check("النص فيه أقل مادة", "أقل مادة جاهزة" in text, text)

    # ---------- مادة خلصت
    st = plus.load()
    st["items"]["alg::درس 1"] = {"done": today.isoformat()}
    st["items"]["alg::درس 2"] = {"done": today.isoformat()}
    plus.save(st)
    rows = plus.exam_readiness()
    alg = [r for r in rows if r["k"] == "alg"][0]
    check("الجبر خلص ١٠٠٪", alg["pct"] == 100, alg)
    check("مفيش معدل مطلوب", alg["per_day"] == 0, alg)
    text = plus.exam_ready_text()
    check("النص بيقول راجع بس", "راجع بس" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/notesstale")
    check("الأمر /notesstale شغال", res is not None and res[0] and "محتاجة مراجعة" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/examready")
    check("الأمر /examready شغال", res is not None and res[0] and "جاهزيتك" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الملاحظات القديمة وجاهزية الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
