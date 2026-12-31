#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /levelset (تخصيص مستوى) + /lessonmark (تعليم درس كمقروء)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-lset-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8829031


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب إعدادات", "الثالث الثانوي", "الأزهر", "01000000120")
    db.touch_student(UID, "طالب إعدادات", "طالب إعدادات")

    # ---------- ١) عرض
    txt = plus.level_set_text(UID, 1)
    check("النص فيه الهدف", "الهدف اليومي" in txt, txt[:300])
    check("النص فيه الأمر", "/levelset 1 goal" in txt, txt[:400])

    # ---------- ٢) التعديل
    ok, msg = plus.level_set(UID, 1, "goal", "3")
    check("الهدف اتغير", ok, msg)
    check("محفوظ", plus.level_goal(UID, 1) == 3, plus.level_goal(UID, 1))
    ok2, _ = plus.level_set(UID, 1, "diff", "hard")
    check("الصعوبة اتغيرت", ok2 and plus.level_diff(UID, 1) == "hard", plus.level_diff(UID, 1))
    ok3, _ = plus.level_set(UID, 1, "hidden", "on")
    check("الإخفاء", ok3 and plus.pref(UID, "lv:1", "hidden") == "1")
    ok4, _ = plus.level_set(UID, 1, "pinned", "off")
    check("التثبيت off", ok4 and plus.pref(UID, "lv:1", "pinned") == "0")
    ok5, _ = plus.level_set(UID, 1, "remind", "off")
    check("التذكير off", ok5 and plus.level_remind(UID, 1) is False)

    bad, _ = plus.level_set(UID, 1, "goal", "99")
    check("هدف كبير مرفوض", not bad)
    bad2, _ = plus.level_set(UID, 1, "diff", "مستحيل")
    check("صعوبة غلط مرفوضة", not bad2)
    bad3, _ = plus.level_set(UID, 1, "xxx", "1")
    check("إعداد غلط مرفوض", not bad3)
    bad4, _ = plus.level_set(UID, 1, "hidden", "maybe")
    check("on/off مطلوب", not bad4)
    bad5, _ = plus.level_set(UID, 999, "goal", "2")
    check("مستوى غلط مرفوض", not bad5)

    txt = plus.level_set_text(UID, 1)
    check("العرض اتحدث", "<b>3</b>" in txt, txt[:400])

    # ---------- ٣) تعليم درس
    lv = int(plus.C.index()["levels"][0]["n"])
    total = len(plus.C.level(lv)["lessons"])
    ok6, msg6 = plus.lesson_mark(UID, lv, 1)
    check("الدرس اتعلّم", ok6, msg6)
    check("اتسجل", 1 in (db.lessons_seen(UID, lv) or set()), db.lessons_seen(UID, lv))
    bad6, msg_b = plus.lesson_mark(UID, lv, 1)
    check("متكرر مرفوض", not bad6, msg_b)
    bad7, _ = plus.lesson_mark(UID, lv, total + 5)
    check("درس بره المدى مرفوض", not bad7)
    bad8, _ = plus.lesson_mark(UID, 999, 1)
    check("مستوى غلط مرفوض", not bad8)
    bad9, _ = plus.lesson_mark(UID, "x", "y")
    check("مدخلات غلط", not bad9)

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر levelset مسجل", "levelset" in names)
    check("أمر lessonmark مسجل", "lessonmark" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تخصيص المستوى وتعليم الدروس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
