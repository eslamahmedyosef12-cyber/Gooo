#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أسبابك وملاحظاتك على الأخطاء /mistakenotes + ظهورها في /mistakes (كوريو).

    python tests/mistakenotes_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mn2-")
os.environ["DB_PATH"] = str(Path(TMP) / "mn2.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سهام٤٨", "أولى ثانوي", "معهد", "01000000041")
    db.touch_student(A, "سهام٤٨", "سهام٤٨")

    txt = plus.mistake_notes_text(A)
    check("مفيش حاجة", "مفيش أسباب أو ملاحظات" in txt, txt[:150])

    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 4, 3, 0))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 7, 1, 0))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 4, 1, 2, 1))

    # بدون سبب/ملاحظة لسه فاضي
    check("لسه فاضي", plus.mistake_notes_text(A).count("مفيش أسباب") == 1,
          plus.mistake_notes_text(A)[:120])

    plus.set_mistake_reason(A, 3, 4, "نسيان")
    plus._ensure_mistake_note_col()
    plus._exec("UPDATE mistakes SET note=? WHERE user_id=? AND level=? AND qidx=?",
               ("راجع الخطوة ٢", A, 3, 4))
    plus._exec("UPDATE mistakes SET note=? WHERE user_id=? AND level=? AND qidx=?",
               ("سؤال صعب", A, 4, 1))

    rows = plus.mistake_notes_rows(A)
    check("٢ عليهم حاجة", len(rows) == 2, rows)
    check("الأكتر غلط الأول", rows[0]["hits"] == 3, rows[0])

    txt = plus.mistake_notes_text(A)
    check("عنوان", "أسبابك وملاحظاتك" in txt, txt[:150])
    check("فيه العدد", "2</b> سؤال" in txt, txt[:200])
    check("فيه السبب", "نسيان" in txt, txt[:500])
    check("فيه الملاحظة", "راجع الخطوة ٢" in txt, txt[:600])
    check("فيه المقفول", "اتقفلت" in txt, txt[:700])

    txt3 = plus.mistake_notes_text(A, 3)
    check("لمستوى ٣", "المستوى 3" in txt3, txt3[:120])
    check("مش فيه مستوى ٤", "سؤال صعب" not in txt3, txt3[:500])

    # بيبانوا في كراسة الأخطاء
    text, _kb = plus.mistakes_text(A)
    check("في كراسة الأخطاء السبب", "نسيان" in text, text[:800])
    check("في كراسة الأخطاء الملاحظة", "راجع الخطوة ٢" in text, text[:900])

    h = plus.help_lines()
    check("الدليل فيه mistakenotes", "/mistakenotes" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسباب-وملاحظات-الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
