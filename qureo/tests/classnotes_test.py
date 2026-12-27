#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظات الفصل /classnotes (كوريو).

    python tests/classnotes_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cn-")
os.environ["DB_PATH"] = str(Path(TMP) / "cn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399601
B = 399602


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "شيماء٤٢", "أولى ثانوي", "معهد", "01000000035")
    db.touch_student(A, "شيماء٤٢", "شيماء٤٢")
    db.register_user(B, "ندى٤٣", "أولى ثانوي", "معهد", "01000000036")
    db.touch_student(B, "ندى٤٣", "ندى٤٣")

    rows = plus.class_notes()
    check("٢ طلاب", len(rows) == 2, rows)
    check("كلهم صفر", all(r["total"] == 0 for r in rows), rows)
    txt = plus.class_notes_text()
    check("عنوان", "ملاحظات الفصل" in txt, txt[:150])
    check("محدش كتب", "0</b> طالب" in txt, txt[:200])
    check("تحذير", "من غير أي ملاحظة" in txt, txt[:400])

    plus._ensure_lesson_notes()
    plus._ensure_ex_notes()
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES(?,?,?,?)", (A, 3, 2, "راجع المثال"))
    plus._exec("INSERT OR REPLACE INTO px_lesson_notes(user_id, level, lesson, note) "
               "VALUES(?,?,?,?)", (A, 4, 1, "درس تاني"))
    plus.set_ex_note(A, 3, 2, 1, "تمرين صعب")

    rows = plus.class_notes()
    first = rows[0]
    check("الأول شيماء", first["name"] == "شيماء٤٢", first)
    check("٢ دروس", first["lesson"] == 2, first)
    check("١ تمرين", first["ex"] == 1, first)
    check("الإجمالي ٣", first["total"] == 3, first)
    second = [r for r in rows if r["name"] == "ندى٤٣"][0]
    check("التانية صفر", second["total"] == 0, second)

    txt = plus.class_notes_text()
    check("فيه اللي كتب", "1</b> طالب" in txt, txt[:200])
    check("فيه الاسم", "شيماء٤٢" in txt, txt[:400])
    check("فيه التفاصيل", "دروس 2" in txt and "تمارين 1" in txt, txt[:400])
    check("فيه اللي لأ", "1</b> طالب من غير" in txt, txt[:500])

    h = plus.help_lines()
    check("الدليل فيه classnotes", "/classnotes" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات-الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
