#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار التركيز بمدة مخصصة ومشاركة خطة النهارده (البوت الخاص).

    python yosefbot/tests/focus_share_test.py
"""
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-fs-")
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
        {"k": "fiqh", "t": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "t": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # تركيز بمدة مخصصة
    ok, msg = plus.focus_start_custom(40)
    check("جلسة ٤٠ دقيقة", ok and "40" in msg, msg)
    check("الجلسة مسجلة", plus.focus_state() is not None)
    check("الوقت صح", 35 * 60 <= plus.focus_left() <= 40 * 60, plus.focus_left())
    plus.focus_cancel()
    ok, msg = plus.focus_start_custom(2)
    check("مدة صغيرة مرفوضة", not ok, msg)
    ok, msg = plus.focus_start_custom(500)
    check("مدة كبيرة مرفوضة", not ok, msg)
    ok, msg = plus.focus_start_custom("كلام")
    check("مدة مش رقم مرفوضة", not ok, msg)

    res = plus.handle_command("/focus 45")
    check("أمر /focus 45", res is not None and "45" in res[0], res[0][:40] if res else None)
    check("الكيبورد فيه اختيارات", res and any(
        b["callback_data"].startswith("p:foc:") for row in res[1]["inline_keyboard"] for b in row))
    plus.focus_cancel()

    res = plus.handle_callback("p:foc:60")
    check("زر ٦٠ دقيقة", res is not None and "60" in res[0], res[0][:40] if res else None)
    check("الجلسة بدأت من الزر", plus.focus_state() is not None)
    plus.focus_cancel()

    # مشاركة الخطة
    url, body = plus.share_plan_url()
    check("لينك واتساب", url.startswith("https://wa.me/?text="), url[:40])
    check("النص فيه خطة", "خطة النهارده" in body, body[:60])
    check("النص فيه مادة", "الفقه" in body or "الجبر" in body, body[:120])
    decoded = unquote(url.split("text=", 1)[1])
    check("اللينك مفكوك بيرجع نفس النص", "خطة النهارده" in decoded, decoded[:60])

    res = plus.handle_command("/share")
    check("أمر /share", res is not None and "جاهزة" in res[0], res[0][:40] if res else None)
    check("زر واتساب في الرسالة", res and any(
        b.get("url", "").startswith("https://wa.me/") for row in res[1]["inline_keyboard"] for b in row))
    res = plus.handle_callback("p:shareplan")
    check("زر ابعتها واتساب", res is not None and "جاهزة" in res[0], res[0][:40] if res else None)

    datas = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("القائمة فيها المشاركة", "p:shareplan" in datas, datas)
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
