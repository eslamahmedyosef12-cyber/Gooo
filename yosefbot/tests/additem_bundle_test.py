#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار إضافة ملفات لمادة + النسخة الكاملة ZIP (البوت الخاص).

    python yosefbot/tests/additem_bundle_test.py
"""
import io
import os
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ab-")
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

    # ---------------- إضافة ملفات لمادة
    check("مفيش ملفات مضافة في الأول", plus.custom_items("fiqh") == [], plus.custom_items("fiqh"))
    ok, msg = plus.add_custom_item("fiqh", "ملف ٣")
    check("ملف اتضاف", ok is True, msg)
    check("الملف في القايمة", plus.custom_items("fiqh") == ["ملف ٣"], plus.custom_items("fiqh"))
    check("الترقيم الأصلي ما اتغيّرش", len(plus.section("fiqh")["items"]) == 2,
          plus.section("fiqh")["items"])
    check("section_full بيجمع", len(plus.section_full("fiqh")["items"]) == 3,
          plus.section_full("fiqh")["items"])
    check("find_item بيلاقي المضاف", (plus.find_item("fiqh", 2) or {}).get("t") == "ملف ٣",
          plus.find_item("fiqh", 2))

    ok, msg = plus.add_custom_item("fiqh", "ملف ٣")
    check("مش بيتكرر", ok is False and "موجود" in msg, msg)
    ok, msg = plus.add_custom_item("fiqh", "درس ١")
    check("مش بيضيف ملف أصلي", ok is False, msg)
    ok, msg = plus.add_custom_item("nope", "ملف")
    check("مادة غلط بترفض", ok is False, msg)

    added, msgs = plus.add_items("alg", ["ملف أ", "ملف ب", "ملف أ"])
    check("إضافة متعددة", added == 2, (added, msgs))
    check("رسالة التكرار", len(msgs) == 1, msgs)

    # التقدم والمجموع بيحسبوا المضاف
    total_items = len(plus.all_items())
    check("المجموع بقى 6", total_items == 6, total_items)
    plus.mark("fiqh", "ملف ٣")
    info = plus.subject_summary("fiqh")
    check("تقدم المادة بيحسب المضاف", info["total"] == 3 and info["done"] == 1, info)

    # الخطة بتشمل المضاف
    plan_titles = [t for _d, chunk in plus.week_plan(7) for _s, _i, t in chunk]
    check("المضاف في خطة الأسبوع", "ملف ٣" not in plan_titles and "ملف أ" in plan_titles,
          plan_titles)

    txt, kb = plus.custom_list_text("fiqh")
    keys = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
    check("شاشة الملفات المضافة", "ملفاتك المضافة" in txt, txt[:80])
    check("زرار حذف", any(k.startswith("p:delcustom:") for k in keys), keys)

    txt, kb, doc = plus.handle_command("/add fiqh ملف ٤، ملف ٥")
    check("أمر /add بيضيف اتنين", plus.custom_items("fiqh")[-2:] == ["ملف ٤", "ملف ٥"],
          plus.custom_items("fiqh"))
    check("رسالة الإضافة", "ضفت" in txt, txt[:60])
    txt, kb, doc = plus.handle_command("/add")
    check("أمر /add من غير وسيط بيشرح", "اكتب" in txt, txt[:80])
    txt, kb, doc = plus.handle_command("/add bad ملف")
    check("مادة غلط في الأمر", "مش موجودة" in txt, txt[:60])

    txt, kb, doc = plus.handle_callback("p:customlist:fiqh")
    check("زر الملفات المضافة", "ملفاتك المضافة" in txt, txt[:60])
    txt, kb, doc = plus.handle_callback("p:delcustom:fiqh:0")
    check("الحذف شغال", "ملف ٣" not in plus.custom_items("fiqh"), plus.custom_items("fiqh"))
    check("الحذف بيرجّع القايمة", "ملفاتك المضافة" in txt, txt[:60])

    # ---------------- النسخة الكاملة ZIP
    plus.add_note("fiqh", "*", "ملاحظة للاختبار")
    plus.add_grade("fiqh", "18/20")
    plus.set_exam("alg", "2027-01-15")

    blob = plus.bundle_zip()
    check("ZIP اتعمل", len(blob) > 500, len(blob))
    zf = zipfile.ZipFile(io.BytesIO(blob))
    names = zf.namelist()
    check("فيه النسخة JSON", "yosef-backup.json" in names, names)
    check("فيه الملاحظات", "yosef-notes.csv" in names, names)
    check("فيه الدرجات", "yosef-grades.csv" in names, names)
    check("فيه التقويم", "yosef-plan.ics" in names, names)
    check("فيه اقرأني", any("قرأني" in n for n in names), names)
    check("الـZIP سليم", zf.testzip() is None, zf.testzip())
    check("الملاحظات جوه فيها النص",
          "ملاحظة للاختبار" in zf.read("yosef-notes.csv").decode("utf-8-sig"),
          zf.read("yosef-notes.csv")[:80])
    check("التقويم جوه فيه الامتحان", b"BEGIN:VCALENDAR" in zf.read("yosef-plan.ics"))

    txt = plus.bundle_text()
    check("نص النسخة الكاملة", "نسخة كاملة" in txt, txt[:60])
    txt, kb, doc = plus.handle_callback("p:bundle")
    check("زر النسخة بيرجّع zip", doc == "zip", doc)
    txt, kb, doc = plus.handle_command("/bundle")
    check("أمر /bundle شغال", doc == "zip", doc)

    keys = [b["callback_data"] for row in plus.menu_rows() for b in row]
    check("زر الإضافة في المنيو", "p:addhelp" in keys, keys[-8:])
    check("زر النسخة في المنيو", "p:bundle" in keys, keys[-8:])

    # ---------------- النسخة الاحتياطية القديمة لسه شغالة
    restored, msg = plus.restore_bytes(plus.backup_bytes())
    check("الاستيراد لسه شغال", restored is True, msg)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الإضافة والنسخة الكاملة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
