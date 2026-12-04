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


if __name__ == "__main__":
    test_exam_stays_in_reached_levels()
    test_full_course_exam_has_later_levels()
    print("✅ الاختبار الشامل بيسأل من مستواك بس")
