#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كل ملاحظات مادة /subjectnotes (البوت الخاص).

    python yosefbot/tests/subjectnotes_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sn-")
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
    today = plus.now_local().date().isoformat()

    check("مادة غلط", "مش موجودة" in plus.subject_notes_text("nope"), "")
    txt = plus.subject_notes_text("fiqh")
    check("مفيش ملاحظات", "مفيش ملاحظات" in txt, txt[:150])

    plus.add_note("fiqh", "الوضوء", "راجع الخطوات بالترتيب")
    plus.add_note("fiqh", "الصلاة", "الأركان والشروط")
    plus.add_note("nahw", "المرفوعات", "الفاعل")
    st = plus.load()
    st.setdefault("notes_reviewed", {})[plus.key("fiqh", "الوضوء")] = today
    plus.save(st)

    rows = plus.subject_notes_rows("fiqh")
    check("٢ ملاحظات", len(rows) == 2, rows)
    check("مرتبة", rows[0]["title"] <= rows[1]["title"], rows)

    txt = plus.subject_notes_text("fiqh")
    check("عنوان", "ملاحظات الفقه" in txt, txt[:150])
    check("فيه العدد", "2</b> ملاحظة" in txt, txt[:200])
    check("فيه النص", "راجع الخطوات بالترتيب" in txt, txt[:400])
    check("فيه التانية", "الأركان والشروط" in txt, txt[:500])
    check("فيه المراجعة", "آخر مراجعة" in txt, txt[:600])
    check("فيه اللي ما اتراجعش", "ما اتراجعتش" in txt, txt[:250])
    check("مش فيه مادة تانية", "الفاعل" not in txt, txt[:600])

    # أكتر من ٨ ملاحظات
    for i in range(9):
        plus.add_note("fiqh", "ملف%d" % i, "ملاحظة رقم %d" % i)
    txt = plus.subject_notes_text("fiqh")
    check("بيقص", "كمان" in txt and "/notesfile fiqh" in txt, txt[-300:])

    # ---------- من الأوامر
    out = plus.handle_command("/subjectnotes fiqh")
    check("أمر subjectnotes", out and "ملاحظات الفقه" in out[0], (out or [None])[0])
    out = plus.handle_command("/ملاحظات_مادة nahw")
    check("العربي ملاحظات_مادة", out and "ملاحظات النحو" in out[0], (out or [None])[0])
    out = plus.handle_command("/subjectnotes")
    check("من غير مادة", out and "اكتب المادة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه subjectnotes", "/subjectnotes" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كل-ملاحظات-مادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
