#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نزّل كود مشروعك /projectfile + انسخ مشروع /projectdup (كوريو).

    python tests/projectfile_dup_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pf-")
os.environ["DB_PATH"] = str(Path(TMP) / "pf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398801


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "دينا٣٢", "أولى ثانوي", "معهد", "01000000028")
    db.touch_student(A, "دينا٣٢", "دينا٣٢")

    # ---------- ملف المشروع
    path, info = plus.project_file(A, "مش موجود")
    check("مشروع مش موجود", path is None and "مفيش مشروع" in info, info)

    plus.project_create(A, "لعبة٣", "javascript")
    path, info = plus.project_file(A, "لعبة٣")
    check("فاضي ميتنزلش", path is None and "فاضي" in info, info)

    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?",
               ("console.log('hi');\nconsole.log(2);", A, "لعبة٣"))
    path, info = plus.project_file(A, "لعبة٣")
    check("اتعمل ملف", path is not None and Path(path).exists(), (path, info))
    check("الامتداد js", info.endswith(".js"), info)
    check("الكود جوه", "console.log('hi');" in Path(path).read_text(encoding="utf-8"), info)

    plus.project_create(A, "حاسبة", "python")
    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?", ("print(1)", A, "حاسبة"))
    path2, info2 = plus.project_file(A, "حاسبة")
    check("الامتداد py", info2.endswith(".py"), info2)

    # ---------- نسخ المشروع
    ok, msg = plus.project_dup(A, "مش موجود", "نسخة")
    check("مصدر مش موجود", ok is False and "مفيش مشروع" in msg, msg)
    ok, msg = plus.project_dup(A, "لعبة٣", "")
    check("اسم فاضي", ok is False and "الاسم الجديد" in msg, msg)
    ok, msg = plus.project_dup(A, "لعبة٣", "حاسبة")
    check("اسم مستخدم", ok is False and "بالفعل" in msg, msg)

    ok, msg = plus.project_dup(A, "لعبة٣", "لعبة٤")
    check("اتنسخ", ok is True and "نسخة" in msg, msg)
    rows = plus.my_projects(A)
    names = [r["name"] for r in rows]
    check("٣ مشاريع", len(rows) == 3, names)
    check("النسخة موجودة", "لعبة٤" in names, names)
    dup = plus.project_find(A, "لعبة٤")
    check("الكود اتنسخ", "console.log('hi');" in str(dup["code"]), dup)
    check("اللغة اتنسخت", str(dup["language"]) == "javascript", dup)

    # ملف النسخة كمان بيتنزل
    path3, info3 = plus.project_file(A, "لعبة٤")
    check("النسخة بتنزل", path3 is not None and Path(path3).exists(), info3)

    # الحد الأقصى
    for i in range(27):
        plus._exec("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)",
                   (A, "ز%d" % i, "python", ""))
    ok, msg = plus.project_dup(A, "لعبة٣", "زيادة")
    check("الحد الأقصى", ok is False and "٣٠" in msg, msg)

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه projectfile", "/projectfile" in h, "")
    check("الدليل فيه projectdup", "/projectdup" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملف-المشروع ونسخه ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
