#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: قراءة لوج الأخطاء /ownererrors (كوريو)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-lg-")
LOG = Path(TMP) / "qureo.log"
os.environ["LOG_PATH"] = str(LOG)
os.environ["DB_PATH"] = str(Path(TMP) / "lg.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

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

    LOG.write_text(
        "2026-12-29 01:00:00 INFO qureo polling started\n"
        "2026-12-29 01:05:00 WARNING qureo slow send\n"
        "2026-12-29 01:10:00 ERROR qureo handler error: TimeoutError\n"
        "Traceback (most recent call last):\n"
        "  File \"bot.py\", line 1\n"
        "2026-12-29 01:11:00 ERROR qureo send failed: TelegramError\n",
        encoding="utf-8")

    t = plus.log_tail_text()
    check("فيه العدد", "أخطاء: <b>2</b>" in t, t[:400])
    check("فيه تحذيرات", "تحذيرات: <b>1</b>" in t, t[:400])
    check("فيه Traceback", "Traceback: <b>1</b>" in t, t[:400])
    check("فيه نص الخطأ", "handler error" in t, t[:600])
    check("مش بيطلع INFO", "polling started" not in t, t[:600])

    # لوج فيه تحذيرات بس
    LOG.write_text("2026-12-29 02:00:00 WARNING qureo test warn\n", encoding="utf-8")
    t = plus.log_tail_text()
    check("تحذيرات بس", "آخر التحذيرات" in t and "test warn" in t, t[:400])

    # لوج نضيف
    LOG.write_text("2026-12-29 03:00:00 INFO qureo ok\n", encoding="utf-8")
    t = plus.log_tail_text()
    check("نضيف", "مفيش أخطاء ولا تحذيرات" in t, t[:300])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات لوج الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
