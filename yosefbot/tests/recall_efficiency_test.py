#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار الاسترجاع النشط /recall وكفاءة وقتك /efficiency (البوت الخاص).

    python yosefbot/tests/recall_efficiency_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-re-")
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
    st["pending_note"] = None
    st["sessions_log"] = []
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()
    t = plus.now_local().date()

    # ---------- مفيش ملفات
    check("مفيش اختيار", plus.recall_pick() is None, plus.recall_pick())
    text = plus.recall_text()
    check("النص بيشرح", "مفيش ملفات" in text, text[:150])

    # ---------- ملف مخلص من غير ملاحظة
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": (t - dt.timedelta(days=2)).isoformat()}
    st["items"][plus.key("fiqh", "درس 2")] = {"done": t.isoformat()}
    plus.save(st)

    pick = plus.recall_pick()
    check("اختار الأقدم", pick is not None and pick[3] == "درس 1", pick)
    text = plus.recall_text()
    check("النص فيه الملف", "درس 1" in text, text[:300])
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه تعليمات", "اكتب" in text, text)
    check("حجز الملاحظة", plus.pending_note() is not None, plus.pending_note())

    # ---------- كل الملفات عليها ملاحظات → أقدم مراجعة
    st = plus.load()
    st["notes"] = {plus.key("fiqh", "درس 1"): "أ", plus.key("fiqh", "درس 2"): "ب"}
    st["notes_reviewed"] = {plus.key("fiqh", "درس 1"): (t - dt.timedelta(days=9)).isoformat(),
                            plus.key("fiqh", "درس 2"): t.isoformat()}
    st["pending_note"] = None
    plus.save(st)
    pick = plus.recall_pick()
    check("وقع على أقدم مراجعة", pick is not None and pick[3] == "درس 1", pick)

    # ---------- كفاءة الوقت
    rows = plus.efficiency_rows()
    check("في صفوف", len(rows) >= 1, rows)
    text = plus.efficiency_text()
    check("النص بيشرح", "لسه مفيش بيانات" in text or "مفيش تركيز" in text, text[:200])

    # ---------- تركيز + إنجاز
    st = plus.load()
    st["sessions_log"] = [{"ts": t.isoformat() + "T10:00:00", "min": 60, "sid": "fiqh"},
                          {"ts": t.isoformat() + "T12:00:00", "min": 30, "sid": "alg"}]
    st["items"][plus.key("fiqh", "درس 1")] = {"done": t.isoformat()}
    st["items"][plus.key("fiqh", "درس 2")] = {"done": t.isoformat()}
    st["items"][plus.key("alg", "درس 1")] = {"done": t.isoformat()}
    plus.save(st)

    rows = plus.efficiency_rows()
    fiqh = [r for r in rows if r["sid"] == "fiqh"]
    check("فقه موجود", bool(fiqh), rows)
    text = plus.efficiency_text()
    check("النص فيه دقيقة/ملف", "دقيقة/ملف" in text, text)
    check("النص فيه أغلى مادة", "أغلى مادة" in text, text)
    check("النص فيه الفقه", "الفقه" in text, text)

    # ---------- الأوامر
    res = plus.handle_command("/recall")
    check("الأمر /recall شغال", res is not None and res[0] and "استرجاع" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/efficiency")
    check("الأمر /efficiency شغال", res is not None and res[0] and "كفاءة" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الاسترجاع والكفاءة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
