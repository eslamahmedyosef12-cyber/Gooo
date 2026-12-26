#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مسح ملاحظة ملف /notedel + مسح تاريخ امتحان /examdel (البوت الخاص).

    python yosefbot/tests/notedel_examdel_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ne-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    today = plus.now_local().date()

    # ---------- notedel
    ok, msg = plus.del_note_file("fiqh", st=plus.load())
    check("صيغة غلط", ok is False and "/notedel" in msg, msg)
    ok, msg = plus.del_note_file("xyz::الوضوء", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.del_note_file("fiqh::حاجة", st=plus.load())
    check("ملف مش موجود", ok is False and "مفيش ملف" in msg, msg)
    ok, msg = plus.del_note_file("fiqh::الوضوء", st=plus.load())
    check("مفيش ملاحظة", ok is False and "مفيش ملاحظة" in msg, msg)

    plus.add_note("fiqh", "الوضوء", "ملاحظة الوضوء")
    plus.add_note("fiqh", "الصلاة", "ملاحظة الصلاة")
    st = plus.load()
    check("ملاحظتين", len(st["notes"]) >= 2, st["notes"])
    st["notes_srs"][plus.key("fiqh", "الوضوء")] = {"due": "2026-12-30", "reps": 1}
    plus.save(st)
    st = plus.load()
    check("بطاقة مراجعة للوضوء", plus.key("fiqh", "الوضوء") in (st.get("notes_srs") or {}),
          st.get("notes_srs"))

    ok, msg = plus.del_note_file("fiqh::الوضوء", st=plus.load())
    st = plus.load()
    check("اتشالت", ok is True, msg)
    check("مفيش ملاحظة الوضوء", plus.key("fiqh", "الوضوء") not in (st.get("notes") or {}),
          st.get("notes"))
    check("بطاقة المراجعة اتشالت",
          plus.key("fiqh", "الوضوء") not in (st.get("notes_srs") or {}), st.get("notes_srs"))
    check("ملاحظة الصلاة لسه", plus.key("fiqh", "الصلاة") in (st.get("notes") or {}),
          st.get("notes"))
    check("الرسالة فيها الاسم", "الوضوء" in msg, msg)

    # ---------- examdel
    ok, msg = plus.clear_exam("xyz", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.clear_exam("alg", st=plus.load())
    check("مفيش امتحان", ok is False and "مفيش امتحان" in msg, msg)

    plus.set_exam("alg", (today + dt.timedelta(days=5)).isoformat())
    plus.set_exam("fiqh", (today + dt.timedelta(days=9)).isoformat())
    st = plus.load()
    check("امتحانين", len(st["exams"]) == 2, st["exams"])

    ok, msg = plus.clear_exam("alg", st=plus.load())
    st = plus.load()
    check("اتشال", ok is True and "alg" not in st["exams"], st["exams"])
    check("التاني لسه", "fiqh" in st["exams"], st["exams"])
    check("الرسالة فيها التاريخ", (today + dt.timedelta(days=5)).isoformat()[:10] in msg, msg)

    # ---------- الأوامر موصولة
    res = plus.handle_command("/notedel fiqh::الصلاة")
    check("أمر /notedel شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/notedel")
    check("أمر /notedel من غير وسائط", bool(res) and "/notedel" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/examdel fiqh")
    check("أمر /examdel شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/examdel")
    check("أمر /examdel من غير وسائط", bool(res) and "/examdel" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مسح الملاحظة وتاريخ الامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
