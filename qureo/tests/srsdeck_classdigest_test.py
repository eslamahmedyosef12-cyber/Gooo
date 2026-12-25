#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نضج بطاقاتك /srsdeck + ملخص الفصل /classdigest (كوريو).

    python tests/srsdeck_classdigest_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sd-")
os.environ["DB_PATH"] = str(Path(TMP) / "sd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210901
B = 210902


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "جميلة"), (B, "محمود")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- نضج البطاقات
    check("من غير بطاقات", "مفيش بطاقات مراجعة" in plus.srs_deck_text(A),
          plus.srs_deck_text(A)[:200])

    cards = [(1, 1, 0, 0), (1, 2, 1, 3), (1, 3, 2, 10), (2, 1, 3, 25), (2, 2, 4, 40)]
    for lv, qi, reps, iv in cards:
        plus._exec("INSERT INTO px_srs(user_id,level,qidx,reps,interval_days,due) "
                   "VALUES(?,?,?,?,?,?)", (A, lv, qi, reps, iv, td.isoformat()))

    d = plus.srs_deck(A)
    check("٥ بطاقات", d["total"] == 5, d["total"])
    check("جديدة واحدة", len(d["new"]) == 1, d["new"])
    check("بتتعلم اتنين", len(d["young"]) == 2, d["young"])
    check("متقنة اتنين", len(d["mature"]) == 2, d["mature"])
    check("نسبة الإتقان ٤٠٪", d["pct_mature"] == 40, d["pct_mature"])

    lv = plus.srs_deck_levels(A)
    check("مستويين", len(lv) == 2, lv)
    check("مستوى ٢ فيه متقنتين", [r for r in lv if r["level"] == 2][0]["mature"] == 2, lv)

    txt = plus.srs_deck_text(A)
    check("النص فيه الإجمالي", "5" in txt, txt[:300])
    check("النص فيه نسبة الإتقان", "نسبة الإتقان" in txt, txt[:400])
    check("النص فيه أقوى مستوى", "أقوى مستوى" in txt, txt[:500])

    # ---------- ملخص الفصل
    d = plus.class_digest(7)
    check("طلاب مسجلين ٢", d["total"] == 2, d)
    check("جدد ٢", d["new"] == 2, d)
    check("مفيش إجابات لسه", d["answers"] == 0, d["answers"])
    check("دقة صفر", d["acc"] == 0, d["acc"])

    now_ts = td.isoformat() + " 12:00:00"
    for kind, data in (("daily_answer", "lv1:ok"), ("daily_answer", "lv1:no"),
                       ("srs_answer", "ok"), ("drill_answer", "1")):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (A, kind, data, now_ts))

    d = plus.class_digest(7)
    check("٤ إجابات", d["answers"] == 4, d["answers"])
    check("٣ صح", d["right"] == 3, d["right"])
    check("دقة ٧٥٪", d["acc"] == 75, d["acc"])
    check("طالب نشط واحد", d["active"] == 1, d["active"])

    plus.set_exam_date(A, (td + dt.timedelta(days=3)).isoformat())
    plus.set_exam_date(B, (td + dt.timedelta(days=40)).isoformat())
    d = plus.class_digest(7)
    check("امتحان واحد خلال الأسبوع", d["exams"] == 1, d["exams"])

    txt = plus.class_digest_text(7)
    check("النص فيه الملخص", "ملخص الفصل" in txt, txt[:300])
    check("النص فيه الدقة", "دقة الفصل" in txt, txt[:400])
    check("النص فيه الامتحانات", "امتحانات جاية" in txt, txt[:600])
    check("النص فيه نسبة النشاط", "نسبة النشاط" in txt, txt[:700])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات نضج البطاقات وملخص الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
