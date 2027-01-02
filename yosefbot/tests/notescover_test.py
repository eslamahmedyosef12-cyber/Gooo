#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notescover (تغطية ملاحظاتك) + /cardmix (بطاقاتك لكل مادة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nc-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش ملفات خلصت
    rows = plus.notes_cover_rows(plus.load())
    check("١ صفين", len(rows) == 2, rows)
    check("١ كله صفر", all(r["done"] == 0 for r in rows), rows)
    txt = plus.notes_cover_text(plus.load())
    check("١ نص", "لسه ما خلصتش ملفات" in txt, txt)

    # ---------- ٢) ملفات خلصت من غير ملاحظات
    st = plus.load()
    st["items"] = {
        plus.key("fiqh", "الوضوء"): {"done": t.isoformat()},
        plus.key("fiqh", "الصلاة"): {"done": t.isoformat()},
    }
    plus.save(st)
    rows = plus.notes_cover_rows(plus.load())
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("٢ خلصت", fiqh["done"] == 2, rows)
    check("٢ ملاحظات", fiqh["noted"] == 0, rows)
    check("٢ النسبة", fiqh["pct"] == 0, rows)
    check("٢ الأول المحتاج", rows[0]["sid"] == "fiqh", rows)
    txt = plus.notes_cover_text(plus.load())
    check("٢ نص الإجمالي", "خلصت <b>2</b> ملف، منهم <b>0</b>" in txt, txt)
    check("٢ نص البدء", "أكتر مادة فيها ملفات من غير ملاحظة" in txt, txt)

    # ---------- ٣) ملاحظة على واحد
    st = plus.load()
    st["notes"] = {plus.key("fiqh", "الوضوء"): "الفرق بين الفرض والسنة"}
    plus.save(st)
    rows = plus.notes_cover_rows(plus.load())
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("٣ ملاحظة واحدة", fiqh["noted"] == 1, rows)
    check("٣ النسبة", fiqh["pct"] == 50, rows)
    txt = plus.notes_cover_text(plus.load())
    check("٣ نص ٥٠", "(50%)" in txt, txt)

    # ---------- ٤) كلهم عليهم ملاحظات
    st = plus.load()
    st["notes"][plus.key("fiqh", "الصلاة")] = "شروط الصحة"
    plus.save(st)
    txt = plus.notes_cover_text(plus.load())
    check("٤ نص تمام", "كل ملف خلصته عليه ملاحظة" in txt, txt)

    # ---------- ٥) بطاقات: مفيش
    check("٥ فاضي", plus.card_mix_rows(plus.load()) == [], plus.card_mix_rows(plus.load()))
    txt = plus.card_mix_text(plus.load())
    check("٥ نص", "مفيش بطاقات مراجعة" in txt, txt)

    # ---------- ٦) بطاقات على مادتين
    st = plus.load()
    st["notes_srs"] = {
        plus.key("fiqh", "الوضوء"): {"due": t.isoformat(), "reps": 2, "last": t.isoformat()},
        plus.key("fiqh", "الصلاة"): {"due": t.isoformat(), "reps": 0},
        plus.key("nahw", "المرفوعات"): {"due": (t + dt.timedelta(days=5)).isoformat(), "reps": 1},
    }
    plus.save(st)
    rows = plus.card_mix_rows(plus.load())
    check("٦ مادتين", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("٦ بطاقات الفقه", fiqh["n_cards"] == 2, rows)
    check("٦ مستحق الفقه", fiqh["due"] == 2, rows)
    check("٦ مش متراجعة", fiqh["never"] == 1, rows)
    check("٦ الأول الفقه", rows[0]["sid"] == "fiqh", rows)
    txt = plus.card_mix_text(plus.load())
    check("٦ نص الإجمالي", "عندك <b>3</b> بطاقة" in txt, txt)
    check("٦ نص مستحق", "مستحق النهارده <b>2</b>" in txt, txt)

    # ---------- ٧) مفيش مستحق
    st = plus.load()
    st["notes_srs"] = {
        plus.key("fiqh", "الوضوء"): {"due": (t + dt.timedelta(days=3)).isoformat(), "reps": 1},
    }
    plus.save(st)
    txt = plus.card_mix_text(plus.load())
    check("٧ نص مستحق", "مفيش مستحق النهارده" in txt, txt)

    # ---------- ٨) الأوامر شغالة
    for cmd in ("/notescover", "/cardmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/notescover", "/cardmix"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
