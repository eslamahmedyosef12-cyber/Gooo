#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بصمة كوريو في خيط مستقل (كوريو)."""
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-hb-")
os.environ["HEARTBEAT_PATH"] = str(Path(TMP) / "bot_alive")
os.environ["DB_PATH"] = str(Path(TMP) / "hb.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import bot  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    src = (HERE / "bot.py").read_text(encoding="utf-8")

    check("فيه خيط بصمة", hasattr(bot, "heartbeat_loop") and callable(bot.heartbeat_loop))
    check("فيه دالة كتابة", hasattr(bot, "write_heartbeat") and callable(bot.write_heartbeat))
    check("الخيط بيبدأ في main", "Thread(target=heartbeat_loop" in src)
    check("الجوب بيستخدم نفس الدالة", "write_heartbeat()" in src)

    path = Path(os.environ["HEARTBEAT_PATH"])
    ok = bot.write_heartbeat()
    check("الكتابة نجحت", ok is True, ok)
    check("الملف اتعمل", path.exists(), path)
    txt = path.read_text(encoding="utf-8").strip()
    check("صيغة الوقت صح", bool(re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$", txt)), txt)

    path.unlink()
    t = threading.Thread(target=bot.heartbeat_loop, kwargs={"interval": 1}, daemon=True)
    t.start()
    time.sleep(1.5)
    check("الخيط كتب لوحده", path.exists(), os.listdir(TMP))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات بصمة كوريو ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
