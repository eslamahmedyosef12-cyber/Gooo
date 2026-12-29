#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confweek (حصيلة أسبوع الثقة) + تنبيه الثقة في تقرير المشرف."""
import datetime as dt
import io
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cw-")
os.environ["DB_PATH"] = str(Path(TMP) / "cw.db")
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
    uid = 6801
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    t = plus.conf_week_text(uid)
    check("فاضي", "مفيش تقييمات الأسبوع ده" in t, t[:200])

    plus.set_lesson_conf(uid, 1, 1, 1)
    plus.set_lesson_conf(uid, 1, 2, 5)
    t = plus.conf_week_text(uid)
    check("فيه العدد", "قيّمت <b>2</b> مرة" in t, t[:400])
    check("فيه متوسط", "متوسط" in t, t[:400])

    plus.set_lesson_conf(uid, 1, 1, 4)
    plus.set_lesson_conf(uid, 1, 2, 1)
    t = plus.conf_week_text(uid)
    check("فيه اتحسن", "اتحسن" in t, t[:500])
    check("فيه نزل", "نزل" in t, t[:500])
    check("فيه الضعيف", "لسه ضعيف" in t, t[:600])

    # تقييم قديم أكتر من ٧ أيام ميتحسبش
    old = (plus.today() - dt.timedelta(days=9)).isoformat()
    hist = plus.conf_hist(uid)
    hist.append({"d": old, "lv": 2, "ls": 1, "s": 1})
    plus.meta_set(plus.CONF_H_PREFIX % uid, json.dumps(hist, ensure_ascii=False))
    t = plus.conf_week_text(uid)
    check("القديم مش محسوب", "قيّمت <b>4</b> مرة" in t, t[:400])

    # تنبيه المشرف موجود في كود تقرير الأسبوع
    src = io.open(HERE / "plus.py", encoding="utf-8").read()
    check("تقرير المشرف فيه تنبيه الثقة", "conf_alert_text()" in src
          and "_alert" in src, "conf_alert_text" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حصيلة الثقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
