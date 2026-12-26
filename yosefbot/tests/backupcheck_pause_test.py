#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: فحص النسخة الاحتياطية /backupcheck + الإيقاف المؤقت /pause (البوت الخاص).

    python yosefbot/tests/backupcheck_pause_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bp-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
    ])

    # ---------- backupcheck
    txt = plus.backup_check_text()
    check("مفيش نسخة", "لسه ما عملتش" in txt, txt[:200])
    check("النص فيه الأمر", "/backup" in txt, txt[:300])

    plus.mark_backup()
    st = plus.load()
    check("التاريخ اتسجل", bool(st.get("last_backup")), st.get("last_backup"))
    txt = plus.backup_check_text()
    check("نسخة حديثة", "تمام" in txt, txt[:300])

    st = plus.load()
    st["last_backup"] = (plus.now_local().date() - dt.timedelta(days=20)).isoformat() + " 10:00:00"
    plus.save(st)
    txt = plus.backup_check_text()
    check("نسخة قديمة شوية", "بقالك" in txt, txt[:300])

    st = plus.load()
    st["last_backup"] = (plus.now_local().date() - dt.timedelta(days=60)).isoformat() + " 10:00:00"
    plus.save(st)
    txt = plus.backup_check_text()
    check("نسخة قديمة قوي", "⚠️" in txt, txt[:300])

    # ---------- pause
    check("مش متوقف", plus.paused_today() is False, plus.pause_until())
    txt = plus.pause_text()
    check("النص بيقول شغالة", "شغالة" in txt, txt[:200])

    ok, msg = plus.set_pause("abc")
    check("أيام مش رقم", ok is False and "/pause" in msg, msg)
    ok, msg = plus.set_pause("-1")
    check("سالب مرفوض", ok is False and "١" in msg, msg)
    ok, msg = plus.set_pause("99")
    check("٩٩ مرفوض", ok is False, msg)

    ok, msg = plus.set_pause("3")
    st = plus.load()
    until = (plus.now_local().date() + dt.timedelta(days=2)).isoformat()
    check("اتوقف", ok is True and plus.paused_today() is True, msg)
    check("التاريخ صح", st["remind"]["paused_until"] == until, st["remind"])
    check("التذكيرات مابتطلعش", plus.due_reminders(st=plus.load()) == [],
          plus.due_reminders(st=plus.load()))
    check("التذكير الصباحي مابيطلعش", plus.reminder_due() is None, plus.reminder_due())
    txt = plus.pause_text()
    check("النص بيقول متوقفة", "متوقفة" in txt, txt[:200])

    ok, msg = plus.set_pause("off")
    check("رجعت", ok is True and plus.paused_today() is False, msg)
    check("مفيش تاريخ", "paused_until" not in (plus.load().get("remind") or {}),
          plus.load().get("remind"))

    # ---------- الأوامر موصولة
    res = plus.handle_command("/backupcheck")
    check("أمر /backupcheck شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/pause 2")
    check("أمر /pause شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    plus.set_pause("off")
    res = plus.handle_command("/pause")
    check("أمر /pause من غير وسائط", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/backup")
    check("أمر /backup لسه شغال", bool(res) and res[2] == "backup", (res or [""])[0][:60])
    check("النسخة اتسجلت من الأمر", bool(plus.load().get("last_backup")),
          plus.load().get("last_backup"))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النسخة الاحتياطية والإيقاف المؤقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
