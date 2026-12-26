#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تحدي الفصل /classquest + هل هتلحق الواجب /homeworkpace (كوريو).

    python tests/classquest_homeworkpace_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cq2-")
os.environ["DB_PATH"] = str(Path(TMP) / "cq2.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 212001
B = 212002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين٢"), (B, "عمر٢")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- تحدي الفصل
    ok, msg = plus.set_class_quest("abc")
    check("نص مرفوض", ok is False, msg)
    ok, msg = plus.set_class_quest("9999")
    check("رقم كبير مرفوض", ok is False, msg)
    ok, msg = plus.set_class_quest("20")
    check("هدف ٢٠ اتظبط", ok is True and plus.class_quest_goal() == 20, msg)

    txt = plus.class_quest_text(A)
    check("النص فيه الهدف", "20" in txt, txt[:300])
    check("النص فيه نصيبك", "نصيبك" in txt or "ما ساهمتش" in txt, txt[:500])

    now_ts = td.isoformat() + " 12:00:00"
    for i in range(3):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (A, "daily_answer", "lv1:ok", now_ts))
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (A, "daily_answer", "lv1:no", now_ts))
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (B, "srs_answer", "ok", now_ts))

    p = plus.class_quest_progress()
    check("٤ صح للفصل", p["total"] == 4, p["total"])
    check("طالبين مشاركين", p["players"] == 2, p["players"])
    check("نصيب A ٣", p["per"].get(A) == 3, p["per"])

    txt = plus.class_quest_text(A)
    check("النص فيه نصيبك ٣", "3" in txt, txt[:500])
    check("النص فيه فاضل", "فاضل" in txt, txt[:400])

    ok, msg = plus.set_class_quest("0")
    check("إلغاء التحدي", ok is True and plus.class_quest_goal() == 0, msg)

    # ---------- هل هتلحق الواجب
    txt = plus.homework_pace_text(A)
    check("من غير واجبات", "مفيش واجبات فيها شغل" in txt, txt[:250])

    aid, _m = plus.create_assignment(1, 1, 4, due=(td + dt.timedelta(days=2)).isoformat())
    check("الواجب اتكريت", bool(aid), aid)

    rows = plus.homework_pace(A)
    check("واجب واحد", len(rows) == 1, rows)
    check("فاضل ٤ دروس", rows[0]["left"] == 4, rows[0])
    check("فاضل يومين", rows[0]["days"] == 2, rows[0]["days"])
    check("محتاج ٢ في اليوم", abs(rows[0]["need"] - 2.0) < 1e-9, rows[0]["need"])

    txt = plus.homework_pace_text(A)
    check("النص فيه الواجب", "واجب #" in txt, txt[:400])
    check("النص فيه محتاج", "محتاج" in txt, txt[:500])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تحدي الفصل ووتيرة الواجب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
