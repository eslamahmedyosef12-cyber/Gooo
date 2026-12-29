#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: شنطة الامتحان في تنبيه الامتحان + /classkit (كوريو)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ck2-")
os.environ["DB_PATH"] = str(Path(TMP) / "ck2.db")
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
    uid = 7201
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    check("مفيش شنطة قبل التنبيه", not plus.class_kit_text().count("⚠") , "")

    # امتحان بكرة
    plus.set_exam_date(uid, (plus.today() + dt.timedelta(days=1)).isoformat())
    alerts = plus.exam_alerts_pending()
    mine = [a for a in alerts if a[0] == uid]
    check("فيه تنبيه", len(mine) == 1, mine)
    if mine:
        check("التنبيه فيه الشنطة", "شنطة الامتحان" in mine[0][2], mine[0][2][:400])
        check("التنبيه فيه العدد", "0</b> من <b>6" in mine[0][2], mine[0][2][:400])

    plus.kit_done(uid, 1)
    plus.meta_set("examalert:%d:%s:1" % (uid, (plus.today() + dt.timedelta(days=1)).isoformat()), "")
    alerts = plus.exam_alerts_pending()
    mine = [a for a in alerts if a[0] == uid]
    check("العدد اتحدث", mine and "1</b> من <b>6" in mine[0][2], mine[0][2][:400] if mine else "")

    # classkit
    t = plus.class_kit_text()
    check("فيه العنوان", "شنطة الامتحان — الفصل" in t, t[:200])
    check("فيه الطالب", "يوسف" in t, t[:400])
    check("فيه العدد", "1/6" in t, t[:400])
    check("فيه العد الكلي", "شنطتهم كاملة" in t, t[:300])

    # امتحان بعيد مايتحسبش
    plus.set_exam_date(uid, (plus.today() + dt.timedelta(days=40)).isoformat())
    t = plus.class_kit_text()
    check("البعيد مش محسوب", "مفيش امتحانات خلال أسبوعين" in t, t[:300])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الشنطة في التنبيهات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
