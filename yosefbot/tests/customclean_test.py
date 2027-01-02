#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /customclean (ملفاتك المضافة) + /subjectquiet (مواد ساكتة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cc-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}, {"t": "المنصوبات"}]},
        {"k": "hadith", "n": "الحديث", "items": [{"t": "الأربعين"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش ملفات مضافة
    rows = plus.custom_clean_rows(plus.load())
    check("١ فاضي", rows == [], rows)
    txt = plus.custom_clean_text(plus.load())
    check("١ نص", "مفيش ملفات مضافة بإيدك" in txt, txt)

    # ---------- ٢) ملف مضاف من غير خطة
    plus.add_custom_item("fiqh", "ملف زيادة")
    rows = plus.custom_clean_rows(plus.load())
    check("٢ صف واحد", len(rows) == 1, rows)
    check("٢ من غير خطة", rows[0]["plan"] == "", rows)
    check("٢ المادة", rows[0]["sid"] == "fiqh", rows)
    check("٢ الاسم", rows[0]["n"] == "الفقه", rows)
    txt = plus.custom_clean_text(plus.load())
    check("٢ نص العدد", "منهم <b>1</b> من غير خطة" in txt, txt)
    check("٢ نص من غير خطة", "من غير خطة" in txt, txt)
    check("٢ أمر الخطة", "/planmove fiqh::ملف زيادة" in txt, txt)

    # ---------- ٣) ملفين: واحد في الخطة
    plus.add_custom_item("nahw", "ملف تاني")
    plus.plan_move("nahw::ملف تاني", t.isoformat())
    rows = plus.custom_clean_rows(plus.load())
    check("٣ صفين", len(rows) == 2, rows)
    check("٣ الأول من غير خطة", rows[0]["t"] == "ملف زيادة", rows)
    planed = [r for r in rows if r["t"] == "ملف تاني"][0]
    check("٣ في الخطة", planed["plan"] == t.isoformat(), planed)
    txt = plus.custom_clean_text(plus.load())
    check("٣ نص في الخطة", "في الخطة" in txt, txt)

    # ---------- ٤) اللي خلص بيطلع من القائمة
    st = plus.load()
    st["items"][plus.key("fiqh", "ملف زيادة")] = {"done": t.isoformat()}
    plus.save(st)
    rows = plus.custom_clean_rows(plus.load())
    check("٤ صف واحد", len(rows) == 1, rows)
    check("٤ اللي فاضل", rows[0]["t"] == "ملف تاني", rows)

    # ---------- ٥) مواد ساكتة: مفيش حركة خالص
    rows = plus.subject_quiet_rows(10, plus.load())
    sids = [r["sid"] for r in rows]
    check("٥ المواد الساكتة", set(sids) == {"nahw", "hadith"}, sids)
    check("٥ الفقه مش ساكت", "fiqh" not in sids, sids)
    check("٥ ساكت من غير تاريخ", all(r["silent"] is None for r in rows), rows)
    check("٥ فاضل ملفات", rows[0]["left"] >= 1, rows)
    txt = plus.subject_quiet_text(10, plus.load())
    check("٥ نص", "مواد ساكتة" in txt, txt)
    check("٥ نص لسه", "لسه ما اتعملش فيها حاجة" in txt, txt)
    check("٥ أمر", "/planmove" in txt, txt)

    # ---------- ٦) مادة اشتغلت النهارده بتبعد من القائمة
    st = plus.load()
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": t.isoformat()}
    plus.save(st)
    sids = [r["sid"] for r in plus.subject_quiet_rows(10, plus.load())]
    check("٦ الفقه خرج", "fiqh" not in sids, sids)

    # ---------- ٧) مادة خلصت كل ملفاتها بتبعد برضه
    st = plus.load()
    st["items"][plus.key("hadith", "الأربعين")] = {"done": t.isoformat()}
    plus.save(st)
    sids = [r["sid"] for r in plus.subject_quiet_rows(10, plus.load())]
    check("٧ الحديث خرج", "hadith" not in sids, sids)
    check("٧ النحو باقي", "nahw" in sids, sids)

    # ---------- ٨) درجة قديمة = ساكت بعدد أيامها
    st = plus.load()
    st.setdefault("grades", {})["nahw"] = [
        {"s": 16, "m": 20, "w": 1, "t": "اختبار", "d": (t - dt.timedelta(days=15)).isoformat()}]
    plus.save(st)
    rows = plus.subject_quiet_rows(10, plus.load())
    nahw = [r for r in rows if r["sid"] == "nahw"][0]
    check("٨ عدد الأيام", nahw["silent"] == 15, nahw)
    check("٨ آخر تاريخ", nahw["last"] == (t - dt.timedelta(days=15)).isoformat(), nahw)
    check("٨ الترتيب", rows[0]["sid"] == "nahw", rows)
    txt = plus.subject_quiet_text(10, plus.load())
    check("٨ نص الأيام", "ساكتة من 15 يوم" in txt, txt)

    # ---------- ٩) عتبة الأيام
    check("٩ ٢٠ يوم فاضي", plus.subject_quiet_rows(20, plus.load()) == [],
          plus.subject_quiet_rows(20, plus.load()))

    # ---------- ١٠) الأوامر شغالة
    for cmd in ("/customclean", "/subjectquiet"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/customclean", "/subjectquiet"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
