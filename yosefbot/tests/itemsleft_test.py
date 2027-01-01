#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /itemsleft (الملفات الفاضلة) + /plancover (تغطية الخطة) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-il-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}, {"t": "المنصوبات"}]},
    ])

    # ---------- ١) كله فاضل
    rows = plus.items_left_rows(plus.load())
    check("١ مادتين", len(rows) == 2, rows)
    check("١ إجمالي الفاضل", sum(r["left"] for r in rows) == 5, rows)
    txt = plus.items_left_text(plus.load())
    check("١ نص الإجمالي", "الإجمالي الفاضل: <b>5</b>" in txt, txt)

    # ---------- ٢) ملف خلص
    st = plus.load()
    st.setdefault("items", {}).setdefault(plus.key("fiqh", "الوضوء"), {})["done"] = "2027-01-01"
    plus.save(st)
    rows = plus.items_left_rows(plus.load())
    fiqh = [r for r in rows if r["k"] == "fiqh"][0]
    check("٢ الفقه فاضل", fiqh["left"] == 2, fiqh)
    check("٢ التالي", fiqh["first"] == "الصلاة", fiqh)
    txt = plus.items_left_text(plus.load())
    check("٢ نص التالي", "الصلاة" in txt, txt)

    # ---------- ٣) مادة خلصت
    st = plus.load()
    for title in ("الصلاة", "الزكاة"):
        st.setdefault("items", {}).setdefault(plus.key("fiqh", title), {})["done"] = "2027-01-01"
    plus.save(st)
    txt = plus.items_left_text(plus.load())
    check("٣ نص خلصت", "خلصت (3 ملف)" in txt, txt)
    rows = plus.items_left_rows(plus.load())
    check("٣ الفاضل الأول النحو", rows and rows[0]["k"] == "nahw", rows)

    # ---------- ٤) تغطية الخطة: كله برّا
    d = plus.plan_cover(plus.load())
    check("٤ الخطة فاضية", d["planned"] == 0, d)
    check("٤ التغطية صفر", d["pct"] == 0, d)
    check("٤ الناقص", len(d["missing"]) == d["left"] == 2, d)
    txt = plus.plan_cover_text(plus.load())
    check("٤ نص برّا", "برّا الخطة" in txt, txt)

    # ---------- ٥) تغطية كاملة
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("nahw", "المرفوعات")] = "2027-01-02"
    st["plan_assigned"][plus.key("nahw", "المنصوبات")] = "2027-01-03"
    plus.save(st)
    d = plus.plan_cover(plus.load())
    check("٥ التغطية كاملة", d["pct"] == 100 and not d["missing"], d)
    txt = plus.plan_cover_text(plus.load())
    check("٥ نص مغطّية", "مغطّية" in txt, txt)

    # ---------- ٦) تغطية جزئية
    st = plus.load()
    st["plan_assigned"] = {plus.key("nahw", "المرفوعات"): "2027-01-02"}
    plus.save(st)
    d = plus.plan_cover(plus.load())
    check("٦ النصف", d["pct"] == 50, d)
    check("٦ ناقص واحد", len(d["missing"]) == 1 and d["missing"][0]["t"] == "المنصوبات", d)

    # ---------- ٧) مفيش فاضل
    st = plus.load()
    for title in ("المرفوعات", "المنصوبات"):
        st.setdefault("items", {}).setdefault(plus.key("nahw", title), {})["done"] = "2027-01-01"
    plus.save(st)
    txt = plus.plan_cover_text(plus.load())
    check("٧ نص خلص", "كل حاجة خلصت" in txt, txt)

    # ---------- ٨) الأوامر متسجلة
    for cmd in ("/itemsleft", "/plancover"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/itemsleft", "/plancover"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
