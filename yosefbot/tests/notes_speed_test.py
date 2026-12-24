#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ملاحظات المادة وجدول السرعة (البوت الخاص).

    python yosefbot/tests/notes_speed_test.py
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
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 5)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "درس 1"}]},
    ])
    today = dt.date.today()

    # ---------- ملاحظات فاضية
    reset()
    text = plus.notes_digest_text(None)
    check("مفيش ملاحظات", "مفيش ملاحظات" in text, text[:100])
    text = plus.notes_digest_text("fiqh")
    check("مفيش ملاحظات لمادة", "مفيش ملاحظات" in text, text[:100])
    check("مادة غلط", "مش موجودة" in plus.notes_digest_text("bad"), plus.notes_digest_text("bad")[:60])

    # ---------- ملاحظات موجودة
    st = plus.load()
    st["notes"][plus.key("fiqh", "درس 1")] = "الفرق بين الواجب والسنة"
    st["notes"][plus.key("fiqh", "درس 2")] = "شروط الصلاة"
    st["notes"][plus.key("alg", "درس 1")] = "قانون المعادلة"
    plus.save(st)

    rows = plus.subject_notes_digest("fiqh")
    check("ملاحظتين في الفقه", len(rows) == 2, rows)
    check("النص فيه الملاحظة", "الفرق بين الواجب والسنة" in rows[0][1], rows[0])
    text = plus.notes_digest_text("fiqh")
    check("نص المادة فيه العنوان", "ملاحظات الفقه" in text, text[:80])
    check("نص المادة فيه الملاحظتين", text.count("•") == 2, text[:300])

    text = plus.notes_digest_text(None)
    check("النظرة العامة فيها الفقه", "الفقه" in text, text[:200])
    check("النظرة العامة فيها الجبر", "الجبر" in text)
    check("النظرة العامة فيها الإجمالي", "3" in text, text[-200:])
    check("النحو مش موجود", "النحو" not in text, text[:300])

    # ---------- السرعة
    reset()
    text = plus.speed_text()
    check("مفيش سرعة من غير إنجاز", "مفيش إنجاز" in text, text[:100])

    st = plus.load()
    yday = (today - dt.timedelta(days=1)).isoformat()
    for i in (1, 2, 3):
        st["items"][plus.key("fiqh", "درس %d" % i)] = {"done": yday, "reviews": 0, "next": "", "saved": False}
    st["items"][plus.key("alg", "درس 1")] = {"done": (today - dt.timedelta(days=5)).isoformat(),
                                             "reviews": 0, "next": "", "saved": False}
    plus.save(st)

    table = plus.speed_table(plus.load())
    check("الجدول فيه الفقه", any(r["k"] == "fiqh" for r in table), table)
    fiqh = next(r for r in table if r["k"] == "fiqh")
    check("معدل الفقه أعلى من الجبر",
          fiqh["rate"] > next(r for r in table if r["k"] == "alg")["rate"], table)
    text = plus.speed_text()
    check("النص فيه أسرع مادة", "أسرع مادة" in text, text[:300])
    check("النص فيه أبطأ مادة", "أبطأ مادة" in text, text[:300])
    check("النص فيه المواد الواقفة", "واقفة" in text, text[-300:])

    # ---------- الأوامر
    out = plus.handle_command("/notes fiqh", sections=plus.SECTIONS)
    check("أمر /notes بمادة", out and "ملاحظات الفقه" in out[0], out and out[0][:80])
    out = plus.handle_command("/notes", sections=plus.SECTIONS)
    check("أمر /notes عام", out and "ملاحظاتي حسب المادة" in out[0], out and out[0][:80])
    out = plus.handle_command("/speed", sections=plus.SECTIONS)
    check("أمر /speed شغال", out and "سرعتك" in out[0], out and out[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        for f in FAILS:
            print(" -", f)
        return 1
    print("كل اختبارات ملاحظات المادة والسرعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
