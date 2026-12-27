#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظات مادة كملف /notesfile (البوت الخاص).

    python yosefbot/tests/notesfile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nf-")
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

    ok, msg, path = plus.notes_export("nope")
    check("مادة غلط", ok is False and "مش موجودة" in msg, msg)
    ok, msg, path = plus.notes_export("fiqh")
    check("مفيش ملاحظات", ok is False and "مفيش ملاحظات" in msg, msg)

    plus.add_note("fiqh", "الوضوء", "راجع الخطوات")
    plus.add_note("fiqh", "الصلاة", "الأركان")
    plus.add_note("nahw", "المرفوعات", "الفاعل")
    st = plus.load()
    st.setdefault("notes_reviewed", {})[plus.key("fiqh", "الوضوء")] = today
    plus.save(st)

    ok, msg, path = plus.notes_export("fiqh")
    check("اتعمل ملف", ok is True and Path(path).exists(), (msg, path))
    check("فيه العدد", "2 ملاحظة" in msg, msg)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "ملاحظات الفقه" in body, body[:200])
    check("فيه الملاحظة", "راجع الخطوات" in body, body[:400])
    check("فيه التانية", "الأركان" in body, body[:400])
    check("فيه المراجعة", "آخر مراجعة: %s" % today in body, body[:500])
    check("فيه اللي ما اتراجعش", "لسه ما اتراجعتش" in body, body[:600])
    check("مش فيه مادة تانية", "الفاعل" not in body, body[:600])

    # المسار اللي bot.py بيقراه
    p2 = plus.notes_export_path("fiqh")
    check("مسار التصدير", Path(p2).exists() and Path(p2).read_text(encoding="utf-8") == body, p2)

    # ---------- من الأوامر
    out = plus.handle_command("/notesfile fiqh")
    check("أمر notesfile", out and out[2] == "notes:fiqh", (out or [None])[0:3])
    out = plus.handle_command("/notesfile")
    check("من غير مادة", out and out[2] is None and "اكتب المادة" in out[0], (out or [None])[0:3])
    out = plus.handle_command("/ملاحظاتي_كملف nahw")
    check("العربي ملاحظاتي_كملف", out and out[2] == "notes:nahw", (out or [None])[0:3])

    h = plus.help_text()
    check("الدليل فيه notesfile", "/notesfile" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات-مادة-كملف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
