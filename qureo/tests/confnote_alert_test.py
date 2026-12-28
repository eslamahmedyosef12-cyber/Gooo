#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confnote (سبب ضعف الثقة) و /confalert (تنبيه المشرف)."""
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cn-")
os.environ["DB_PATH"] = str(Path(TMP) / "cn.db")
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
    uid = 6401
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    t = plus.conf_notes_text(uid)
    check("مفيش أسباب", "لسه ما كتبتش أسباب" in t, t[:200])

    ok, msg = plus.set_conf_lesson_note(uid, 1, 1, "مش فاهم الكسور")
    check("اتسجل", ok, msg)
    ok2, msg2 = plus.set_conf_lesson_note(uid, 99, 99, "سبب")
    check("درس غلط", not ok2, msg2)
    ok3, msg3 = plus.set_conf_lesson_note(uid, 1, 1, "ا")
    check("سبب قصير", not ok3, msg3)

    plus.set_lesson_conf(uid, 1, 1, 1)
    t = plus.conf_notes_text(uid)
    check("السبب ظاهر", "الكسور" in t, t[:400])
    check("فيه الثقة", "ثقة 1/5" in t, t[:400])

    old = (plus.today() - dt.timedelta(days=9)).isoformat()
    hist = plus.conf_hist(uid)
    hist.append({"d": old, "lv": 1, "ls": 2, "s": 5})
    plus.meta_set(plus.CONF_H_PREFIX % uid, json.dumps(hist, ensure_ascii=False))
    t = plus.conf_alert_text()
    check("التنبيه فيه الطالب", "يوسف" in t, t[:400])
    check("فيه النزول", "من" in t and "لـ" in t, t[:400])

    plus.db.register_user(6402, "منى", "أولى ثانوي", "معهد", "01000000001")
    plus.db.touch_student(6402, "منى", "منى")
    t = plus.conf_alert_text()
    check("منى مش في التنبيه", "منى" not in t, t[:400])

    notes = plus._conf_notes(uid)
    check("السبب متخزن", "1:1" in notes, notes)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سبب الثقة والتنبيه ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
