#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confgoal (هدف الثقة) + سطر الثقة في تقرير الأهل."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cg-")
os.environ["DB_PATH"] = str(Path(TMP) / "cg.db")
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
    uid = 6301
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    check("الهدف الافتراضي 3", plus.conf_goal_get(uid) == 3, plus.conf_goal_get(uid))

    t = plus.conf_goal_text(uid)
    check("نص الهدف", "هدف الثقة الأسبوعي" in t and "خلّصت <b>0</b>" in t, t[:300])

    ok, msg = plus.set_conf_goal(uid, 2)
    check("اتحدد هدف", ok and plus.conf_goal_get(uid) == 2, msg)
    ok2, msg2 = plus.set_conf_goal(uid, 99)
    check("هدف غلط اترفض", not ok2, msg2)
    ok3, msg3 = plus.set_conf_goal(uid, "abc")
    check("نص اترفض", not ok3, msg3)

    plus.set_lesson_conf(uid, 1, 1, 1)
    plus.set_lesson_conf(uid, 1, 2, 2)
    stats = plus.conf_goal_stats(uid)
    check("لسه محتاج شغل", len(stats["still"]) == 2 and not stats["improved"], stats)

    plus.set_lesson_conf(uid, 1, 1, 4)
    stats = plus.conf_goal_stats(uid)
    check("واحد اتحسن", len(stats["improved"]) == 1 and len(stats["still"]) == 1, stats)
    t = plus.conf_goal_text(uid)
    check("النسبة 50%", "(50%)" in t, t[:300])
    check("فيه لسه محتاج", "لسه محتاج شغل" in t, t[:400])

    plus.set_lesson_conf(uid, 1, 2, 3)
    t = plus.conf_goal_text(uid)
    check("خلص الهدف", "خلّصت هدفك" in t, t[:400])

    rep = plus.parent_report_text(uid)
    check("التقرير فيه الثقة", "ثقته في دروسه" in rep, rep[:800])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف الثقة والتقرير ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
