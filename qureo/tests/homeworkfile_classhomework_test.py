#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /homeworkfile (ورقة واجباتي) + /classhomework (مين ورا) — كوريو.

    python tests/homeworkfile_classhomework_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-hwf-")
os.environ["DB_PATH"] = str(Path(TMP) / "hwf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 230501
B = 230502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "يوسف"), (B, "مريم")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- ١) مفيش واجبات
    path, info = plus.homework_file(A)
    check("مفيش واجب: مفيش ملف", path is None, info)
    check("رسالة واضحة", "مفيش واجب" in info, info)
    txt = plus.class_homework_text()
    check("لوحة الفصل: مفيش واجبات", "مفيش واجبات مفتوحة" in txt, txt[:200])

    # ---------- ٢) واجب على مستوى ٣ من درس ١ لـ ٥
    a1, msg = plus.create_assignment(3, 1, 5, note="ركّز على الأساسيات")
    check("الواجب اتكريت", a1 is not None, msg)

    path, info = plus.homework_file(A)
    check("الملف اتجهّز", bool(path), info)
    check("اسم الملف", info == "homework.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه عنوان الورقة", "ورقة واجباتي" in body, body[:200])
    check("فيه نطاق الدروس", "دروس 1→5" in body, body[:400])
    check("فيه الملاحظة", "ركّز على الأساسيات" in body, body[:400])
    check("فيه ٥ أسطر دروس", body.count(")") >= 5, body)
    check("مفيش تأشيرة خلص", "[x]" not in body, body)

    # ---------- ٣) طالب خلّص درسين → يتأشّروا
    db.mark_lesson(A, 3, 1)
    db.mark_lesson(A, 3, 2)
    path, info = plus.homework_file(A)
    body = Path(path).read_text(encoding="utf-8")
    check("اتأشّر درسين", body.count("[x]") == 2, body)
    done, total = plus.assignment_progress(A, plus.list_assignments()[0])
    check("التقدم ٢/٥", (done, total) == (2, 5), (done, total))

    # ---------- ٤) لوحة الفصل: مين ورا
    txt = plus.class_homework_text()
    check("اللوحة فيها رقم الواجب", "1)" in txt, txt[:400])
    check("اللوحة فيها مستوى ٣", "مستوى 3" in txt, txt[:400])
    check("اللوحة فيها يوسف ورا", "يوسف — 2/5" in txt, txt[:600])
    check("اللوحة فيها مريم ٠/٥", "مريم — 0/5" in txt, txt[:600])
    check("اللوحة فيها عدد اللي خلّصوا", "خلّصه <b>0</b> من 2" in txt, txt[:400])
    check("اللوحة فيها عدد المتأخرين", "متأخرين" in txt, txt[-300:])

    # ---------- ٥) طالب خلّص الواجب كله
    for i in range(3, 6):
        db.mark_lesson(A, 3, i)
    txt = plus.class_homework_text()
    check("يوسف خرج من المتأخرين", "يوسف — " not in txt, txt[:600])
    check("عدد اللي خلّصوا ١", "خلّصه <b>1</b> من 2" in txt, txt[:400])
    check("مريم لسه ورا", "مريم — 5/5" not in txt and "مريم" in txt, txt[:600])

    data = plus.class_homework()
    check("بيانات: واجب واحد", len(data["assignments"]) == 1, data["assignments"])
    check("بيانات: طالبين", len(data["students"]) == 2, data["students"])
    check("بيانات: يوسف خلّص", data["students"][0]["cells"][0]["ok"] is True,
          data["students"][0])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
