#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classfunnel (رحلة الفصل) + /classatrisk (طلاب محتاجين متابعة)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-funnel-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, C_ = 8818011, 8818012, 8818013


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    t = plus.today()
    ds = t.isoformat()
    for uid, name in ((A, "طالب أ"), (B, "طالب ب"), (C_, "طالب ج")):
        db.register_user(uid, name, "الثالث الثانوي", "الأزهر", "01000000010")
        db.touch_student(uid, name, name)

    lv = plus.C.index()["levels"][0]
    n = int(lv["n"])
    total = len(lv["lessons"])

    # ---------- ١) مفيش دروس
    rows = plus.class_funnel()
    check("مفيش بداية", all(r["began"] == 0 for r in rows), rows)
    txt = plus.class_funnel_text()
    check("نص فاضي", "مفيش طلاب فتحوا" in txt, txt[:200])

    # ---------- ٢) أ خلّص المستوى، ب واقف في نصه
    for ls in range(1, total + 1):
        plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                   "VALUES(?,?,?,?)", (A, n, ls, ds + " 10:00:00"))
    for ls in range(1, min(3, total) + 1):
        plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                   "VALUES(?,?,?,?)", (B, n, ls, ds + " 11:00:00"))

    rows = plus.class_funnel()
    lv1 = [r for r in rows if r["level"] == n][0]
    check("٢ بدأوا", lv1["began"] == 2, lv1)
    check("١ خلّص", lv1["done"] == 1, lv1)
    check("١ واقف", lv1["stuck"] == 1, lv1)
    check("٥٠٪", lv1["pct"] == 50, lv1)

    txt = plus.class_funnel_text()
    check("النص فيه المستوى", "المستوى" in txt, txt[:300])
    check("النص فيه أكبر وقفة", "أكبر وقفة" in txt, txt[:400])

    # ---------- ٣) طلاب محتاجين متابعة
    check("مفيش محتاجين لسه", plus.class_at_risk(10) == [], plus.class_at_risk(10))
    txt = plus.class_at_risk_text(10)
    check("نص مفيش", "مفيش حد محتاج" in txt, txt[:200])

    # ب: غايب من ٢٠ يوم + دقة واطية + أخطاء كتيرة
    old = (t - dt.timedelta(days=20)).isoformat()
    plus._exec("UPDATE students SET last_active=? WHERE user_id=?", (old + " 10:00:00", B))
    plus._exec("UPDATE students SET last_active=? WHERE user_id=?", (ds + " 10:00:00", A))
    for i in range(6):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                   "VALUES(?,?,?,?,?)", (B, n, "س%d" % i, 0, ds + " 12:00:00"))
    for i in range(8):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,?,?)", (B, n, 100 + i, 1, 0, ds + " 12:00:00"))

    rows = plus.class_at_risk(10)
    check("ب محتاج متابعة", any(r["uid"] == B for r in rows), rows)
    b = [r for r in rows if r["uid"] == B][0]
    check("٣ أسباب", len(b["reasons"]) == 3, b)
    check("سبب الغياب", any("مش دخل" in x for x in b["reasons"]), b["reasons"])
    check("سبب الدقة", any("دقته" in x for x in b["reasons"]), b["reasons"])
    check("سبب الأخطاء", any("خطأ مفتوح" in x for x in b["reasons"]), b["reasons"])
    check("أ مش في القائمة", not any(r["uid"] == A for r in rows), rows)

    txt = plus.class_at_risk_text(10)
    check("النص فيه طالب ب", "طالب ب" in txt, txt[:400])

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر classfunnel مسجل", "classfunnel" in names)
    check("أمر classatrisk مسجل", "classatrisk" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات رحلة الفصل والطلاب المحتاجين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
