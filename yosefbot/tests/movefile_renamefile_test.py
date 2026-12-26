#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نقل ملف لمادة تانية /movefile + تغيير اسم ملف /renamefile (البوت الخاص).

    python yosefbot/tests/movefile_renamefile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mv-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    # ---------- تحقق من المدخلات
    ok, msg = plus.move_file("fiqh", "alg", st=plus.load())
    check("صيغة غلط مرفوضة", ok is False and "/movefile" in msg, msg)
    ok, msg = plus.move_file("fiqh::الوضوء", "xyz", st=plus.load())
    check("مادة مش موجودة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.move_file("fiqh::الوضوء", "fiqh", st=plus.load())
    check("نفس المادة", ok is False and "renamefile" in msg, msg)
    ok, msg = plus.move_file("fiqh::حاجة مش موجودة", "alg", st=plus.load())
    check("ملف مش موجود", ok is False and "مفيش ملف" in msg, msg)
    ok, msg = plus.move_file("fiqh::الوضوء", "alg", st=plus.load())
    check("ملف المنهج مايتنقلش", ok is False and "المنهج" in msg, msg)

    # ---------- نقل ملف ضافه المستخدم ببياناته
    plus.add_custom_item("fiqh", "ملف الفقه الزيادة")
    st = plus.load()
    st["items"][plus.key("fiqh", "ملف الفقه الزيادة")] = {
        "done": "2026-12-01", "reviews": 2, "hard": True}
    st["notes"][plus.key("fiqh", "ملف الفقه الزيادة")] = "ملاحظة الملف"
    st["notes_srs"][plus.key("fiqh", "ملف الفقه الزيادة")] = {"due": "2026-12-30", "reps": 1}
    st["plan_assigned"][plus.key("fiqh", "ملف الفقه الزيادة")] = "2026-12-02"
    plus.save(st)
    check("الملف اتضاف", "ملف الفقه الزيادة" in plus.file_titles("fiqh"),
          plus.file_titles("fiqh"))

    ok, msg = plus.move_file("fiqh::ملف الفقه الزيادة", "alg", st=plus.load())
    st = plus.load()
    check("النقل نجح", ok is True, msg)
    check("الرسالة فيها المادتين", "الفقه" in msg and "الجبر" in msg, msg)
    old_key = plus.key("fiqh", "ملف الفقه الزيادة")
    new_key = plus.key("alg", "ملف الفقه الزيادة")
    check("المفتاح القديم اتشال", old_key not in st["items"], st["items"])
    new_rec = st["items"].get(new_key) or {}
    check("البيانات راحت معاه", new_rec.get("done") == "2026-12-01", new_rec)
    check("علامة الصعب اتنقلت", new_rec.get("hard") is True, new_rec)
    check("الملاحظة اتنقلت", st["notes"].get(new_key) == "ملاحظة الملف", st["notes"])
    check("بطاقة المراجعة اتنقلت", new_key in st["notes_srs"], st["notes_srs"])
    check("الخطة اتنقلت", new_key in st["plan_assigned"], st["plan_assigned"])
    check("الملف ظاهر في المادة الجديدة", "ملف الفقه الزيادة" in plus.file_titles("alg"),
          plus.file_titles("alg"))
    check("الملف مش ظاهر في القديمة", "ملف الفقه الزيادة" not in plus.file_titles("fiqh"),
          plus.file_titles("fiqh"))
    check("باقي ملفات القديمة زي ما هي", "الصلاة" in plus.file_titles("fiqh"),
          plus.file_titles("fiqh"))

    ok, msg = plus.move_file("alg::ملف الفقه الزيادة", "xyz", st=plus.load())
    check("النقل لمادة مش موجودة", ok is False, msg)
    ok, msg = plus.move_file("alg::ملف الفقه الزيادة", "fiqh", st=plus.load())
    st = plus.load()
    check("الرجوع للمادة الأصلية شغال", ok is True, msg)
    check("البيانات رجعت معاه", (st["items"].get(old_key) or {}).get("done") == "2026-12-01",
          st["items"])
    check("ظاهر تاني في الفقه", "ملف الفقه الزيادة" in plus.file_titles("fiqh"),
          plus.file_titles("fiqh"))
    ok, msg = plus.move_file("fiqh::ملف الفقه الزيادة", "alg", st=plus.load())
    check("رجعناه الجبر للاختبار اللي بعده", ok is True, msg)

    # ---------- تغيير الاسم
    ok, msg = plus.rename_file("fiqh", "", st=plus.load())
    check("rename من غير ::", ok is False, msg)
    ok, msg = plus.rename_file("fiqh::الصلاة", "الصلاة والسنن", st=plus.load())
    check("ملف المنهج مايتغيرش اسمه", ok is False and "المنهج" in msg, msg)
    ok, msg = plus.rename_file("fiqh::مش موجود", "جديد", st=plus.load())
    check("اسم قديم مش موجود", ok is False and "مفيش ملف" in msg, msg)

    st = plus.load()
    st["notes"][plus.key("alg", "ملف الفقه الزيادة")] = "ملاحظة بعد النقل"
    plus.save(st)

    ok, msg = plus.rename_file("alg::ملف الفقه الزيادة", "مراجعة الفقه", st=plus.load())
    st = plus.load()
    check("الاسم اتغير", ok is True, msg)
    check("الاسم القديم راح", plus.key("alg", "ملف الفقه الزيادة") not in st["items"], st["items"])
    renamed = st["items"].get(plus.key("alg", "مراجعة الفقه")) or {}
    check("البيانات مع الاسم الجديد", renamed.get("done") == "2026-12-01", renamed)
    check("الملاحظة مع الاسم الجديد",
          st["notes"].get(plus.key("alg", "مراجعة الفقه")) == "ملاحظة بعد النقل", st["notes"])
    check("الاسم الجديد في القائمة", "مراجعة الفقه" in plus.file_titles("alg"),
          plus.file_titles("alg"))
    check("الاسم القديم اتشال من القائمة", "ملف الفقه الزيادة" not in plus.file_titles("alg"),
          plus.file_titles("alg"))
    ok, msg = plus.rename_file("alg::مراجعة الفقه", "المعادلات", st=plus.load())
    check("اسم موجود مرفوض", ok is False and "خلاص" in msg, msg)

    # ---------- الأوامر موصولة
    res = plus.handle_command("/movefile alg::مراجعة الفقه fiqh")
    check("أمر /movefile شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/movefile")
    check("أمر /movefile من غير وسائط", bool(res) and "/movefile" in res[0],
          (res or [""])[0][:120])
    res = plus.handle_command("/renamefile fiqh::مراجعة الفقه::مراجعة فقه")
    check("أمر /renamefile شغال", bool(res) and bool(res[0]), (res or [""])[0][:80])
    res = plus.handle_command("/renamefile")
    check("أمر /renamefile من غير وسائط", bool(res) and "/renamefile" in res[0],
          (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات نقل وتغيير اسم الملفات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
