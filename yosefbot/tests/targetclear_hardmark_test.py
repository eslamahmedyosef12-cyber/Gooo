#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مسح هدف مادة /targetclear + علامة الصعب بالأمر /hardmark (البوت الخاص).

    python yosefbot/tests/targetclear_hardmark_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-th-")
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

    # ---------- targetclear
    ok, msg = plus.clear_target("xyz", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.clear_target("fiqh", st=plus.load())
    check("مفيش هدف", ok is False and "مفيش هدف" in msg, msg)

    plus.set_target("fiqh", "90", st=plus.load())
    plus.set_target("alg", "85", st=plus.load())
    st = plus.load()
    check("هدفين", len(st["targets"]) == 2, st["targets"])

    ok, msg = plus.clear_target("fiqh", st=plus.load())
    st = plus.load()
    check("اتشال", ok is True and "fiqh" not in st["targets"], st["targets"])
    check("التاني لسه", "alg" in st["targets"], st["targets"])
    check("الرسالة فيها النسبة القديمة", "90" in msg, msg)
    ok, msg = plus.clear_target("fiqh", st=plus.load())
    check("مش بيتشال مرتين", ok is False, msg)

    # ---------- hardmark
    state, msg = plus.hard_mark("fiqh", st=plus.load())
    check("صيغة غلط", state is None and "/hardmark" in msg, msg)
    state, msg = plus.hard_mark("xyz::الوضوء", st=plus.load())
    check("مادة مش موجودة", state is None and "مش موجودة" in msg, msg)
    state, msg = plus.hard_mark("fiqh::حاجة", st=plus.load())
    check("ملف مش موجود", state is None and "مفيش ملف" in msg, msg)

    state, msg = plus.hard_mark("fiqh::الوضوء", st=plus.load())
    st = plus.load()
    check("اتعلّم صعب", state is True, msg)
    check("محفوظ في الحالة", (st["items"].get(plus.key("fiqh", "الوضوء")) or {}).get("hard")
          is True, st["items"])
    check("الرسالة فيها صعب", "صعب" in msg, msg)
    check("ظاهر في الصعب", any(r[2] == "الوضوء" for r in plus.hard_items(st)), plus.hard_items(st))

    state, msg = plus.hard_mark("fiqh::الوضوء", st=plus.load())
    st = plus.load()
    check("العلامة اتشالت", state is False, msg)
    check("اتشالت من الحالة", not (st["items"].get(plus.key("fiqh", "الوضوء")) or {})
          .get("hard"), st["items"])
    check("الرسالة بتقول اتشالت", "اتشالت" in msg, msg)
    check("مش في الصعب", not any(r[2] == "الوضوء" for r in plus.hard_items(st)),
          plus.hard_items(st))

    # ---------- الأوامر موصولة
    res = plus.handle_command("/targetclear alg")
    check("أمر /targetclear شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/targetclear")
    check("أمر /targetclear من غير وسائط", bool(res) and "/targetclear" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/hardmark fiqh::الصلاة")
    check("أمر /hardmark شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/hardmark")
    check("أمر /hardmark من غير وسائط", bool(res) and "/hardmark" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مسح الهدف وعلامة الصعب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
