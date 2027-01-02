#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /exampredict (توقع نتيجتك) + /mistaketime (ساعات غلطاتك) — كوريو.

    python tests/exampredict_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-xp-")
os.environ["DB_PATH"] = str(Path(TMP) / "xp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 396611


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000069")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) توقع — مفيش امتحانات
    rows = plus.exam_predict_rows(U)
    check("١ فاضي", rows == [], rows)
    txt = plus.exam_predict_text(U)
    check("١ العنوان", "توقع نتيجتك" in txt, txt[:80])
    check("١ محتاج اتنين", "امتحانين" in txt, txt)

    # ---------- ٢) امتحان واحد مش كفاية
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 1, 10, 20, "2027-01-01 10:00:00"))
    rows = plus.exam_predict_rows(U)
    check("٢ واحد مش كفاية", rows == [], rows)

    # ---------- ٣) تحسن واضح
    plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
               "VALUES (?,?,?,?,?)", (U, 1, 14, 20, "2027-01-02 10:00:00"))
    rows = plus.exam_predict_rows(U)
    check("٣ صف واحد", len(rows) == 1, rows)
    r = rows[0]
    check("٣ المستوى", r["level"] == 1, r)
    check("٣ العدد", r["n"] == 2, r)
    check("٣ الأخير", abs(r["last"] - 70.0) < 0.01, r)
    check("٣ المتوسط", abs(r["avg"] - 60.0) < 0.01, r)
    check("٣ الميل موجب", r["slope"] > 0, r)
    check("٣ التوقع أعلى", r["next"] > 70.0, r)
    check("٣ التوقع معقول", r["next"] <= 100.0, r)
    txt = plus.exam_predict_text(U)
    check("٣ النص", "مستوى" in txt and "توقع الجاي" in txt, txt)

    # ---------- ٤) مستوى نازل تحت النص
    for i, (sc, ts) in enumerate([(18, "2027-01-01 11:00:00"), (8, "2027-01-02 11:00:00")]):
        plus._exec("INSERT OR REPLACE INTO px_realexam(user_id, level, score, total, ts) "
                   "VALUES (?,?,?,?,?)", (U, 2, sc, 20, ts))
    rows = plus.exam_predict_rows(U)
    check("٤ صفين", len(rows) == 2, rows)
    by = {r["level"]: r for r in rows}
    check("٤ الميل سالب", by[2]["slope"] < 0, by[2])
    check("٤ التوقع أقل", by[2]["next"] < 40.0, by[2])
    check("٤ الترتيب", rows[0]["level"] == 2, rows)
    txt = plus.exam_predict_text(U)
    check("٤ التحذير", "تحت النص" in txt, txt)

    # ---------- ٥) ساعات الغلطات — مفيش
    b = plus.mistake_time_rows(U)
    check("٥ فاضي", b["total"] == 0, b)
    txt = plus.mistake_time_text(U)
    check("٥ العنوان", "ساعات غلطاتك" in txt, txt[:80])
    check("٥ مفيش", "مفيش غلطات" in txt, txt)

    # ---------- ٦) ساعات الغلطات بأرقام
    for i in range(3):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
                   "VALUES (?,?,?,?,?,?)", (U, 1, i, 1, 0, "2027-01-02 21:%02d:00" % i))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 5, 1, 0, "2027-01-02 02:10:00"))
    b = plus.mistake_time_rows(U)
    check("٦ الإجمالي", b["total"] == 4, b)
    check("٦ الساعات", b["hours"] == 2, b)
    check("٦ الأكثر", b["rows"][0][0] == 21, b["rows"])
    check("٦ عدد الأكثر", b["rows"][0][1] == 3, b["rows"])
    check("٦ الليل", b["late"] == 1, b)
    txt = plus.mistake_time_text(U)
    check("٦ الساعة", "21:00" in txt, txt)
    check("٦ النسبة", "%" in txt, txt)
    check("٦ تحذير الليل", "نص الليل" in txt, txt)

    # ---------- ٧) الأوامر
    cmds = set()
    for h in plus.command_handlers():
        cmds.update(h.commands)
    check("٧ exampredict", "exampredict" in cmds, "")
    check("٧ mistaketime", "mistaketime" in cmds, "")
    check("٧ القديم", "timefit" in cmds, "")

    print()
    if FAILS:
        print("فشل %d" % len(FAILS))
        return 1
    print("كله تمام ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
