#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مشروع جديد /projectnew + كود المشروع /projectcode (كوريو).

    python tests/projectnew_code_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pn-")
os.environ["DB_PATH"] = str(Path(TMP) / "pn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "آية٢٢", "أولى ثانوي", "معهد", "01000000018")
    db.touch_student(A, "آية٢٢", "آية٢٢")

    # ---------- مشروع جديد
    ok, msg = plus.project_create(A, "لعبة٣")
    check("اتعمل", ok is True and "لعبة٣" in msg, msg)
    rows = plus.my_projects(A)
    check("مشروع واحد", len(rows) == 1 and rows[0]["name"] == "لعبة٣", rows)
    check("اللغة الافتراضية", rows[0]["lang"] == "javascript", rows[0])
    check("الكود فاضي", rows[0]["chars"] == 0, rows[0])

    ok, msg = plus.project_create(A, "حاسبة", "python")
    check("بلغة تانية", ok is True and "python" in msg, msg)
    ok, msg = plus.project_create(A, "  ")
    check("اسم فاضي", ok is False and "اكتب اسم" in msg, msg)
    ok, msg = plus.project_create(A, "س", "cobol")
    check("لغة غلط", ok is False and "اللغات المتاحة" in msg, msg)

    # ---------- كود المشروع
    check("مشروع مش موجود", "مفيش مشروع" in plus.project_code_text(A, "مش موجود"),
          plus.project_code_text(A, "مش موجود")[:120])

    empty = plus.project_code_text(A, "لعبة٣")
    check("كود فاضي", "المشروع فاضي" in empty, empty[:200])

    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?",
               ("console.log(1);\nconsole.log(2);", A, "لعبة٣"))
    code_txt = plus.project_code_text(A, "لعبة٣")
    check("عنوان الكود", "لعبة٣" in code_txt, code_txt[:200])
    check("فيه السطر", "console.log(1);" in code_txt, code_txt[:400])
    check("فيه التلميح", "/projectinfo" in code_txt, code_txt[:600])

    # سطور كتير
    many = "\n".join("line %d" % i for i in range(40))
    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?", (many, A, "حاسبة"))
    long_txt = plus.project_code_text(A, "حاسبة")
    check("بيقص السطور", "و20 سطر كمان" in long_txt, long_txt[-200:])

    # ---------- الحد الأقصى
    for i in range(28):
        plus._exec("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)",
                   (A, "م%d" % i, "python", ""))
    ok, msg = plus.project_create(A, "زيادة")
    check("الحد الأقصى", ok is False and "٣٠" in msg, msg)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المشروع الجديد وكوده ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
