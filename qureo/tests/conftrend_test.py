#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /conftrend (اتجاه الثقة) و /confmiss (ثقة ضعيفة + أخطاء)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ct-")
os.environ["DB_PATH"] = str(Path(TMP) / "ct.db")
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
    uid = 6201
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    t = plus.conf_trend_text(uid)
    check("اتجاه فاضي", "مفيش تاريخ تقييمات" in t, t[:200])

    plus.set_lesson_conf(uid, 1, 1, 1)
    plus.set_lesson_conf(uid, 1, 2, 2)
    hist = plus.conf_hist(uid)
    check("التاريخ بيتسجل", len(hist) == 2, hist)

    # نضيف تقييمات أقدم (٣ أسابيع) عشان الاتجاه
    old_day = (plus.today() - dt.timedelta(days=21)).isoformat()
    hist.append({"d": old_day, "lv": 1, "ls": 1, "s": 5})
    plus.meta_set(plus.CONF_H_PREFIX % uid, __import__("json").dumps(hist, ensure_ascii=False))

    t = plus.conf_trend_text(uid)
    check("فيه الأسبوع ده", "الأسبوع ده" in t, t[:400])
    check("فيه قبل ٣ أسابيع", "قبل" in t, t[:400])
    check("فيه النزول", "↓" in t, t[:400])
    check("فيه تلميح confplan", "/confplan" in t, t[:400])

    # confmiss
    t = plus.conf_miss_text(uid)
    check("فيه المستوى", "مستوى 1" in t, t[:400])
    check("فيه الدروس", "درس 1" in t, t[:400])

    for _ in range(3):
        plus.db.record_answer(uid, 1, 0, False, "س")
    try:
        plus._exec("INSERT INTO mistakes(user_id, level, qidx, mastered, created) "
                   "VALUES(?,?,?,?,?)", (uid, 1, 0, 0, plus.today()))
    except Exception:  # noqa: BLE001
        pass
    t = plus.conf_miss_text(uid)
    check("فيه الأخطاء", "غلطة" in t or "أخطاء" in t, t[:500])

    t = plus.conf_miss_text(6202)
    check("مفيش تقييمات", "مفيش دروس ثقتك فيهم ضعيفة" in t, t[:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات اتجاه الثقة والأولوية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
