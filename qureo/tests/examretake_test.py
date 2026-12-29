#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examretake و /parentfile في كوريو."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-er-")
os.environ["DB_PATH"] = str(Path(TMP) / "er.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 7701
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    ok, msg = plus.exam_retake(uid)
    check("من غير نتيجة بيقول سجّل", not ok and "/realexam" in msg, msg[:120])

    plus.real_exam_add(uid, 2, 15, 20)
    ok, msg = plus.exam_retake(uid)
    check("نجاح = مفيش إعادة", ok and "مفيش مستوى محتاج إعادة" in msg, msg[:160])

    plus.real_exam_add(uid, 3, 9, 20)
    ok, msg = plus.exam_retake(uid)
    check("المستوى الرسبان ظهر", ok and "مستوى 3" in msg, msg[:200])
    check("بيقول النسبة", "45%" in msg, msg[:200])
    check("بيدل على التسخين", "/examwarm 3" in msg, msg[:300])
    check("بيدل على تحديد موعد", "/examdate 3" in msg, msg[:300])

    plus.set_level_exam(uid, 3, "2027-02-10")
    ok, msg = plus.exam_retake(uid)
    check("بيشوف موعد الإعادة", "موعد الإعادة" in msg, msg[:300])

    ok, msg = plus.exam_retake(uid, 2)
    check("مستوى ناجح مرفوض", not ok, msg[:120])

    path, info = plus.parent_report_file(uid)
    check("الملف اتعمل", bool(path) and os.path.exists(path), info)
    check("اسم الملف صح", info == "parent_week.txt", info)
    if path:
        body = Path(path).read_text(encoding="utf-8")
        check("فيه عنوان التقرير", "تقرير الأسبوع" in body, body[:100])
        check("مش فاضي", len(body) > 60, len(body))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات إعادة الامتحان وتقرير الأهل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
