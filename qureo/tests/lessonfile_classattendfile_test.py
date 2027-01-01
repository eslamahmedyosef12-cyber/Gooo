#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /lessonfile (ورقة درس) + /classattendfile (كشف حضور الفصل) — كوريو.

    python tests/lessonfile_classattendfile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lcf-")
os.environ["DB_PATH"] = str(Path(TMP) / "lcf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371201
U2 = 371202


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (U2, "سارة")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "01000000001")
        db.touch_student(uid, name, name)
    t = plus.today()

    # ---------- ١) ورقة درس: أرقام غلط
    path, info = plus.lesson_sheet_file(U, "كلام", "1")
    check("درس: أرقام غلط مرفوضة", path is None, info)
    check("درس: الرسالة بتوضح الشكل", "/lessonfile" in info, info)
    path, info = plus.lesson_sheet_file(U, "1", "999")
    check("درس: رقم درس كبير مرفوض", path is None, info)

    # ---------- ٢) ورقة درس: درس موجود
    title, pts = plus.lesson_points(1, 1)
    check("الدرس ١-١ ليه عنوان", bool(title), (title, pts[:2]))
    db.mark_lesson(U, 1, 1)
    ok, msg = plus.set_lesson_note(U, 1, 1, "راجع المثال التاني")
    check("الملاحظة اتسجلت", ok is True, msg)
    path, info = plus.lesson_sheet_file(U, "1", "1")
    check("ورقة الدرس اتجهّزت", bool(path), info)
    check("اسم الملف", info == "lesson-1-1.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "ورقة درس" in body, body[:200])
    check("فيه اسم الدرس", str(title)[:12] in body, body[:300])
    check("فيه الحالة", "فتحته قبل كده" in body, body[:400])
    check("فيه قسم الملاحظات", "ملاحظاتك:" in body, body[:600])
    check("فيه ملاحظتك", "راجع المثال التاني" in body, body[:700])

    # ---------- ٣) ورقة درس: من غير ملاحظات
    path, info = plus.lesson_sheet_file(U2, "1", "2")
    body = Path(path).read_text(encoding="utf-8")
    check("من غير ملاحظات: رسالة", "مفيش ملاحظات" in body, body[:700])
    check("من غير ملاحظات: لسه ما فتحتهوش", "لسه ما فتحتهوش" in body, body[:400])

    # ---------- ٤) كشف حضور الفصل: مفيش حصص
    path, info = plus.class_attend_file()
    check("حضور الفصل: مفيش حصص", path is None, info)
    check("حضور الفصل: توجيه", "/attend" in info, info)

    # ---------- ٥) كشف حضور الفصل: بيانات
    plus._ensure_attend()
    for i, uid in enumerate((U, U2)):
        sess = "%s 10:00:00.000" % t.isoformat()
        plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   (sess, uid, sess[:19]))
    s2 = "%s 17:00:00.000" % t.isoformat()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)", (s2, U2, s2[:19]))
    path, info = plus.class_attend_file()
    check("حضور الفصل اتجهّز", bool(path), info)
    check("اسم الملف", info == "class-attend.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "كشف حضور الفصل" in body, body[:200])
    check("فيه عدد الحصص", "عدد الحصص المسجلة: 2" in body, body[:300])
    check("فيه يوسف", "يوسف" in body, body[:400])
    check("فيه سارة", "سارة" in body, body[:500])
    check("فيه نسبة 100%", "(100%)" in body, body[:500])
    check("فيه نسبة 50%", "(50%)" in body, body[:600])
    check("فيه أقل من 70", "أقل من 70%: 1 طالب" in body, body[-300:])

    # ---------- ٦) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر lessonfile متسجل", plus.cmd_lessonfile in cbs, "")
    check("أمر classattendfile متسجل", plus.cmd_classattendfile in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
