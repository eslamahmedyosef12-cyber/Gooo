#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ملف الإنجاز وجودة المذاكرة (البوت الخاص).

    python yosefbot/tests/summary_quality_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sq-")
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
    for k in ("items", "notes", "notes_reviewed", "grades", "exam_results", "targets"):
        st[k] = {}
    st["minutes"] = 0
    st["focus_sessions"] = 0
    st["minutes_by_day"] = {}
    st["xp"] = 0
    st["streak"] = 0
    st["best_streak"] = 0
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])

    # ---------- فاضي
    reset()
    text = plus.summary_text()
    check("ملف الإنجاز بيشتغل فاضي", "ملف إنجازك" in text, text[:80])
    check("بيقول ٠٪", "0%" in text, text[:200])
    text = plus.quality_report_text()
    check("جودة فاضية بتشرح", "لسه مفيش ملفات" in text, text[:100])

    # ---------- بيانات
    reset()
    plus.mark("fiqh", "درس 1")
    plus.mark("fiqh", "درس 2")
    plus.add_grade("fiqh", "18/20")
    plus.add_exam_result("fiqh", "17", "20")
    st = plus.load()
    st["minutes"] = 120
    st["focus_sessions"] = 4
    st["minutes_by_day"] = {dt.date.today().isoformat(): 60,
                            (dt.date.today() - dt.timedelta(days=1)).isoformat(): 60}
    st["streak"] = 5
    st["best_streak"] = 9
    st["xp"] = 300
    plus.save(st)
    plus.add_note("fiqh", "درس 1", "ملاحظة عن الواجب")

    d = plus.term_summary()
    check("إجمالي ٢ ملف", d["done"] == 2, d["done"])
    check("النسبة ٣٣٪", d["pct"] == 33, d["pct"])
    check("المواد ٢", d["subjects"] == 2, d["subjects"])
    check("المعدل موجود", d["gpa"] is not None, d["gpa"])
    check("نتيجة امتحان واحدة", d["exams"] == 1, d["exams"])
    check("متوسط الامتحان ٨٥", int(round(d["exam_avg"] or 0)) == 85, d["exam_avg"])
    check("أيام نشاط ٢", d["active_days"] == 2, d["active_days"])
    check("ملاحظة واحدة", d["notes"] == 1, d["notes"])

    text = plus.summary_text()
    check("النص فيه المنهج", "المنهج" in text, text[:200])
    check("النص فيه المعدل", "المعدل" in text, text[:400])
    check("النص فيه التركيز", "تركيز" in text, text[:400])
    check("النص فيه السلسلة", "السلسلة" in text, text[:500])

    # ---------- جودة المذاكرة
    q = plus.study_quality()
    check("جودة: ٢ ملف", q["done"] == 2, q)
    check("جودة: واحد فيه ملاحظة", q["with_notes"] == 1, q)
    text = plus.quality_report_text()
    check("جودة: النص فيه النسبة", "50%" in text, text[:300])
    check("جودة: فيه نصايح", "عايز تتحسن" in text or "منظّمة" in text, text[-300:])

    # ملف صعب
    plus.toggle_hard("fiqh", "درس 2")
    check("جودة: الملف الصعب اتعد", plus.study_quality()["hard"] == 1, plus.study_quality())

    # ---------- الأوامر
    out = plus.handle_command("/summary", sections=plus.SECTIONS)
    check("أمر /summary شغال", out and "ملف إنجازك" in out[0], out and out[0][:80])
    out = plus.handle_command("/quality", sections=plus.SECTIONS)
    check("أمر /quality شغال", out and "جودة مذاكرتك" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات ملف الإنجاز وجودة المذاكرة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
