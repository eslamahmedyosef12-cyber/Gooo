#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار راجع الصعب والتقرير الأسبوعي التلقائي (البوت الخاص).

    python yosefbot/tests/hardrev_weekly_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hw-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # ---------------- راجع الصعب
    txt, kb = plus.hard_review_text()
    check("مفيش صعب في الأول", "مفيش ملفات معلّمة صعبة" in txt, txt[:120])

    plus.toggle_hard("fiqh", "درس ١")
    plus.toggle_hard("alg", "درس ١")
    plus.mark("alg", "درس ١")  # مخلص → مش داخل المراجعة

    check("اتنين صعبين", len(plus.hard_items()) == 2, plus.hard_items())
    txt, kb = plus.hard_review_text()
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("النص بيقول اتحطوا", "حطيت" in txt, txt[:200])
    check("زرار المراجعة", "p:review" in keys, keys)

    st = plus.load()
    rec = st["items"].get(plus.key("alg", "درس ١")) or {}
    check("الصعب المخلص في مراجعة النهارده", rec.get("next") == plus.today(), rec)
    due = plus.review_items(10)
    check("بيظهر في المراجعة", any(r[0] == "alg" for r in due), due[:3])
    check("غير المكتمل مش في المراجعة", all(r[0] != "fiqh" for r in due), due[:3])
    check("غير المكتمل بيظهر في نص الشاشة", "لسه محتاج تخلصه" in txt, txt[:220])
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("زرار يفتح غير المكتمل", any(k.startswith("p:item:fiqh") for k in keys), keys)

    txt, kb, doc = plus.handle_callback("p:hardrev")
    check("زر راجع الصعب شغال", "الصعبة" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/hardrev")
    check("أمر /hardrev شغال", "الصعبة" in txt, txt[:60])

    # ---------------- التقرير الأسبوعي
    txt, kb = plus.weekly_report_text()
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("التقرير فيه العنوان", "تقرير الأسبوع" in txt, txt[:80])
    check("التقرير فيه التقدم", "%" in txt, txt[:300])
    check("زرار الخطة", "p:weekplan" in keys, keys)

    plus.mark("fiqh", "درس ٢")
    txt, _kb = plus.weekly_report_text()
    check("التقرير بيعد الملفات اللي خلصت", "خلصت" in txt, txt[:200])

    # التقرير بيتبعت الجمعة بس
    st = plus.load()
    st["last_weekly"] = ""
    plus.save(st)
    monday = dt.datetime(2026, 12, 21, 20, 0)  # الاتنين
    check("مش بيتبعت الاتنين", plus.weekly_due(monday) is None)
    friday_early = dt.datetime(2026, 12, 25, 10, 0)
    check("مش بيتبعت الجمعة الصبح", plus.weekly_due(friday_early) is None)
    friday_evening = dt.datetime(2026, 12, 25, 20, 0)
    due = plus.weekly_due(friday_evening)
    check("بيتبعت الجمعة بالليل", due is not None and "تقرير الأسبوع" in due[0],
          due[0][:60] if due else None)
    check("مش بيتكرر نفس الأسبوع", plus.weekly_due(friday_evening) is None)
    check("اتسجل الأسبوع", str(plus.load().get("last_weekly") or "") == plus.weekly_key(),
          plus.load().get("last_weekly"))

    txt, kb, doc = plus.handle_callback("p:weekly")
    check("زر التقرير شغال", "تقرير الأسبوع" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/weekly")
    check("أمر /weekly شغال", "تقرير الأسبوع" in txt, txt[:60])

    keys = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("زر راجع الصعب في المنيو", "p:hardrev" in keys, keys[-8:])
    check("زر التقرير في المنيو", "p:weekly" in keys, keys[-8:])

    # زرار المراجعة في شاشة الصعب
    txt, kb, doc = plus.handle_callback("p:hard")
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("زرار راجع الصعب في شاشة الصعب", "p:hardrev" in keys, keys)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات راجع الصعب والتقرير الأسبوعي ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
