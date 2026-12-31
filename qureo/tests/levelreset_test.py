#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /levelreset (إرجاع إعدادات المستوى) + /lessonunmark (شيل تعليم درس)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-lrst-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8830032


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب تصفير", "الثالث الثانوي", "الأزهر", "01000000130")
    db.touch_student(UID, "طالب تصفير", "طالب تصفير")

    # ---------- ١) مفيش إعدادات
    bad, msg = plus.level_reset(UID, 1)
    check("مفيش إعدادات", not bad, msg)
    bad2, _ = plus.level_reset(UID, 999)
    check("مستوى غلط", not bad2)
    bad3, _ = plus.level_reset(UID, "x")
    check("رقم غلط", not bad3)

    # ---------- ٢) بعد التخصيص
    plus.level_set(UID, 1, "goal", "4")
    plus.level_set(UID, 1, "hidden", "on")
    ok, msg2 = plus.level_reset(UID, 1)
    check("اتصفّر", ok, msg2)
    check("الهدف رجع ٢", plus.level_goal(UID, 1) == 2, plus.level_goal(UID, 1))
    check("الإخفاء رجع off", plus.pref(UID, "lv:1", "hidden") != "1")
    check("مفيش صفوف", plus._scalar(
        "SELECT COUNT(*) FROM px_prefs WHERE user_id=? AND scope='lv:1'", (UID,)) == 0)

    # ---------- ٣) تعليم درس وشيله
    lv = int(plus.C.index()["levels"][0]["n"])
    total = len(plus.C.level(lv)["lessons"])
    bad4, _ = plus.lesson_unmark(UID, lv, 1)
    check("مش متعلّم", not bad4)
    plus.lesson_mark(UID, lv, 1)
    plus.lesson_mark(UID, lv, 2)
    check("اتعلموا", len(db.lessons_seen(UID, lv)) == 2, db.lessons_seen(UID, lv))

    ok5, msg5 = plus.lesson_unmark(UID, lv, 1)
    check("اتشال", ok5, msg5)
    seen = db.lessons_seen(UID, lv) or set()
    check("١ مش موجود", 1 not in seen, seen)
    check("٢ لسه", 2 in seen, seen)
    check("النص فيه التقدم", "%d" % total in msg5 or "من" in msg5, msg5)

    bad6, _ = plus.lesson_unmark(UID, 999, 1)
    check("مستوى غلط", not bad6)
    bad7, _ = plus.lesson_unmark(UID, "x", "y")
    check("مدخلات غلط", not bad7)

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر levelreset مسجل", "levelreset" in names)
    check("أمر lessonunmark مسجل", "lessonunmark" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات تصفير المستوى وشيل تعليم الدروس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
