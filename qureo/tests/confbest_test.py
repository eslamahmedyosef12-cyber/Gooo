#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confbest (دروس ثقتك اتحسنت) في كوريو."""
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cb-")
os.environ["DB_PATH"] = str(Path(TMP) / "cb.db")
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
    uid = 6901
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    t = plus.conf_best_text(uid)
    check("فاضي", "لسه مفيش درس اتحسن" in t, t[:200])

    plus.set_lesson_conf(uid, 1, 1, 1)
    plus.set_lesson_conf(uid, 1, 2, 5)
    check("مفيش تحسن لسه", not plus.conf_best_rows(uid), plus.conf_best_rows(uid))

    plus.set_lesson_conf(uid, 1, 1, 4)
    rows = plus.conf_best_rows(uid)
    check("واحد اتحسن", len(rows) == 1 and rows[0]["was"] == 1 and rows[0]["now"] == 4, rows)
    t = plus.conf_best_text(uid)
    check("فيه العدد", "عندك <b>1</b> درس اتحسن" in t, t[:400])
    check("فيه من/لـ", "من <b>1</b>/5 لـ <b>4</b>/5" in t, t[:500])

    # تقييم قديم أكتر من 30 يوم ميتحسبش
    old = (plus.today() - dt.timedelta(days=40)).isoformat()
    hist = plus.conf_hist(uid)
    hist.insert(0, {"d": old, "lv": 2, "ls": 1, "s": 1})
    plus.meta_set(plus.CONF_H_PREFIX % uid, json.dumps(hist, ensure_ascii=False))
    plus.set_lesson_conf(uid, 2, 1, 5)
    rows = plus.conf_best_rows(uid)
    check("القديم مش محسوب", len(rows) == 1, rows)

    # درس نزل مش بيتحسب
    plus.set_lesson_conf(uid, 1, 2, 1)
    rows = plus.conf_best_rows(uid)
    check("النازل مش في النجاحات", all(r["lv"] != 1 or r["ls"] != 2 for r in rows), rows)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النجاحات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
