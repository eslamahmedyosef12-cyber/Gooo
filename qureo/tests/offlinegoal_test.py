#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: هدف المذاكرة برّه البوت + مسح آخر تسجيل + ظهورها في /week (كوريو).

    python tests/offlinegoal_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-og-")
os.environ["DB_PATH"] = str(Path(TMP) / "og.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400201
B = 400202


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "نور٥٠", "أولى ثانوي", "معهد", "01000000061")
    db.touch_student(A, "نور٥٠", "نور٥٠")
    db.register_user(B, "هاني٥٠", "أولى ثانوي", "معهد", "01000000062")

    # مفيش هدف
    check("مفيش هدف", plus.offline_goal(A) == 0, plus.offline_goal(A))
    check("مفيش سطر", plus.offline_goal_line(A) == "", plus.offline_goal_line(A))

    ok, msg = plus.set_offline_goal(A, 300)
    check("الهدف اتحدد", ok and plus.offline_goal(A) == 300, msg)
    check("هدف حد تاني لسه صفر", plus.offline_goal(B) == 0)

    ok, msg = plus.set_offline_goal(A, "س")
    check("حروف مرفوضة", ok is False, msg)
    check("سالب مرفوض", plus.set_offline_goal(A, -5)[0] is False)
    check("كبير مرفوض", plus.set_offline_goal(A, 9000)[0] is False)

    # تقدم الهدف
    plus.offline_add(A, 3, 60)
    plus.offline_add(A, 4, 30)
    line = plus.offline_goal_line(A)
    check("سطر الهدف فيه نسبة", "30%" in line, line)
    check("سطر الهدف فيه الأرقام", "90" in line and "300" in line, line)

    txt = plus.offline_stats_text(A)
    check("الهدف جوه الإحصائيات", "هدف الأسبوع" in txt, txt[:500])

    # تحقيق الهدف
    plus.offline_add(A, 5, 240)
    line = plus.offline_goal_line(A)
    check("الهدف اتحقق", "✅" in line and "110%" in line, line)

    # تقرير الأسبوع فيه سطر برّه البوت
    wk = plus.week_text(A)
    check("الأسبوع فيه سطر برّه البوت", "برّه البوت" in wk, wk[:600])
    wk_b = plus.week_text(B)
    check("حد تاني مفيش سطر", "برّه البوت" not in wk_b, wk_b[:400])

    # مسح آخر تسجيل
    before = plus.offline_stats(A)["total"]
    ok, msg = plus.offline_del_last(A)
    after = plus.offline_stats(A)["total"]
    check("اتمسح", ok and after == before - 240, (msg, before, after))
    check("الرسالة فيها اللي اتمسح", "240" in msg, msg)

    ok, msg = plus.offline_del_last(B)
    check("مفيش حاجة تمسح", ok is False and "مفيش تسجيلات" in msg, msg)

    # الهدف صفر يلغيه
    ok, msg = plus.set_offline_goal(A, 0)
    check("اتلغى", ok and plus.offline_goal(A) == 0, msg)
    check("السطر اختفى", plus.offline_goal_line(A) == "", plus.offline_goal_line(A))

    h = plus.help_lines()
    check("الدليل فيه offlinegoal", "/offlinegoal" in h)
    check("الدليل فيه offlinedel", "/offlinedel" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف-برّه-البوت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
