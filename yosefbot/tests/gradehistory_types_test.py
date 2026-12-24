#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تاريخ الدرجات /gradehistory ودرجات حسب النوع /gradetypes (البوت الخاص).

    python yosefbot/tests/gradehistory_types_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-gh-")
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


def reset():
    st = plus.load()
    st["grades"] = {}
    plus.save(st)
    return plus.load()


def add(sid, score, total, name=""):
    st = plus.load()
    rows = st.setdefault("grades", {}).setdefault(sid, [])
    rows.append({"s": score, "m": total, "w": 1, "t": name, "d": plus.today()})
    plus.save(st)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    reset()

    # ---------- مادة مش موجودة / مفيش درجات
    check("مادة مش موجودة", "مش موجودة" in plus.grade_history_text("nope"))
    text = plus.grade_history_text("fiqh")
    check("مفيش درجات بيشرح", "مفيش درجات" in text, text[:150])
    check("قائمة فاضية", plus.grade_history("fiqh") == [])

    # ---------- درجات: ٥٠٪ ثم ٧٥٪ ثم ٩٠٪
    add("fiqh", 10, 20, "شهري")
    add("fiqh", 15, 20, "شهري")
    add("fiqh", 18, 20, "نهائي")
    rows = plus.grade_history("fiqh")
    check("٣ درجات", len(rows) == 3, rows)
    check("النسب صح", [int(round(r["pct"])) for r in rows] == [50, 75, 90],
          [r["pct"] for r in rows])

    text = plus.grade_history_text("fiqh")
    check("النص فيه المادة", "الفقه" in text, text[:200])
    check("النص فيه ٥٠", "50%" in text, text)
    check("النص فيه ٩٠", "90%" in text, text)
    check("النص فيه المتوسط", "المتوسط" in text and "72%" in text, text)
    check("النص فيه آخر ٣", "آخر ٣" in text, text)
    check("النص فيه أفضل وأضعف", "أفضل" in text and "أضعف" in text, text)
    check("النص فيه اسم النوع", "شهري" in text, text)
    check("النص بيقول في تحسن", "تحسن" in text, text)
    check("فيه سهم طالع", "⬆️" in text, text)

    # ---------- نازل
    reset()
    add("alg", 18, 20, "شهري")
    add("alg", 8, 20, "شهري")
    text = plus.grade_history_text("alg")
    check("النص بيحذر من النزول", "نازل" in text, text)
    check("فيه سهم نازل", "⬇️" in text, text)

    # ---------- ثابت
    reset()
    add("alg", 15, 20)
    add("alg", 15, 20)
    text = plus.grade_history_text("alg")
    check("النص بيقول ثابت", "ثابت" in text, text)

    # ---------- حسب النوع
    reset()
    text = plus.grade_types_text()
    check("مفيش درجات بيشرح", "مفيش درجات" in text, text[:150])

    add("fiqh", 12, 20, "شهري")
    add("fiqh", 16, 20, "شهري")
    add("fiqh", 19, 20, "نهائي")
    add("alg", 10, 20, "شهري")
    add("alg", 11, 20, "بدون اسم")

    data = plus.grade_types()
    check("فقه نوعين", set(plus.grade_types().get("fiqh", {})) == {"شهري", "نهائي"},
          plus.grade_types().get("fiqh"))
    text = plus.grade_types_text()
    check("النص فيه شهري", "شهري" in text, text[:300])
    check("النص فيه نهائي", "نهائي" in text, text)
    check("النص فيه الفقه", "الفقه" in text, text)
    check("النص فيه المتوسط لكل نوع", "المتوسط لكل نوع" in text, text)
    check("النص فيه أضعف نوع", "أضعف نوع" in text, text)
    # شهري: (60+80+50)/3 = 63% ← الأضعف
    check("الأضعف بدون اسم", "بدون اسم" in text.split("أضعف نوع")[1],
          text.split("أضعف نوع")[1][:80])

    # ---------- الأوامر
    res = plus.handle_command("/gradehistory fiqh")
    check("الأمر /gradehistory شغال", res is not None and res[0] and "تاريخ درجات" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/gradehistory")
    check("من غير مادة بيوجه", res is not None and res[0] and "/gradehistory" in res[0],
          (res or [None])[0])
    res = plus.handle_command("/gradetypes")
    check("الأمر /gradetypes شغال", res is not None and res[0] and "حسب نوع" in res[0],
          (res or [None])[0])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تاريخ الدرجات وأنواع الامتحانات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
