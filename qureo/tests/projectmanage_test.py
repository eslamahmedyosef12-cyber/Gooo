#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تغيير اسم مشروع /projectrename + مسح مشروع /projectdel (كوريو).

    python tests/projectmanage_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pm-")
os.environ["DB_PATH"] = str(Path(TMP) / "pm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 387001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ريم٢٢", "أولى ثانوي", "معهد", "01000000016")
    db.touch_student(A, "ريم٢٢", "ريم٢٢")

    # ---------- فاضي
    ok, msg = plus.project_rename(A, "لعبتي", "جديد")
    check("مفيش مشاريع", ok is False and "مفيش مشروع" in msg, msg)
    ok, msg = plus.project_delete(A, "لعبتي")
    check("مسح من غير مشاريع", ok is False and "مفيش مشروع" in msg, msg)

    # ---------- نزرع
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "لعبتي", "javascript", "x" * 40, "2026-12-01 10:00:00",
                "2026-12-05 10:00:00"))
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "حاسبة", "python", "y" * 20, "2026-12-02 10:00:00",
                "2026-12-20 10:00:00"))

    # ---------- تغيير الاسم
    ok, msg = plus.project_rename(A, "لعبتي", "لعبة الأسد")
    check("اتغير الاسم", ok is True and "لعبة الأسد" in msg, msg)
    names = [r["name"] for r in plus.my_projects(A)]
    check("الاسم الجديد موجود", "لعبة الأسد" in names, names)
    check("الاسم القديم راح", "لعبتي" not in names, names)

    ok, msg = plus.project_rename(A, "حاسب", "حاسبة٢")
    check("بحث جزئي في التغيير", ok is True and "حاسبة٢" in msg, msg)

    ok, msg = plus.project_rename(A, "لعبة الأسد", "   ")
    check("اسم فاضي", ok is False and "اكتب الاسم الجديد" in msg, msg)
    ok, msg = plus.project_rename(A, "مش موجود", "س")
    check("مشروع مش موجود", ok is False and "مفيش مشروع" in msg, msg)

    # ---------- المسح
    ok, msg = plus.project_delete(A, "حاسبة٢")
    check("اتمسح", ok is True and "اتمسح" in msg, msg)
    names = [r["name"] for r in plus.my_projects(A)]
    check("فضل واحد", len(names) == 1 and names[0] == "لعبة الأسد", names)
    ok, msg = plus.project_delete(A, "حاسبة٢")
    check("مسح تاني فشل", ok is False, msg)

    # مشروع مستخدم تاني ما يتمسحش
    B = 387002
    db.register_user(B, "سلمى٢٣", "أولى ثانوي", "معهد", "01000000017")
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (B, "لعبة الأسد", "python", "z", "2026-12-01 10:00:00", "2026-12-01 10:00:00"))
    ok, msg = plus.project_delete(A, "لعبة الأسد")
    check("مسح مشروع بتاعه", ok is True, msg)
    others = plus.my_projects(B)
    check("مشروع التاني لسه", len(others) == 1, others)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات إدارة المشاريع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
