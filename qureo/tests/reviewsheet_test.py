#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة مراجعة البطاقات /reviewsheet + نومك حسب يوم الأسبوع /sleepbest (كوريو).

    python tests/reviewsheet_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rs-")
os.environ["DB_PATH"] = str(Path(TMP) / "rs.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400801
B = 400802


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_card(uid, lv, qidx, due=None):
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
               "reps,lapses,due) VALUES(?,?,?,2.5,1,1,0,?)",
               (int(uid), int(lv), int(qidx), due or plus.today().isoformat()))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "مصطفى٥٦", "أولى ثانوي", "معهد", "01000000121")
    db.touch_student(A, "مصطفى٥٦", "مصطفى٥٦")
    db.register_user(B, "أمجد٥٦", "أولى ثانوي", "معهد", "01000000122")

    # ورقة المراجعة
    path, info = plus.review_sheet_file(A)
    check("مفيش بطاقات", path is None and "مفيش بطاقات" in info, info)

    # نجيب سؤال موجود فعلًا
    pool = plus.mcq_pool(3)
    check("فيه أسئلة", len(pool) > 0, len(pool))
    lv0, q0 = pool[0]
    lv1, q1 = pool[1]
    add_card(A, lv0, q0)
    add_card(A, lv1, q1)
    add_card(A, lv0, q0, due=(plus.today() + dt.timedelta(days=5)).isoformat())

    path, info = plus.review_sheet_file(A)
    check("الملف اتجهز", bool(path) and info == "review_sheet.txt", (path, info))
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "ورقة مراجعة البطاقات" in body, body[:200])
    check("بطاقة واحدة مستحقة", "بطاقات مستحقة: 1" in body, body[:300])
    check("فيه مفتاح الإجابة", "مفتاح الإجابة" in body, body[-300:])
    q = plus.q_of(lv1, q1) or {}
    check("فيه نص السؤال", str(q.get("q"))[:20] in body, body[:600])
    check("فيه الاختيارات", str((q.get("options") or [""])[0])[:10] in body, body[:800])

    # حد مش عنده بطاقات
    p2, i2 = plus.review_sheet_file(B)
    check("حد تاني فاضي", p2 is None, i2)

    # نوم حسب يوم الأسبوع
    rows = plus.sleep_by_weekday(A)
    check("٧ أيام", len(rows) == 7, len(rows))
    check("كله فاضي", all(r["n"] == 0 for r in rows), rows)
    t = plus.sleep_by_weekday_text(A)
    check("نص فاضي", "مسجلتش نومك" in t, t[:150])

    today_d = plus.today()
    plus.sleep_add(A, 5, day=(today_d - dt.timedelta(days=7)).isoformat())
    plus.sleep_add(A, 8, day=(today_d - dt.timedelta(days=6)).isoformat())
    plus.sleep_add(A, 9, day=(today_d - dt.timedelta(days=1)).isoformat())

    rows = plus.sleep_by_weekday(A)
    check("٣ أيام مسجلة", len([r for r in rows if r["n"]]) == 3, rows)
    t = plus.sleep_by_weekday_text(A)
    check("فيه أقل ليلة", "أقل ليلة" in t, t[:600])
    check("فيه اسم يوم", any(v in t for v in plus.WEEKDAY_AR.values()), t[:400])

    h = plus.help_lines()
    check("الدليل فيه reviewsheet", "/reviewsheet" in h)
    check("الدليل فيه sleepbest", "/sleepbest" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ورقة-المراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
