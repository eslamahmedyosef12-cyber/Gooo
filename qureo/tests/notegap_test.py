#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notegap + /srsforecast في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ng-")
os.environ["DB_PATH"] = str(Path(TMP) / "ng.db")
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
    uid = 8501
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    t = plus.today()

    # ---------- 1) أخطاء بدون ملاحظات
    txt = plus.note_gap_text(uid)
    check("من غير بيانات بيقول", "/mistakes" in txt, txt[:160])

    with plus.db.connection() as c:
        for lv, qi, hits in ((2, 1, 2), (2, 2, 1), (3, 1, 1)):
            c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                      "VALUES(?,?,?,?,?,?)", (uid, lv, qi, hits, 0, t.isoformat()))
        c.execute("INSERT INTO px_notes(user_id,level,body) VALUES(?,?,?)",
                  (uid, 3, "ركّز في الوحدات"))

    rows = plus.note_gap_rows(uid)
    check("مستويين", len(rows) == 2, rows)
    txt = plus.note_gap_text(uid)
    check("بيقول أخطاء بلا ملاحظة", "مفيش عليها ملاحظة" in txt, txt[:400])
    check("فيه مستوى 2", "مستوى 2" in txt, txt[:400])

    # ---------- 2) كروت جاية
    txt = plus.srs_ahead_text(uid)
    check("من غير كروت بيقول", "مفيش كروت" in txt, txt[:160])

    with plus.db.connection() as c:
        c.execute("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,due) VALUES(?,?,?,?)",
                  (uid, 1, 1, (t - dt.timedelta(days=2)).isoformat()))
        for i in range(2, 5):
            c.execute("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,due) VALUES(?,?,?,?)",
                      (uid, 1, i, t.isoformat()))
        c.execute("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,due) VALUES(?,?,?,?)",
                  (uid, 1, 9, (t + dt.timedelta(days=3)).isoformat()))

    rows, late = plus.srs_ahead(uid, 7)
    check("٧ أيام", len(rows) == 7, len(rows))
    check("متأخر واحد", late == 1, late)
    check("النهاردة ٣", rows[0]["n"] == 3, rows[0])
    check("بعد ٣ أيام واحد", rows[3]["n"] == 1, rows[3])
    txt = plus.srs_ahead_text(uid)
    check("بيحذر من المتأخر", "متأخر" in txt, txt[:300])
    check("فيه النهاردة", "النهاردة" in txt, txt[:400])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الأخطاء بلا ملاحظات وكروت المراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
