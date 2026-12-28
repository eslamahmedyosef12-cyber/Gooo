#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: اسم الشهادة /certname (كوريو).

    python tests/certname_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cnm-")
os.environ["DB_PATH"] = str(Path(TMP) / "cnm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399901
B = 399902


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def name_of(uid):
    reg = db.get_registration(uid)
    return str(reg["name"] or "") if reg else ""


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "منى٤٦", "أولى ثانوي", "معهد", "01000000039")
    db.touch_student(A, "منى٤٦", "منى٤٦")
    db.register_user(B, "سلمى٤٧", "تانية ثانوي", "معهد", "01000000040")
    db.touch_student(B, "سلمى٤٧", "سلمى٤٧")

    ok, msg = plus.set_cert_name(A, "أح")
    check("قصير أوي", ok is False and "٣ حروف" in msg, msg)
    ok, msg = plus.set_cert_name(A, "ا" * 50)
    check("طويل أوي", ok is False and "طويل" in msg, msg)
    ok, msg = plus.set_cert_name(A, "منى٤٦")
    check("نفس الاسم", ok is False and "بالفعل" in msg, msg)

    ok, msg = plus.set_cert_name(A, "  منى   محمود  ")
    check("اتغير", ok is True and "منى محمود" in msg, msg)
    check("الاسم في الداتا", name_of(A) == "منى محمود", name_of(A))
    check("بيوري القديم", "منى٤٦" in msg, msg)

    # مش بيأثر على حد تاني
    check("التانية زي ما هي", name_of(B) == "سلمى٤٧", name_of(B))

    # الشهادة بتستخدم الاسم الجديد
    res = plus.cert_get(A, "")
    check("شهادة بدون كود", res.get("image") is None, res)

    # مستخدم مش مسجل
    ok, msg = plus.set_cert_name(999999, "اسم جديد")
    check("مش مسجل", ok is False and "مفيش تسجيل" in msg, msg)

    h = plus.help_lines()
    check("الدليل فيه certname", "/certname" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات اسم-الشهادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
