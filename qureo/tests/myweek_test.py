#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: حصيلة أسبوعك /myweek (كوريو).

    python tests/myweek_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mw-")
os.environ["DB_PATH"] = str(Path(TMP) / "mw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "نهى٣٧", "أولى ثانوي", "معهد", "01000000030")
    db.touch_student(A, "نهى٣٧", "نهى٣٧")

    today = plus.today()

    # ---------- أسبوع فاضي
    d = plus.my_week(A)
    check("صفر أيام", d["active_days"] == 0, d)
    txt = plus.my_week_text(A)
    check("رسالة فاضية", "مفيش نشاط مسجل" in txt, txt[:200])

    # ---------- نشاط
    plus.note_event(A, "mock_start", "10")
    plus.note_event(A, "project_new", "لعبة")
    plus._exec("INSERT INTO px_mock(user_id, picked, answers, started, deadline, state, "
               "score, total) VALUES(?,?,?,?,?,?,?,?)",
               (A, json.dumps([[1, 0]]), "{}", today.isoformat() + "T10:00:00",
                today.isoformat() + "T10:10:00", "done", 7, 10))
    plus._exec("INSERT INTO px_mock(user_id, picked, answers, started, deadline, state, "
               "score, total) VALUES(?,?,?,?,?,?,?,?)",
               (A, json.dumps([[1, 0]]), "{}", today.isoformat() + "T11:00:00",
                today.isoformat() + "T11:10:00", "done", 9, 10))
    plus._exec("INSERT INTO px_certs(user_id, kind, ref, code) VALUES(?,?,?,?)",
               (A, "level", "1", "QR-1-MYWEE"))
    plus._exec("INSERT INTO px_srs(user_id, level, qidx, due, last) VALUES(?,?,?,?,?)",
               (A, 1, 0, today.isoformat(), today.isoformat()))

    d = plus.my_week(A)
    check("مشروع مسجل", d["events"].get("project_new") == 1, d["events"])
    check("محاكيتين", d["mocks"] == 2, d)
    check("متوسط ٨٠", d["mock_avg"] == 80, d)
    check("أحسن ٩٠", d["mock_best"] == 90, d)
    check("بطاقة", d["cards"] == 1, d)
    check("شهادة", d["certs"] == 1, d)
    check("يوم نشاط", d["active_days"] >= 1, d)

    txt = plus.my_week_text(A)
    check("عنوان", "حصيلة أسبوعك" in txt, txt[:150])
    check("فيه الأيام", "أيام نشاط" in txt, txt[:300])
    check("فيه المحاكاة", "محاكاة: <b>2</b>" in txt, txt[:400])
    check("فيه المتوسط", "80%" in txt, txt[:400])
    check("فيه البطاقات", "بطاقات راجعتها" in txt, txt[:500])
    check("فيه الشهادات", "شهادات جديدة" in txt, txt[:500])
    check("فيه المشاريع", "مشاريع جديدة" in txt, txt[:600])
    check("فيه نصيحة", ("استمرارك" in txt or "لو زوّدت" in txt or "خفيف" in txt), txt[-300:])

    # ---------- النشاط القديم مش بيتحسب
    old = (today - plus.dt.timedelta(days=20)).isoformat()
    plus._exec("INSERT INTO px_events(user_id, kind, data, ts) VALUES(?,?,?,?)",
               (A, "mock_start", "x", old + "T10:00:00"))
    d = plus.my_week(A)
    check("القديم مستبعد", d["events"].get("mock_start") == 1, d["events"])
    d30 = plus.my_week(A, 30)
    check("٣٠ يوم بيجيب القديم", d30["events"].get("mock_start") == 2, d30["events"])

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه myweek", "/myweek" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حصيلة الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
