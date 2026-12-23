#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تصدير الملاحظات و«متوقع أخلص امتى» (البوت الخاص).

    python yosefbot/tests/eta_notes_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-eta-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}, {"t": "درس ٣"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
    ])

    # ---------------- تصدير الملاحظات
    check("مفيش ملاحظات في الأول", plus.notes_count() == 0, plus.notes_count())
    csv_empty = plus.notes_csv().decode("utf-8-sig")
    check("CSV فاضي فيه الهيدر بس", csv_empty.strip().splitlines()[0] == "subject,file,note", csv_empty[:80])

    plus.add_note("fiqh", "*", "القاعدة: النية شرط")
    plus.add_note("fiqh", "درس ١", "أركان الوضوء أربعة")
    plus.add_note("alg", "*", "قانون الفرق بين مربعين")
    check("3 ملاحظات متسجلة", plus.notes_count() == 3, plus.notes_count())

    csv_text = plus.notes_csv().decode("utf-8-sig")
    rows = csv_text.strip().splitlines()
    check("صفوف الملاحظات", len(rows) == 4, rows)
    check("اسم المادة في الملف", "الفقه" in csv_text, csv_text[:120])
    check("نص الملاحظة موجود", "أركان الوضوء أربعة" in csv_text, csv_text[:200])
    check("الملف بيبدأ بـ BOM لإكسل", plus.notes_csv().startswith(b"\xef\xbb\xbf"))
    check("كل صف 3 أعمدة",
          all(len(r.split(",")) >= 3 for r in rows[1:] if r.strip()), rows)

    txt, kb, doc = plus.handle_callback("p:notescsv")
    check("زر التصدير بيرجّع الملف", doc == "notescsv", doc)
    txt, kb, doc = plus.handle_command("/notescsv")
    check("أمر /notescsv شغال", doc == "notescsv" and "ملف" in txt, (txt[:40], doc))
    txt, kb, doc = plus.handle_callback("p:notes")
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("زر التصدير جوه ملاحظاتي", "p:notescsv" in keys, keys)

    # ---------------- متوقع أخلص امتى
    txt = plus.finish_estimate_text()
    check("العنوان موجود", "متوقع أخلص امتى" in txt, txt[:60])
    check("مفيش نشاط بيقول مش قادر", "مش قادر أحسب" in txt, txt[:300])
    check("فاضل 5 ملفات", "5 ملف" in txt, txt[:300])

    p = plus.pace_stats()
    check("معدل صفر في الأول", p["rate"] == 0, p)
    check("فاضل 5", p["left"] == 5, p)

    # خلّص ملف النهارده → معدل يتحسب
    plus.mark("fiqh", "درس ١")
    p = plus.pace_stats()
    check("ملف واحد خلص", p["done"] == 1, p)
    check("فاضل 4", p["left"] == 4, p)

    txt = plus.finish_estimate_text()
    check("بقى فيه ميعاد متوقع", "هتخلص في" in txt, txt[:300])
    check("المعدل مذكور", "ملف في اليوم" in txt, txt[:300])

    # امتحان قريب → تحذير السرعة
    near = (dt.date.today() + dt.timedelta(days=2)).isoformat()
    plus.set_exam("fiqh", near)
    txt = plus.finish_estimate_text()
    check("تحذير الامتحان القريب", ("محتاج" in txt and "ملف في اليوم" in txt) or "هتخلص قبل" in txt,
          txt[:400])

    txt, kb, doc = plus.handle_callback("p:eta")
    check("زر متوقع شغال", "متوقع أخلص امتى" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/eta")
    check("أمر /eta شغال", "متوقع أخلص امتى" in txt, txt[:60])

    # ---------------- متوقع مع كل المنهج خلاص
    for sid in ("fiqh", "alg"):
        for item in plus.section(sid)["items"]:
            rec = plus.load()["items"].get(plus.key(sid, item["t"])) or {}
            if not rec.get("done"):
                plus.mark(sid, item["t"])
    txt = plus.finish_estimate_text()
    check("خلصت المنهج", "خلصت المنهج" in txt or "خلّصت المنهج" in txt, txt[:300])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تصدير الملاحظات و«متوقع أخلص امتى» ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
