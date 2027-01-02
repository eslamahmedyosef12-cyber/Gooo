#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /journalmix (تأملاتك أسبوع بأسبوع) + /missmix (غلطاتك على الأيام) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-jm-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش تأملات
    check("١ فاضي", plus.journal_mix_rows(6, plus.load()) == [],
          plus.journal_mix_rows(6, plus.load()))
    txt = plus.journal_mix_text(6, plus.load())
    check("١ نص", "لسه ما كتبتش تأملات" in txt, txt)

    # ---------- ٢) تأمل الأسبوع ده وملفات
    st = plus.load()
    st["journal"] = {plus.week_label(): "الأسبوع مشي كويس"}
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    plus.save(st)
    rows = plus.journal_mix_rows(6, plus.load())
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ الأسبوع", rows[0]["w"] == plus.week_label(), rows)
    check("٢ النص", rows[0]["text"] == "الأسبوع مشي كويس", rows)
    check("٢ الملفات", rows[0]["done"] == 1, rows)
    txt = plus.journal_mix_text(6, plus.load())
    check("٢ نص", "تأملاتك أسبوع بأسبوع" in txt, txt)
    check("٢ نص الملفات", "1 ملف" in txt, txt)
    check("٢ نص الأقوى", "أقوى أسبوع" in txt, txt)

    # ---------- ٣) تأمل أسبوع قديم
    old = t - dt.timedelta(days=21)
    iso = old.isocalendar()
    old_key = "%04d-W%02d" % (iso[0], iso[1])
    st = plus.load()
    st["journal"] = {old_key: "أسبوع قديم", plus.week_label(): "الأسبوع ده"}
    plus.save(st)
    rows = plus.journal_mix_rows(6, plus.load())
    check("٣ صفين", len(rows) == 2, rows)
    check("٣ الأحدث الأول", rows[0]["w"] == plus.week_label(), rows)
    check("٣ القديم صفر ملفات", [r for r in rows if r["w"] == old_key][0]["done"] == 0, rows)

    # ---------- ٤) الغلطات: مفيش
    b = plus.miss_mix_rows(90, plus.load())
    check("٤ صفر", b["total"] == 0 and b["rows"] == [], b)
    txt = plus.miss_mix_text(90, plus.load())
    check("٤ نص", "مفيش غلطات مسجلة" in txt, txt)

    # ---------- ٥) غلطات على أيام مختلفة
    monday = t - dt.timedelta(days=(t.weekday() - 0) % 7)
    friday = t - dt.timedelta(days=(t.weekday() - 4) % 7)
    st = plus.load()
    st["misses"] = [
        {"d": monday.isoformat(), "sid": "fiqh", "why": "مش مركز"},
        {"d": monday.isoformat(), "sid": "nahw", "why": "مستعجل"},
        {"d": friday.isoformat(), "sid": "fiqh", "why": "نسيت"},
    ]
    plus.save(st)
    b = plus.miss_mix_rows(90, plus.load())
    check("٥ الإجمالي", b["total"] == 3, b)
    names = [r["name"] for r in b["rows"]]
    check("٥ الاثنين الأول", names[0] == plus.WEEKDAYS_AR[0], b)
    check("٥ عدده", b["rows"][0]["n"] == 2, b)
    txt = plus.miss_mix_text(90, plus.load())
    check("٥ نص", "أكتر يوم بتغلط فيه" in txt, txt)

    # ---------- ٦) بره النافذة
    st = plus.load()
    st["misses"] = [{"d": (t - dt.timedelta(days=200)).isoformat(), "sid": "fiqh", "why": "قديم"}]
    plus.save(st)
    check("٦ بره النافذة", plus.miss_mix_rows(90, plus.load())["total"] == 0,
          plus.miss_mix_rows(90, plus.load()))

    # ---------- ٧) الأوامر شغالة
    for cmd in ("/journalmix", "/missmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/journalmix", "/missmix"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
