#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كل مشاريعك في ملف /projectsfile (كوريو).

    python tests/projectsfile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pj-")
os.environ["DB_PATH"] = str(Path(TMP) / "pj.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399401


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "هبة٤٠", "أولى ثانوي", "معهد", "01000000033")
    db.touch_student(A, "هبة٤٠", "هبة٤٠")

    path, info = plus.projects_file(A)
    check("مفيش مشاريع", path is None and "مفيش مشاريع" in info, info)

    plus.project_create(A, "لعبة", "javascript")
    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?",
               ("console.log(1);\nconsole.log(2);", A, "لعبة"))
    plus.project_create(A, "حاسبة", "python")
    plus._exec("UPDATE projects SET code=? WHERE user_id=? AND name=?", ("print('x')", A, "حاسبة"))
    plus.project_create(A, "فاضي", "html")

    path, info = plus.projects_file(A)
    check("اتعمل ملف", path is not None and Path(path).exists(), (path, info))
    check("الاسم فيه العدد", info == "my_projects_3.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العدد", "3 مشروع" in body, body[:200])
    check("فيه لعبة", "### لعبة (javascript)" in body, body[:400])
    check("فيه الكود", "console.log(1);" in body, body[:500])
    check("فيه حاسبة", "### حاسبة (python)" in body, body[:600])
    check("فيه الفاضي", "(فاضي)" in body, body[:800])
    check("فيه السطور", "2 سطر" in body, body[:400])

    # مشروع فاضي كله
    plus._exec("UPDATE projects SET code='' WHERE user_id=?", (A,))
    path2, info2 = plus.projects_file(A)
    body2 = Path(path2).read_text(encoding="utf-8")
    check("كلهم فاضيين", body2.count("(فاضي)") == 3, body2[:400])

    h = plus.help_lines()
    check("الدليل فيه projectsfile", "/projectsfile" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كل-المشاريع-في-ملف ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
