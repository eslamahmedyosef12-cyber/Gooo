#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار مراجعة الملاحظات (البوت الخاص).

    python yosefbot/tests/notes_review_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nr-")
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
    st["notes"] = {}
    st["notes_reviewed"] = {}
    st["exams"] = {}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس 1"}, {"t": "درس 2"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس 1"}]},
    ])

    # ---------- مفيش ملاحظات
    reset()
    picked, text = plus.notes_review()
    check("من غير ملاحظات", picked == [] and "مفيش ملاحظات" in text, text[:100])

    # ---------- ملاحظات موجودة
    st = plus.load()
    st["notes"][plus.key("fiqh", "درس 1")] = "الفرق بين الواجب والسنة"
    st["notes"][plus.key("fiqh", "درس 2")] = "شروط الصلاة"
    st["notes"][plus.key("alg", "درس 1")] = "قانون المعادلة"
    plus.save(st)

    pool = plus.notes_review_pool()
    check("كل الملاحظات في القائمة", len(pool) == 3, len(pool))
    picked, text = plus.notes_review()
    check("٣ ملاحظات للمراجعة", len(picked) == 3, picked)
    check("النص فيه المحتوى", "الفرق بين الواجب" in text or "شروط الصلاة" in text, text[:300])
    check("النص فيه أمر الإنهاء", "/notesreview done" in text, text[-120:])

    # ---------- امتحان قريب يخلي المادة تيجي الأول
    plus.set_exam("alg", (dt.date.today() + dt.timedelta(days=1)).isoformat())
    pool = plus.notes_review_pool()
    check("مادة امتحانها أقرب بتيجي الأول", pool[0]["sid"] == "alg", [(p["sid"], p["exam_days"]) for p in pool])

    # ---------- تعليم المراجعة
    msg = plus.notes_review_done()
    check("المراجعة اتسجلت", "اتسجلت" in msg, msg)
    stats = plus.notes_review_stats()
    check("مراجعة النهارده ٣", stats["reviewed_today"] == 3, stats)
    check("مفيش ملاحظة عمرها ما اتراجعت", stats["never"] == 0, stats)

    # ---------- بعد المراجعة، الملاحظات المتراجعة تروح لآخر القائمة
    pool = plus.notes_review_pool()
    check("المراجعة بترجع لآخر القائمة", all(p["last"] for p in pool), pool)

    # ---------- النص العام بيقول لو فيه ملاحظات ما اتراجعتش
    st = plus.load()
    st["notes"][plus.key("fiqh", "درس 1")] = "ملاحظة جديدة"
    st["notes_reviewed"] = {}
    plus.save(st)
    text = plus.notes_digest_text(None)
    check("النص بيحذر من ملاحظات ما اتراجعتش", "ما اتراجعت" in text, text[-200:])

    # ---------- الأمر
    out = plus.handle_command("/notesreview", sections=plus.SECTIONS)
    check("أمر /notesreview شغال", out and "راجع ملاحظاتك" in out[0], out and out[0][:80])
    out = plus.handle_command("/notesreview done", sections=plus.SECTIONS)
    check("أمر /notesreview done شغال", out and "اتسجلت" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات مراجعة الملاحظات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
