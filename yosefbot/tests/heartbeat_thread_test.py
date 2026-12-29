#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: البصمة في خيط مستقل (البوت الخاص).

الحادثة اللي الاختبار ده بيغطيها: 2026-12-28 البصمة وقفت 45 دقيقة والبوت
كان لسه شغال، لأن كتابة البصمة كانت جوه plus_loop وأي تعليق في الإرسال
كان بيوقفها. دلوقتي البصمة ليها خيط مستقل.
"""
import io
import os
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-hb-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"

import bot  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    src = io.open(HERE / "bot.py", encoding="utf-8").read()

    check("فيه خيط بصمة", hasattr(bot, "heartbeat_loop") and callable(bot.heartbeat_loop))
    check("فيه فاصل", isinstance(getattr(bot, "HEARTBEAT_SECONDS", None), int)
          and bot.HEARTBEAT_SECONDS >= 10, getattr(bot, "HEARTBEAT_SECONDS", None))
    check("الخيط بيبدأ في main", "Thread(target=heartbeat_loop" in src)

    # البصمة مش جوه plus_loop
    m = re.search(r"def plus_loop\(\):(.*?)\ndef ", src, re.S)
    body = m.group(1) if m else ""
    check("plus_loop مفيهوش بصمة", "heartbeat()" not in body, body[:200])

    # heartbeat بيكتب ملف
    path = os.path.join(TMP, "yosef_alive.txt")
    ok = bot.heartbeat()
    check("heartbeat رجّع True", ok is True, ok)
    check("الملف اتعمل", os.path.exists(path), path)
    txt = io.open(path, encoding="utf-8").read().strip()
    check("صيغة الوقت صح", bool(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", txt)), txt)

    # خيط البصمة بيكتب لوحده من غير ما نستدعي heartbeat
    os.remove(path)
    import threading
    t = threading.Thread(target=bot.heartbeat_loop, daemon=True)
    t.start()
    time.sleep(1.5)
    check("الخيط كتب الملف لوحده", os.path.exists(path), os.listdir(TMP))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خيط البصمة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
