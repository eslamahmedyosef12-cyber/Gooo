#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /reviewqueue (طابور المراجعة) + /challengeinvite — كوريو.

    python tests/reviewqueue_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rq-")
os.environ["DB_PATH"] = str(Path(TMP) / "rq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 373201


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000002")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) مفيش حاجة مستحقة
    check("١ فاضي", plus.review_queue_rows(U) == [], plus.review_queue_rows(U))
    txt = plus.review_queue_text(U)
    check("١ نص", "مفيش حاجة مستحقة" in txt, txt)

    # ---------- ٢) درس مستحق + تمرين محتاج مراجعة + خطأ مفتوح
    plus.db.mark_lesson(U, 2, 1)
    plus._exec("UPDATE lesson_progress SET seen_at=? WHERE user_id=? AND level=2 AND lesson=1",
               ((t - dt.timedelta(days=10)).isoformat(), U))
    plus._exec("INSERT OR REPLACE INTO exercise_marks(user_id, level, lesson, ex_index, mark, ts) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 1, 0, "review", t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 0, 2, 0, t.isoformat()))
    rows = plus.review_queue_rows(U)
    check("٢ صف واحد", len(rows) == 1, rows)
    r = rows[0] if rows else {}
    check("٢ المستوى", r.get("lv") == 2, r)
    check("٢ درس", r.get("lessons") == 1, r)
    check("٢ تمرين", r.get("ex") == 1, r)
    check("٢ خطأ", r.get("mistakes") == 1, r)
    check("٢ إجمالي", r.get("total") == 3, r)
    txt = plus.review_queue_text(U)
    check("٢ نص المستوى", "مستوى 2" in txt or "مستوى <b>2</b>" in txt, txt)
    check("٢ نص الإجمالي", "<b>3</b>" in txt, txt)

    # ---------- ٣) الترتيب بالأقرب امتحانًا
    plus._exec("INSERT OR REPLACE INTO px_meta(key, value) VALUES (?,?)",
               ("lvexams:%d" % U, '{"2": "%s", "3": "%s"}'
                % ((t + dt.timedelta(days=9)).isoformat(),
                   (t + dt.timedelta(days=2)).isoformat())))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 3, 0, 1, 0, t.isoformat()))
    rows = plus.review_queue_rows(U)
    check("٣ مستويين", len(rows) == 2, rows)
    check("٣ الأول الأقرب", rows and rows[0]["lv"] == 3, rows)
    check("٣ الأيام", rows and rows[0]["days"] == 2, rows)
    txt = plus.review_queue_text(U)
    check("٣ نص الأيام", "فاضل 2 يوم" in txt, txt)

    # ---------- ٤) بعد إغلاق الخطأ المستوى بيختفي
    plus._exec("UPDATE mistakes SET mastered=1 WHERE user_id=?", (U,))
    plus._exec("DELETE FROM exercise_marks WHERE user_id=?", (U,))
    rows = plus.review_queue_rows(U)
    check("٤ بس الدرس", len(rows) == 1 and rows[0]["lessons"] == 1
          and rows[0]["ex"] == 0 and rows[0]["mistakes"] == 0, rows)

    # ---------- ٥) دعوة تحدي الفصل
    txt = plus.challenge_invite_text(U)
    check("٥ عنوان", "دعوة تحدي الفصل" in txt, txt)
    check("٥ أمر", "/daily" in txt, txt)
    check("٥ لسه ما شاركش", "لسه ما شاركتش" in txt, txt)

    # ---------- ٦) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("reviewqueue", "challengeinvite"):
        check("أمر %s متسجل" % c, c in names, names[-8:])
    h = plus.help_lines()
    check("الدليل فيه reviewqueue", "/reviewqueue" in h, h[-200:])
    check("الدليل فيه challengeinvite", "/challengeinvite" in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
