#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /subjectheat (خريطة موادك) + /noteheat (خريطة مراجعات ملاحظاتك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sh-")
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

    # ---------- ١) مفيش شغل
    b = plus.subject_heat_rows(4, plus.load())
    check("١ أربع أسابيع", len(b["keys"]) == 4, b)
    check("١ صفين", len(b["rows"]) == 2, b)
    check("١ كله صفر", all(r["total"] == 0 for r in b["rows"]), b)
    txt = plus.subject_heat_text(4, plus.load())
    check("١ نص", "مفيش ملفات خلصتها" in txt, txt)

    # ---------- ٢) شغل الأسبوع ده
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    plus.save(st)
    b = plus.subject_heat_rows(4, plus.load())
    fiqh = [r for r in b["rows"] if r["sid"] == "fiqh"][0]
    check("٢ الأسبوع الأخير", fiqh["last_week"] == 1, b)
    check("٢ الإجمالي", fiqh["total"] == 1, b)
    check("٢ الصفوف", len(fiqh["weeks"]) == 4, b)
    check("٢ الأول النحو", b["rows"][0]["sid"] == "nahw", b)
    txt = plus.subject_heat_text(4, plus.load())
    check("٢ نص", "خريطة موادك" in txt, txt)
    check("٢ نص ساكتة", "مفيش فيها شغل الأسبوع ده" in txt, txt)

    # ---------- ٣) شغل أسبوع قديم
    st = plus.load()
    st["items"] = {plus.key("nahw", "المرفوعات"): {"done": (t - dt.timedelta(days=8)).isoformat()},
                   plus.key("fiqh", "الصلاة"): {"done": t.isoformat()}}
    plus.save(st)
    b = plus.subject_heat_rows(4, plus.load())
    nahw = [r for r in b["rows"] if r["sid"] == "nahw"][0]
    check("٣ النحو إجمالي", nahw["total"] == 1, b)
    check("٣ النحو مش الأسبوع ده", nahw["last_week"] == 0, b)

    # ---------- ٤) مراجعات الملاحظات: مفيش
    b = plus.note_heat_rows(4, plus.load())
    check("٤ أربع أسابيع", len(b["weeks"]) == 4, b)
    check("٤ صفر", b["total"] == 0, b)
    txt = plus.note_heat_text(4, plus.load())
    check("٤ نص", "مفيش مراجعات ملاحظات" in txt, txt)

    # ---------- ٥) مراجعة النهارده
    st = plus.load()
    st["notes_reviewed"] = {plus.key("fiqh", "الوضوء"): t.isoformat(),
                            plus.key("nahw", "المرفوعات"): t.isoformat()}
    plus.save(st)
    b = plus.note_heat_rows(4, plus.load())
    check("٥ الإجمالي", b["total"] == 2, b)
    check("٥ الأسبوع الأخير", b["weeks"][-1]["n"] == 2, b)
    check("٥ آخر تاريخ", b["last"] == t.isoformat(), b)
    txt = plus.note_heat_text(4, plus.load())
    check("٥ نص", "خريطة مراجعات ملاحظاتك" in txt, txt)
    check("٥ نص آخر مرة", "آخر مرة راجعت ملاحظة" in txt, txt)

    # ---------- ٦) مراجعة قديمة
    st = plus.load()
    st["notes_reviewed"] = {plus.key("fiqh", "الوضوء"): (t - dt.timedelta(days=10)).isoformat()}
    plus.save(st)
    txt = plus.note_heat_text(4, plus.load())
    check("٦ نص تحذير", "عدّى أسبوع" in txt, txt)

    # ---------- ٧) الأوامر شغالة
    for cmd in ("/subjectheat", "/noteheat"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/subjectheat", "/noteheat"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
