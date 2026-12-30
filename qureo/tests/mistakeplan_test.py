#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mistakeplan + مسح عنصر من الشنطة في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-mp-")
os.environ["DB_PATH"] = str(Path(TMP) / "mp.db")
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
    uid = 8901
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) خطة سد الأخطاء
    txt = plus.mistake_plan_text(uid)
    check("من غير أخطاء بيقول", "/mistakes" in txt, txt[:160])

    with plus.db.connection() as c:
        data = [(2, 1, 4, 40), (2, 2, 3, 20), (3, 1, 2, 5), (3, 2, 1, 1),
                (4, 1, 1, 0)]
        for lv, qi, hits, age in data:
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                      "VALUES(?,?,?,?,?,?)",
                      (uid, lv, qi, hits, 0, (t - dt.timedelta(days=age)).isoformat()))

    plan = plus.mistake_plan(uid, 7)
    check("٧ أيام", len(plan) == 7, len(plan))
    check("كل الأخطاء موزعة", sum(len(d) for d in plan) == 5, plan)
    check("أول يوم فيه الأكتر غلط", plan[0][0]["hits"] == 4, plan[0])

    txt = plus.mistake_plan_text(uid, 7)
    check("النص فيه العدد", "5" in txt, txt[:300])
    check("النص فيه النهاردة", "النهاردة" in txt, txt[:400])
    check("النص فيه أقدم غلطة", "أقدم غلطة" in txt, txt[:600])

    # ---------- 2) مسح عنصر من الشنطة
    items = plus.kit_items(uid)
    before = len(items)
    ok, msg = plus.kit_del(uid, "1")
    check("اتشال", ok and "اتشال" in msg, msg)
    check("العدد قل", len(plus.kit_items(uid)) == before - 1, len(plus.kit_items(uid)))
    bad, _b = plus.kit_del(uid, "99")
    check("رقم غلط مرفوض", not bad)
    bad2, _b2 = plus.kit_del(uid, "abc")
    check("غير رقم مرفوض", not bad2)

    ok3, msg3 = plus.kit_add(uid, "مسطرة")
    check("الإضافة لسه شغالة", ok3 and "مسطرة" in msg3, msg3)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات خطة الأخطاء والشنطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
