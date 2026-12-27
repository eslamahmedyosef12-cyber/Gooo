#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: حصيلة المشاريع /projectstats + فحص بيانات طالب /studentdata (كوريو).

    python tests/projectstats_studentdata_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ps-")
os.environ["DB_PATH"] = str(Path(TMP) / "ps.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 354001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ندى٢٢", "أولى ثانوي", "معهد", "01000000013")
    db.touch_student(A, "ندى٢٢", "ندى٢٢")

    # ---------- فاضي
    check("حصيلة فاضية", "لسه مفيش مشاريع" in plus.project_stats_text(A),
          plus.project_stats_text(A)[:150])
    s = plus.project_stats(A)
    check("كل القيم صفر", s["n"] == 0 and s["chars"] == 0 and not s["langs"], s)

    # ---------- نزرع مشاريع
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "لعبة", "javascript", "x" * 100, "2026-12-01 10:00:00",
                "2026-12-05 10:00:00"))
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "حاسبة", "python", "y" * 50, "2026-12-02 10:00:00",
                "2026-12-20 10:00:00"))
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "لعبة٢", "javascript", "z" * 30, "2026-12-03 10:00:00",
                "2026-12-10 10:00:00"))

    s = plus.project_stats(A)
    check("٣ مشاريع", s["n"] == 3, s)
    check("إجمالي الحروف", s["chars"] == 180, s)
    check("اللغات", s["langs"] == {"javascript": 2, "python": 1}, s["langs"])
    check("آخر حفظ", s["last"] == "2026-12-20", s["last"])

    txt = plus.project_stats_text(A)
    check("عنوان الحصيلة", "حصيلة مشاريعك" in txt, txt[:200])
    check("فيه العدد", "3" in txt, txt[:300])
    check("فيه اللغات", "javascript" in txt and "python" in txt, txt[:400])
    check("فيه آخر حفظ", "2026-12-20" in txt, txt[:400])

    # ---------- فحص بيانات طالب
    bad = plus.student_data_text(A)
    check("طالب نضيف", "بياناته نضيفة" in bad, bad[:150])
    check("طالب مش موجود", "مش مسجل" in plus.student_data_text(999999),
          plus.student_data_text(999999)[:120])
    check("رقم غلط", "رقم الطالب" in plus.student_data_text("x"),
          plus.student_data_text("x")[:120])

    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 1, 999, 1, 0, "2026-12-20 10:00:00"))
    bad2 = plus.student_data_text(A)
    check("لقى الصف القديم", "صف قديم" in bad2 and "أخطاء" in bad2, bad2[:300])
    check("فيه الاسم", "ندى٢٢" in bad2, bad2[:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حصيلة المشاريع وفحص الطالب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
