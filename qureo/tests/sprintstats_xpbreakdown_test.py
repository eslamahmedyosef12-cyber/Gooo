#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تاريخ تحدي الستين ثانية /sprintstats + نقاطك جاية منين /xpbreakdown (كوريو).

    python tests/sprintstats_xpbreakdown_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ss-")
os.environ["DB_PATH"] = str(Path(TMP) / "ss.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211601
B = 211602


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def sprint(uid, score, total, started, state="done"):
    plus._exec("INSERT INTO px_sprint(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (uid, "[]", "{}", started, started, state, score, total))


def xp(uid, kind, amount, ts):
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (uid, "xp", "%s:%d" % (kind, amount), ts))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "تسنيم"), (B, "رامي")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- تاريخ التحدي
    check("من غير جلسات", "مفيش جلسات تحدي" in plus.sprint_stats_text(A),
          plus.sprint_stats_text(A)[:200])

    sprint(A, 8, 10, td.isoformat() + " 12:00:00")
    sprint(A, 5, 10, (td - dt.timedelta(days=2)).isoformat() + " 12:00:00")
    sprint(A, 10, 10, (td - dt.timedelta(days=20)).isoformat() + " 12:00:00")
    sprint(A, 0, 10, td.isoformat() + " 13:00:00", state="live")

    d = plus.sprint_stats(A)
    check("٣ جلسات مكتملة", d["sessions"] == 3, d["sessions"])
    check("أحسن ١٠", d["best"] == 10, d["best"])
    check("متوسط ٧٧٪", int(round(d["avg"])) == 77, d["avg"])
    check("٢ في آخر أسبوع", d["week"] == 2, d["week"])
    check("متوسط الأسبوع ٦٥", int(round(d["week_avg"])) == 65, d["week_avg"])

    txt = plus.sprint_stats_text(A)
    check("النص فيه الجلسات", "جلسات" in txt, txt[:300])
    check("النص فيه أحسن نتيجة", "أحسن نتيجة" in txt, txt[:300])
    check("النص فيه آخر ٧ أيام", "آخر ٧ أيام" in txt, txt[:400])
    check("النص فيه آخر ٥", "آخر ٥ جلسات" in txt, txt[:500])

    # ---------- نقاطك جاية منين
    check("من غير نقاط", "مفيش نقاط في الفترة" in plus.xp_breakdown_text(A),
          plus.xp_breakdown_text(A)[:200])

    now_ts = td.isoformat() + " 12:00:00"
    xp(A, "daily", 20, now_ts)
    xp(A, "daily", 15, now_ts)
    xp(A, "mock", 40, now_ts)
    xp(A, "focus", 25, now_ts)
    xp(A, "card", 0, now_ts)
    old = (td - dt.timedelta(days=40)).isoformat() + " 12:00:00"
    xp(A, "mock", 99, old)

    d = plus.xp_breakdown(A, 30)
    check("إجمالي ١٠٠", d["total"] == 100, d["total"])
    check("٤ أنواع", len(d["rows"]) == 4, d["rows"])
    check("الأول المحاكاة ٤٠", d["rows"][0]["k"] == "mock" and d["rows"][0]["xp"] == 40,
          d["rows"][0])
    daily = [r for r in d["rows"] if r["k"] == "daily"][0]
    check("تحدي اليوم ٣٥", daily["xp"] == 35, daily)
    check("النسبة ٤٠٪", d["rows"][0]["pct"] == 40, d["rows"][0])
    check("القديم مش محسوب", all(r["xp"] != 99 for r in d["rows"]), d["rows"])

    txt = plus.xp_breakdown_text(A, 30)
    check("النص فيه الإجمالي", "100" in txt, txt[:300])
    check("النص فيه التسمية", "المحاكاة" in txt, txt[:400])
    check("النص فيه أكتر حاجة", "أكتر حاجة" in txt, txt[:500])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التحدي السريع وتفصيل النقاط ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
