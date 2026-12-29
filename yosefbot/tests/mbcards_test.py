#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mbcards و /examkitday في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mc-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.mb_cards_text(plus.load())
    check("من غير غلطات بيقول", "مفيش غلطات مفتوحة" in txt, txt[:140])

    st = plus.load()
    st["mistake_bank"] = [
        {"d": plus.today(), "sid": "fiqh", "what": "نسيت التشهد", "why": "استعجلت", "fixed": ""},
        {"d": plus.today(), "sid": "alg", "what": "غلطت في الإشارة", "why": "", "fixed": ""},
        {"d": plus.today(), "sid": "fiqh", "what": "اتصلحت خلاص", "why": "", "fixed": plus.today()},
    ]
    plus.save(st)

    d = plus.mb_cards(plus.load())
    check("عمل بطاقتين", d["added"] == 2, d)
    check("ساب المصلحة", d["open"] == 2, d)
    st = plus.load()
    k = plus.key("fiqh", "غلطة 1")
    check("البطاقة اتخزنت", k in (st.get("notes") or {}), list(st.get("notes") or {})[:3])
    check("فيها السبب", "استعجلت" in str((st.get("notes") or {}).get(k)), st.get("notes"))
    check("مستحقة النهارده", str(((st.get("notes_srs") or {}).get(k) or {}).get("due"))[:10]
          == plus.today(), (st.get("notes_srs") or {}).get(k))

    d2 = plus.mb_cards(plus.load())
    check("مش بيتكرر", d2["added"] == 0, d2)
    txt = plus.mb_cards_text(plus.load())
    check("النص بيقول عندها بطاقة", "بطاقة خلاص" in txt or "كل غلطاتك" in txt, txt[:200])

    # ليلة الشنطة
    d = plus.exam_kit_day(plus.load())
    check("من غير امتحان مرفوض", not d["ok"], d)

    st = plus.load()
    st["exams"]["fiqh"] = (d0 + dt.timedelta(days=4)).isoformat()
    plus.save(st)
    d = plus.exam_kit_day(plus.load())
    check("التذكير اتحدد", d["ok"], d)
    check("قبل الامتحان بيوم", d["date"] == (d0 + dt.timedelta(days=3)).isoformat(), d)
    st = plus.load()
    rows = [r for r in (st.get("once_reminders") or [])
            if str(r.get("date") or "")[:10] == d["date"]]
    check("التذكير متسجل", bool(rows), st.get("once_reminders"))
    if rows:
        check("الساعة 20:00", str(rows[0].get("at")) == "20:00", rows[0])
        check("فيه اسم المادة", "الفقه" in str(rows[0].get("t")), rows[0])

    d2 = plus.exam_kit_day(plus.load())
    check("مش بيتكرر", d2.get("exists") is True, d2)

    st = plus.load()
    st["exams"]["fiqh"] = plus.today()
    plus.save(st)
    d = plus.exam_kit_day(plus.load())
    check("امتحان النهارده بيقول دلوقتي", not d["ok"] and "النهارده" in d["msg"], d)

    res = plus.handle_command("/mbcards")
    check("أمر البطاقات شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/examkitday")
    check("أمر ليلة الشنطة شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات بطاقات الغلطات وليلة الشنطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
