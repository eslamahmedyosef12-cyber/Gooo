#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /ops (حالة التشغيل) في البوت الخاص."""
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ops-")
LOG = Path(TMP) / "yosef.log"
os.environ["DATA_DIR"] = TMP
os.environ["LOG_PATH"] = str(LOG)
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
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
    ])
    st = plus.load()
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": plus.today()}
    plus.save(st)

    t = plus.ops_text()
    check("فيه العنوان", "حالة التشغيل" in t, t[:200])
    check("فيه مدة التشغيل", "شغال من" in t, t[:400])
    check("البصمة مش موجودة", "البصمة: <b>مش موجودة</b>" in t, t[:400])
    check("فيه الملفات", "الملفات: <b>1</b>" in t, t[:600])

    bot.heartbeat()
    t = plus.ops_text()
    check("البصمة حديثة", "البصمة: <b>حديثة</b>" in t, t[:400])

    hb = Path(TMP) / "yosef_alive.txt"
    old = time.time() - 3600
    os.utime(hb, (old, old))
    t = plus.ops_text()
    check("البصمة قديمة", "البصمة: <b>قديمة</b>" in t, t[:400])

    bot.log("handler error: Boom")
    t = plus.ops_text()
    check("فيه عدد الأخطاء", "<b>1</b> خطأ" in t, t[:700])

    res = plus.handle_command("/ops")
    check("الأمر شغال", res and "حالة التشغيل" in res[0], (res or [""])[0][:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حالة التشغيل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
