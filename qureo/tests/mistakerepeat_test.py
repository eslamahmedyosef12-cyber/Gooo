#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mistakerepeat (غلطتها أكتر من مرة) + /goalsfile (ملف الأهداف) — كوريو.

    python tests/mistakerepeat_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mr-")
os.environ["DB_PATH"] = str(Path(TMP) / "mr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 386401


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000021")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش غلطات متكررة
    check("١ فاضي", plus.repeat_mistake_rows(U) == [], plus.repeat_mistake_rows(U))
    check("١ نص", "مفيش سؤال غلطته" in plus.repeat_mistakes_text(U),
          plus.repeat_mistakes_text(U))

    # ---------- ٢) غلطة مرة واحدة مش بتظهر
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 1, 0, t.isoformat()))
    check("٢ مرة واحدة برّا", plus.repeat_mistake_rows(U) == [], plus.repeat_mistake_rows(U))

    # ---------- ٣) غلطتين أو أكتر بتظهر
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 1, 4, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 2, 2, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 3, 9, 1, t.isoformat()))
    rows = plus.repeat_mistake_rows(U)
    check("٣ صفين", len(rows) == 2, rows)
    check("٣ الأكتر الأول", rows and rows[0]["hits"] == 4, rows)
    check("٣ المقفول برّا", all(r["qidx"] != 3 for r in rows), rows)
    txt = plus.repeat_mistakes_text(U)
    check("٣ نص", "غلطتها <b>4</b> مرة" in txt, txt)
    check("٣ نص الفهم", "فهم" in txt, txt)

    # ---------- ٤) ملف الأهداف
    plus.set_level_exam(U, 2, (t + dt.timedelta(days=4)).isoformat())
    plus.set_exam_time(U, 2, "09:00")
    plus.set_exam_goal(U, 2, 85)
    plus.set_weekly_goal(U, 5)
    path, name = plus.goals_file(U)
    check("٤ الملف", bool(path), (path, name))
    check("٤ الاسم", name == "goals.txt", name)
    body = Path(path).read_text(encoding="utf-8") if path else ""
    check("٤ العنوان", "أهدافي" in body, body[:80])
    check("٤ الامتحان", "مستوى 2" in body, body)
    check("٤ الهدف", "هدفي 85%" in body, body)
    check("٤ هدف الأسبوع", "هدف الأسبوع" in body, body)
    check("٤ الجاهزية", "الجاهزية" in body, body)

    # ---------- ٥) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("mistakerepeat", "goalsfile"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/mistakerepeat", "/goalsfile"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
