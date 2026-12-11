# -*- coding: utf-8 -*-
"""الاختبار الشامل لازم يسأل من المستويات اللي الطالب وصلها بس."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-exam-")
os.environ["DB_PATH"] = str(Path(TMP) / "exam.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import bot  # noqa: E402
import content as C  # noqa: E402
import db  # noqa: E402

UID = 555000111


def levels_of(run):
    return [lv for lv, _ in run["items"]]


def set_level(level):
    import sqlite3

    con = sqlite3.connect(os.environ["DB_PATH"])
    con.execute("update students set last_level=? where user_id=?", (level, UID))
    con.commit()
    con.close()


def test_exam_stays_in_reached_levels():
    db.init_db()
    db.touch_student(UID, "tester", "Tester")
    set_level(9)
    run = bot.start_run(UID, "exam")
    assert run["items"], "الاختبار فاضي"
    assert max(levels_of(run)) <= 9, f"أسئلة من مستوى أعلى: {sorted(set(levels_of(run)))}"
    assert run["upto"] == 9, run["upto"]
    assert "لـ 9" in bot.run_text(run) or "1 لـ 9" in bot.run_text(run), bot.run_text(run)[:120]


def test_full_course_exam_has_later_levels():
    set_level(C.levels_count())
    seen = set()
    for _ in range(3):
        seen.update(levels_of(bot.start_run(UID, "exam")))
    assert max(seen) > 9, f"الاختبار الشامل مش بيجيب مستويات متقدمة: {sorted(seen)}"


def test_new_student_exam_stays_in_level_1():
    """طالب جديد في مستوى 1 كان بياخد أسئلة من 17 مستوى (الأسئلة القليلة كانت بتلغي الإصلاح)."""
    set_level(1)
    run = bot.start_run(UID, "exam")
    assert run["items"], "الاختبار فاضي"
    assert set(levels_of(run)) == {1}, f"أسئلة من بره مستواه: {sorted(set(levels_of(run)))}"
    assert run["upto"] == 1, run["upto"]
    head = bot.run_text(run)
    assert "لـ 1" not in head, head[:120]


def test_every_level_exam_in_scope():
    for lv in range(1, C.levels_count() + 1):
        set_level(lv)
        for _ in range(2):
            run = bot.start_run(UID, "exam")
            assert run["items"], f"اختبار فاضي في مستوى {lv}"
            assert max(levels_of(run)) <= lv, (lv, sorted(set(levels_of(run))))


if __name__ == "__main__":
    test_exam_stays_in_reached_levels()
    test_full_course_exam_has_later_levels()
    test_new_student_exam_stays_in_level_1()
    test_every_level_exam_in_scope()
    print("✅ الاختبار الشامل بيسأل من مستواك بس")
