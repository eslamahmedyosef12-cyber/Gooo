#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: الثقة في الجاهزية + /confclear (كوريو)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cc-")
os.environ["DB_PATH"] = str(Path(TMP) / "cc.db")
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
    uid = 6601
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    base = plus.readiness(uid)
    check("مفيش ثقة في الأول", base["conf_n"] == 0 and base["conf"] == 0, base)
    check("النص مفيهوش ثقة", "ثقتك في دروسك" not in plus.readiness_text(uid),
          plus.readiness_text(uid)[:400])

    plus.set_lesson_conf(uid, 1, 1, 1)
    plus.set_lesson_conf(uid, 1, 2, 5)
    r = plus.readiness(uid)
    check("الثقة اتحسبت", r["conf_n"] == 2 and r["conf"] == 60, r)
    check("النص فيه سطر الثقة", "ثقتك في دروسك" in plus.readiness_text(uid),
          plus.readiness_text(uid)[:500])
    check("الجاهزية رقم", 0 <= r["score"] <= 100, r["score"])

    # مسح محتاج تأكيد
    check("لسه موجود", len(plus.conf_rows(uid)) == 2, plus.conf_rows(uid))

    msg = plus.conf_clear(uid)
    check("اتمسح", "اتمسحت" in msg and not plus.conf_rows(uid), msg)
    check("التاريخ لسه", len(plus.conf_hist(uid)) == 2, plus.conf_hist(uid))
    check("مسح تاني", "مفيش تقييمات" in plus.conf_clear(uid), plus.conf_clear(uid))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الثقة-في-الجاهزية والمسح ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
