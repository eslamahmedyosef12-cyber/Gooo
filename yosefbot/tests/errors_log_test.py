#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: لوج البوت (/errors) في البوت الخاص."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-lg-")
LOG = Path(TMP) / "yosef.log"
os.environ["LOG_PATH"] = str(LOG)
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import bot  # noqa: E402
import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    t = plus.log_tail_text()
    check("مفيش ملف", "مفيش ملف لوج" in t, t[:200])

    bot.log("polling started")
    bot.log("handler error: TimeoutError")
    check("الملف اتكتب", LOG.exists(), LOG)
    txt = LOG.read_text(encoding="utf-8")
    check("فيه السطرين", "polling started" in txt and "handler error" in txt, txt[:200])

    t = plus.log_tail_text()
    check("فيه عدد الأخطاء", "أسطر فيها أخطاء: <b>1</b>" in t, t[:400])
    check("فيه نص الخطأ", "TimeoutError" in t, t[:400])
    check("مش بيطلع السطر العادي", "polling started" not in t, t[:400])

    LOG.write_text("2026-12-29 01:00:00 كل حاجة تمام\n", encoding="utf-8")
    t = plus.log_tail_text()
    check("نضيف", "مفيش أخطاء في آخر 500 سطر" in t, t[:300])

    res = plus.handle_command("/errors")
    check("الأمر شغال", res and "آخر أخطاء البوت" in res[0], (res or [""])[0][:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات لوج البوت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
