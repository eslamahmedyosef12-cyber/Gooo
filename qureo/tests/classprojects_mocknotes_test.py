#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كود الفصل /classprojects + ملاحظات المحاكاة /mocknotes (كوريو).

    python tests/classprojects_mocknotes_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cp-")
os.environ["DB_PATH"] = str(Path(TMP) / "cp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398901
B = 398902
C = 398903


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mock(uid, score, total, started, note=""):
    plus._exec("INSERT INTO px_mock(user_id, picked, answers, started, deadline, state, "
               "score, total, note) VALUES(?,?,?,?,?,?,?,?,?)",
               (uid, json.dumps([[1, 0]]), "{}", started, started, "done", score, total, note))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "فاطمة٣٣"), (B, "أميرة٣٤"), (C, "هند٣٥")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000%03d" % (uid % 1000))
        db.touch_student(uid, name, name)

    # ---------- كود الفصل
    txt = plus.class_projects_text()
    check("مفيش كود", "مفيش طالب كتب كود" in txt, txt[:150])

    plus.project_create(A, "لعبة", "javascript")
    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?",
               ("console.log(1);\nconsole.log(2);", A, "لعبة"))
    plus.project_create(A, "حاسبة", "python")
    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?", ("print(1)" * 20, A, "حاسبة"))
    plus.project_create(B, "تجربة", "html")

    rows = plus.class_projects()
    check("٢ طلاب", len(rows) == 2, rows)
    check("الأول فاطمة", rows[0]["name"] == "فاطمة٣٣", rows[0])
    check("عدد المشاريع", rows[0]["n"] == 2, rows[0])
    check("طول الكود", rows[0]["chars"] > 40, rows[0])
    check("فيه تاريخ", len(rows[0]["last"]) == 10, rows[0])

    txt = plus.class_projects_text()
    check("عنوان", "كود الفصل" in txt, txt[:150])
    check("فيه العدد", "2</b> طالب" in txt, txt[:200])
    check("فيه الاسم", "فاطمة٣٣" in txt, txt[:400])
    check("فيه اللي لسه", "1</b> طالب لسه مفتحوش" in txt, txt[:500])

    # ---------- ملاحظات المحاكاة
    txt = plus.mock_notes_text(A)
    check("مفيش ملاحظات", "مفيش ملاحظات مسجلة" in txt, txt[:150])

    add_mock(A, 6, 10, "2026-12-20T10:00:00", "كنت مستعجل")
    add_mock(A, 8, 10, "2026-12-22T10:00:00", "نسيت أقرا السؤال")
    add_mock(A, 9, 10, "2026-12-24T10:00:00", "")
    add_mock(B, 5, 10, "2026-12-25T10:00:00", "ملاحظة بتاعت حد تاني")

    rows = plus.mock_notes_rows(A)
    check("٢ ملاحظات", len(rows) == 2, rows)
    check("الأحدث الأول", rows[0]["d"] == "2026-12-22", rows)
    check("من غير ملاحظة مستبعد", all(r["note"] for r in rows), rows)

    txt = plus.mock_notes_text(A)
    check("عنوان", "ملاحظاتك على المحاكاة" in txt, txt[:150])
    check("فيه العدد", "2</b> ملاحظة" in txt, txt[:200])
    check("فيه النص", "نسيت أقرا السؤال" in txt, txt[:400])
    check("فيه النسبة", "80%" in txt, txt[:400])
    check("مش فيه بتاع غيره", "بتاعت حد تاني" not in txt, txt[:600])

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه classprojects", "/classprojects" in h, "")
    check("الدليل فيه mocknotes", "/mocknotes" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كود-الفصل وملاحظات-المحاكاة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
