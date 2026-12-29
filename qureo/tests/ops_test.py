#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /ops (حالة التشغيل) في كوريو."""
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ops-")
HB = Path(TMP) / "bot_alive"
LOG = Path(TMP) / "qureo.log"
os.environ["HEARTBEAT_PATH"] = str(HB)
os.environ["LOG_PATH"] = str(LOG)
os.environ["DB_PATH"] = str(Path(TMP) / "ops.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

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
    plus.db.init_db()
    plus.ensure()
    plus.db.register_user(7001, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(7001, "يوسف", "يوسف")

    t = plus.ops_text()
    check("فيه العنوان", "حالة التشغيل" in t, t[:200])
    check("فيه مدة التشغيل", "شغال من" in t, t[:400])
    check("البصمة مش موجودة", "البصمة: <b>مش موجودة</b>" in t, t[:400])
    check("فيه الطلاب", "الطلاب: <b>1</b>" in t, t[:600])
    check("فيه اللوج", "اللوج:" in t, t[:600])

    # بصمة جديدة
    bot.write_heartbeat()
    t = plus.ops_text()
    check("البصمة حديثة", "البصمة: <b>حديثة</b>" in t, t[:400])

    # بصمة قديمة (نغيّر وقت التعديل)
    old = time.time() - 3600
    os.utime(HB, (old, old))
    t = plus.ops_text()
    check("البصمة قديمة", "البصمة: <b>قديمة</b>" in t, t[:400])

    # لوج فيه أخطاء
    LOG.write_text("2026-12-29 01:00:00 ERROR qureo boom\n", encoding="utf-8")
    t = plus.ops_text()
    check("فيه عدد الأخطاء", "<b>1</b> خطأ" in t, t[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حالة التشغيل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
