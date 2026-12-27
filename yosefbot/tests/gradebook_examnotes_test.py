#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: دفتر درجات مادة /gradebook + ملاحظات الامتحان لمادة /examnotes (الخاص).

    python yosefbot/tests/gradebook_examnotes_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gb-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])

    # ---------- دفتر الدرجات
    rows, err = plus.gradebook("nope")
    check("مادة غلط", rows is None and "مش موجودة" in err, err)
    txt = plus.gradebook_text("fiqh")
    check("مفيش درجات", "مفيش درجات" in txt, txt[:150])

    plus.add_grade("fiqh", "18/20", "اختبار")
    plus.add_grade("fiqh", "12/20", "واجب")
    plus.add_grade("fiqh", "10/10", "")
    rows, err = plus.gradebook("fiqh")
    check("٣ درجات", len(rows) == 3, rows)
    check("النسبة", [r["pct"] for r in rows] == [90, 60, 100], rows)
    check("النوع محفوظ", rows[0]["t"] == "اختبار", rows[0])

    txt = plus.gradebook_text("fiqh")
    check("عنوان", "دفتر درجات" in txt and "الفقه" in txt, txt[:150])
    check("المتوسط", "83%" in txt, txt[:400])
    check("أحسن وأقل", "100%" in txt and "60%" in txt, txt[:500])
    check("النوع في السطر", "اختبار" in txt, txt[:500])

    # الاتجاه
    plus.add_grade("fiqh", "9/10", "")
    txt = plus.gradebook_text("fiqh")
    check("الاتجاه", "الاتجاه:" in txt, txt[-200:])

    # مادة تانية متأثرش
    rows2, _ = plus.gradebook("nahw")
    check("مادة تانية فاضية", rows2 == [], rows2)

    # ---------- ملاحظات الامتحان لمادة معينة
    plus.add_note("fiqh", "الوضوء", "راجع الخطوات")
    plus.add_note("nahw", "المرفوعات", "الفاعل والمفعول")

    t_all = plus.exam_notes_text()
    check("من غير مادة", "ملاحظات قبل الامتحان" in t_all, t_all[:150])

    t_fiqh = plus.exam_notes_text("fiqh")
    check("لمادة معينة", "الفقه" in t_fiqh, t_fiqh[:200])
    check("فيه ملاحظة المادة", "الوضوء" in t_fiqh, t_fiqh[:300])
    check("مش فيه مادة تانية", "المرفوعات" not in t_fiqh, t_fiqh[:300])

    t_nahw = plus.exam_notes_text("nahw")
    check("المادة التانية", "المرفوعات" in t_nahw and "الوضوء" not in t_nahw, t_nahw[:300])

    t_bad = plus.exam_notes_text("nope")
    check("مادة غلط", "مش موجودة" in t_bad, t_bad[:150])

    # ---------- من الأوامر
    out = plus.handle_command("/gradebook fiqh")
    check("أمر gradebook", out and "دفتر درجات" in out[0], (out or [None])[0])
    out = plus.handle_command("/دفتر_درجاتي fiqh")
    check("العربي دفتر", out and "دفتر درجات" in out[0], (out or [None])[0])
    out = plus.handle_command("/examnotes nahw")
    check("أمر examnotes بمادة", out and "المرفوعات" in out[0] and "الوضوء" not in out[0],
          (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه gradebook", "/gradebook" in h, "")
    check("examnotes مرة واحدة", h.count("/examnotes") == 1, h.count("/examnotes"))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات دفتر الدرجات وملاحظات الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
