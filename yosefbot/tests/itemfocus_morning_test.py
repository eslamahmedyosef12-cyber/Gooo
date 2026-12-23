#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار جلسة تركيز على ملف + المتأخرات في تذكير الصبح (البوت الخاص).

    python yosefbot/tests/itemfocus_morning_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-if-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # ---------------- جلسة تركيز على ملف
    txt, kb = plus.item_focus_text("fiqh", 0)
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("شاشة الجلسة", "تركيز على ملف" in txt and "درس ١" in txt, txt[:120])
    check("مدد الجلسة", any(k.startswith("p:fstart:fiqh:0:") for k in keys), keys)
    check("زرار رجوع للملف", "p:item:fiqh:0" in keys, keys)

    txt, kb = plus.item_focus_text("nope", 0)
    check("ملف غلط بترفض", "مش موجود" in txt, txt[:60])

    txt, kb, doc = plus.handle_callback("p:fitem:fiqh:0")
    check("زر التركيز شغال", "تركيز على ملف" in txt, txt[:60])

    txt, kb, doc = plus.handle_callback("p:fstart:fiqh:0:25")
    check("بدء الجلسة شغال", "بدأت" in txt and "درس ١" in txt, txt[:120])
    f = plus.focus_state()
    check("الجلسة مربوطة بالملف", f and f.get("title") == "درس ١", f)
    check("الجلسة فيها المادة", f and f.get("sid") == "fiqh", f)

    minutes = plus.focus_finish()
    check("الجلسة خلصت", minutes == 25, minutes)
    log = plus.session_log()
    check("السجل فيه اسم الملف", log and log[0].get("item") == "درس ١", log[:1])
    check("السجل فيه المادة", log and log[0].get("sid") == "fiqh", log[:1])

    txt, kb = plus.sessions_text()
    check("السجل بيعرض اسم الملف", "درس ١" in txt, txt[:400])

    # جلسة من غير ملف لسه شغالة
    plus.focus_start(15)
    plus.focus_finish()
    log = plus.session_log()
    check("جلسة عادية من غير ملف", log and "item" not in log[0], log[:1])

    # زرار التركيز تحت الملف
    item = plus.find_item("alg", 0)
    rows = plus.item_rows("alg", 0, item)
    flat = [b["callback_data"] for row in rows for b in row]
    check("زرار التركيز تحت الملف", "p:fitem:alg:0" in flat, flat)

    # ---------------- المتأخرات في تذكير الصبح
    st = plus.load()
    yesterday = (plus.now_local().date() - dt.timedelta(days=1)).isoformat()
    st["plan_assigned"][plus.key("fiqh", "درس ٢")] = yesterday
    st["remind"]["on"] = True
    st["remind"]["morning_on"] = True
    st["remind"]["morning"] = "08:00"
    st["last_morning"] = ""
    plus.save(st)

    note = plus.reminder_due(dt.datetime.combine(plus.now_local().date(), dt.time(8, 30)))
    check("تذكير الصبح طلع", bool(note), note)
    check("فيه الخطة", "صباح الخير" in (note or ""), (note or "")[:80])
    check("فيه عدد المتأخرات", "فات من خطتك" in (note or ""), (note or "")[:400])
    check("فيه اسم أقدم متأخر", "درس ٢" in (note or ""), (note or "")[:400])

    # مفيش متأخرات → مفيش سطر
    st = plus.load()
    st["plan_assigned"][plus.key("fiqh", "درس ٢")] = plus.today()
    st["last_morning"] = ""
    plus.save(st)
    note2 = plus.reminder_due(dt.datetime.combine(plus.now_local().date(), dt.time(8, 30)))
    check("مفيش سطر متأخرات لو مفيش", "فات من خطتك" not in (note2 or ""), (note2 or "")[:300])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات جلسة الملف وتذكير الصبح ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
