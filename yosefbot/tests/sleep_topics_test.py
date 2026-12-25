#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نومك /sleep + خريطة المواضيع /topics (البوت الخاص).

    python yosefbot/tests/sleep_topics_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-slp-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    td = dt.date.fromisoformat(plus.today())

    # ---------- نومك: التحقق من المدخلات
    ok, msg = plus.add_sleep("abc", st=st)
    check("نص مش رقم مرفوض", ok is False and "7.5" in msg, msg)
    ok, msg = plus.add_sleep("20", st=st)
    check("٢٠ ساعة مرفوضة", ok is False and "١٦" in msg, msg)
    ok, msg = plus.add_sleep("0", st=st)
    check("صفر مرفوض", ok is False, msg)

    st = plus.load()
    ok, msg = plus.add_sleep("7,5", st=st)
    check("فاصلة عشرية مقبولة", ok is True, msg)
    check("اتسجل ٧.٥ النهارده", (plus.load().get("sleep") or {}).get(plus.today()) == 7.5,
          plus.load().get("sleep"))

    # ---------- نوم أيام فاتت + تركيز اليوم اللي بعدها
    st = plus.load()
    plus.add_sleep("8", st=st, day=(td - dt.timedelta(days=3)).isoformat())
    plus.add_sleep("5.5", st=st, day=(td - dt.timedelta(days=2)).isoformat())
    st = plus.load()
    st.setdefault("minutes_by_day", {})[(td - dt.timedelta(days=2)).isoformat()] = 120
    st["minutes_by_day"][(td - dt.timedelta(days=1)).isoformat()] = 40
    plus.save(st)

    st = plus.load()
    rows = plus.sleep_rows(7, st)
    check("٧ صفوف", len(rows) == 7, len(rows))
    check("آخر صف النهارده", rows[-1]["d"] == plus.today(), rows[-1])
    s = plus.sleep_stats(14, st)
    check("٣ أيام مسجلة", s["logged"] == 3, s["logged"])
    check("متوسط ٧.٠", abs(s["avg"] - 7.0) < 1e-9, s["avg"])
    check("ليلتين ٧+ (النهارده والفايتة)", s["good"] == 2, s["good"])
    check("ليلة أقل من ٦ واحدة", s["short"] == 1, s["short"])
    check("تركيز بعد ليلة كويسة ٦٠", abs(s["good_min"] - 60.0) < 1e-9, s["good_min"])
    check("تركيز بعد ليلة قصيرة ٤٠", abs(s["short_min"] - 40.0) < 1e-9, s["short_min"])

    txt = plus.sleep_text(st)
    check("النص فيه المتوسط", "متوسطك" in txt, txt[:300])
    check("النص فيه مقارنة النوم", "بتذاكر أكتر" in txt, txt[:600])
    check("النص فيه صف النهارده", plus.today()[5:] in txt, txt[:300])

    empty = plus.load()
    empty["sleep"] = {}
    check("من غير تسجيل", "مفيش نوم مسجل" in plus.sleep_text(empty), plus.sleep_text(empty)[:200])

    # ---------- خريطة المواضيع: التحقق
    ok, msg = plus.add_topic("xxx", "حاجة", 3, st=st)
    check("مادة مش موجودة مرفوضة", ok is False and "مش موجودة" in msg, msg)
    ok, msg = plus.add_topic("fiqh", "", 3, st=st)
    check("من غير عنوان مرفوض", ok is False, msg)
    ok, msg = plus.add_topic("fiqh", "الوضوء", 9, st=st)
    check("٩ بره المدى", ok is False, msg)
    ok, msg = plus.add_topic("fiqh", "الوضوء", "abc", st=st)
    check("نص مكان الرقم مرفوض", ok is False, msg)

    ok, msg = plus.add_topic("fiqh", "الوضوء", 2, st=st)
    check("تسجيل الوضوء", ok is True and "2/٥" in msg, msg)
    st = plus.load()
    plus.add_topic("fiqh", "الصلاة", 4, st=st)
    st = plus.load()
    plus.add_topic("alg", "المعادلات", 5, st=st)

    st = plus.load()
    rows = plus.topics_rows(st)
    check("٣ مواضيع", len(rows) == 3, rows)
    check("الأضعف الأول", rows[0]["title"] == "الوضوء" and rows[0]["c"] == 2, rows[0])
    check("الأقوى الآخر", rows[-1]["title"] == "المعادلات" and rows[-1]["c"] == 5, rows[-1])
    check("اسم المادة ظاهر", rows[0]["name"] == "الفقه", rows[0])

    txt = plus.topics_text(st)
    check("النص فيه العدد", "3" in txt, txt[:300])
    check("النص فيه محتاجة شغل", "محتاجة شغل" in txt, txt[:300])
    check("النص فيه اقتراح", "ابدأ بـ" in txt, txt[:600])

    plus.add_topic("fiqh", "الوضوء", 5, st=st)
    st = plus.load()
    rows = plus.topics_rows(st)
    check("التحديث مش بيضيف موضوع", len(rows) == 3, rows)
    check("الثقة اتحدثت", [r for r in rows if r["title"] == "الوضوء"][0]["c"] == 5, rows)
    txt = plus.topics_text(st)
    check("مفيش ضعيف بعد التحديث", "مفيش موضوع ضعيف" in txt, txt[:600])

    empty = plus.load()
    empty["topics"] = {}
    check("من غير مواضيع", "لسه مفيش مواضيع" in plus.topics_text(empty),
          plus.topics_text(empty)[:200])

    # ---------- الأوامر موصولة
    plus.save(st)
    res = plus.handle_command("/sleep 7")
    check("أمر /sleep شغال", res and "سجلت" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/topics fiqh الوضوء 3")
    check("أمر /topics شغال", res and "سجلت" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/topics fiqh الوضوء")
    check("أمر ناقص بيشرح", res and "topics" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/topics")
    check("عرض المواضيع شغال", res and "خريطة ثقتك" in res[0], (res or [""])[0][:120])
    res = plus.handle_command("/sleep")
    check("عرض النوم شغال", res and "نومك" in res[0], (res or [""])[0][:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النوم والمواضيع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
