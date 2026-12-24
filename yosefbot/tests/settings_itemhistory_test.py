#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار لوحة التنبيهات /settings وتاريخ ملفات مادة /itemhistory (البوت الخاص).

    python yosefbot/tests/settings_itemhistory_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-st-")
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


def reset():
    st = plus.load()
    st["items"] = {}
    st["notes"] = {}
    st["reminders"] = []
    st["remind"] = {"on": True, "time": "20:00", "morning": "08:00",
                    "morning_on": True, "last_morning": ""}
    plus.save(st)
    return plus.load()


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    # ---------- التنبيهات: الاتنين شغالين
    text = plus.settings_text()
    check("النص فيه المسا", "تذكير المسا" in text, text[:200])
    check("النص فيه الصبح", "تذكير الصبح" in text, text)
    check("النص فيه الوقت", "20:00" in text, text)
    check("النص فيه مفيش تذكيرات", "مفيش تذكيرات" in text, text)

    kb = plus.settings_kb()
    labels = [b["text"] for row in kb["inline_keyboard"] for b in row]
    check("زرار قفل المسا", any("اقفل تذكير المسا" in x for x in labels), labels)
    check("زرار قفل الصبح", any("اقفل تذكير الصبح" in x for x in labels), labels)

    # ---------- قفل المسا
    msg = plus.toggle_remind_switch("evening")
    check("المسا اتقفل", plus.load()["remind"]["on"] is False, msg)
    check("الرسالة صح", "اتقفل" in msg, msg)
    kb = plus.settings_kb()
    labels = [b["text"] for row in kb["inline_keyboard"] for b in row]
    check("الزرار بقى شغّل", any("شغّل تذكير المسا" in x for x in labels), labels)

    msg = plus.toggle_remind_switch("evening")
    check("المسا رجع", plus.load()["remind"]["on"] is True, msg)

    # ---------- قفل الصبح
    msg = plus.toggle_remind_switch("morning")
    check("الصبح اتقفل", plus.load()["remind"]["morning_on"] is False, msg)
    check("رسالة الصبح", "الصبح" in msg, msg)

    # ---------- تذكيرات خاصة
    st = plus.load()
    st["reminders"] = [{"at": "18:30", "t": "فقه", "on": True, "last": ""}]
    plus.save(st)
    text = plus.settings_text()
    check("النص فيه التذكيرات الخاصة", "تذكيراتك الخاصة" in text, text)
    check("النص فيه فقه", "فقه" in text, text)

    # ---------- تاريخ الملفات
    check("مادة غلط", "مش موجودة" in plus.item_history_text("nope"))
    st = plus.load()
    st["items"][plus.key("fiqh", "درس 1")] = {"done": "2026-12-20", "reviews": 2,
                                               "next": "2026-12-27"}
    st["notes"][plus.key("fiqh", "درس 1")] = "ملاحظة"
    plus.save(st)

    rows = plus.item_history("fiqh")
    check("٣ ملفات", len(rows) == 3, len(rows))
    check("أول ملف متعمل", rows[0]["done"] == "2026-12-20", rows[0])
    check("فيه مراجعات", rows[0]["reviews"] == 2, rows[0])
    check("فيه ملاحظة", rows[0]["note"] is True, rows[0])
    check("التاني لسه", rows[1]["done"] == "", rows[1])

    text = plus.item_history_text("fiqh")
    check("النص فيه الفقه", "الفقه" in text, text[:200])
    check("النص فيه ✅", "✅" in text, text)
    check("النص فيه ⚪", "⚪" in text, text)
    check("النص فيه خلصت", "خلصت" in text, text)
    check("النص فيه مراجعة", "مراجعة" in text, text)
    check("النص فيه مدة", "12-20" in text, text)

    # ---------- الأوامر والأزرار
    res = plus.handle_command("/settings")
    check("الأمر /settings شغال", res is not None and res[0] and "تنبيهاتك" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/itemhistory fiqh")
    check("الأمر /itemhistory شغال", res is not None and res[0] and "ملفات الفقه" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/itemhistory")
    check("من غير مادة بيوجه", res is not None and res[0] and "/itemhistory" in res[0],
          (res or [None])[0])
    cb = plus.handle_callback("p:sr:evening")
    check("زرار التبديل شغال", cb is not None and cb[0] and "المسا" in cb[0], cb and cb[0][:60])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات لوحة التنبيهات وتاريخ الملفات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
