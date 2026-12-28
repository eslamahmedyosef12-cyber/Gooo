#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ثقة الطالب في الدروس (/rate + /confidence + /confboard)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-conf-")
os.environ["DB_PATH"] = str(Path(TMP) / "conf.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "900001"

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
    uid = 5001
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    check("فاضي في الأول", "لسه ما قيّمتش" in plus.conf_text(uid), plus.conf_text(uid)[:200])

    ok, msg = plus.set_lesson_conf(uid, 1, 1, 5)
    check("سجل تقييم", ok, msg)
    ok2, msg2 = plus.set_lesson_conf(uid, 1, 1, 1)
    check("غيّر التقييم", ok2 and plus.conf_rows(uid)[0]["score"] == 1, msg2)

    ok3, msg3 = plus.set_lesson_conf(uid, 1, 1, 9)
    check("درجة غلط اترفضت", not ok3, msg3)
    ok4, msg4 = plus.set_lesson_conf(uid, 99, 99, 3)
    check("درس مش موجود اترفض", not ok4, msg4)

    plus.set_lesson_conf(uid, 1, 2, 4)
    rows = plus.conf_rows(uid)
    check("ترتيب من الأقل", rows[0]["score"] == 1 and len(rows) == 2, rows)

    t = plus.conf_text(uid)
    check("فيه عدد", "قيّمت <b>2</b>" in t, t[:300])
    check("فيه درس محتاج مراجعة", "محتاجة مراجعة" in t, t[:300])
    check("فيه أمر المراجعة", "/lessonrecap 1 1" in t, t[:400])

    plus.set_lesson_conf(uid, 1, 1, 5)
    t = plus.conf_text(uid)
    check("مفيش ضعيف بعد التحسين", "مفيش درس ثقتك فيه ضعيفة" in t, t[:400])

    b = plus.class_conf_text()
    check("لوحة الفصل فيها بيانات", "ثقة الفصل" in b and "من <b>1</b> طالب" in b, b[:300])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الثقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
