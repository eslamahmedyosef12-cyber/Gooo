#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سبب الغلطة /mistakereason + أسباب أخطائك /reasonstats (كوريو).

    python tests/mistake_reasons_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mr-")
os.environ["DB_PATH"] = str(Path(TMP) / "mr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 255001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "نور٢٢", "ثالثة ثانوي", "معهد", "01000000003")
    db.touch_student(A, "نور٢٢", "نور٢٢")

    # ---------- قبل أي سبب
    check("فاضي", "لسه محددتش" in plus.reason_stats_text(A), plus.reason_stats_text(A)[:200])
    ok, msg = plus.set_mistake_reason(A, 1, 1, "نسيت")
    check("غلطة مش موجودة", ok is False and "مش في أخطاءك" in msg, msg)

    # ---------- نزرع أخطاء
    for qidx in (1, 2, 3, 4, 5):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,?,?)", (A, 1, qidx, 2, 0, "2026-12-20 10:00:00"))

    ok, msg = plus.set_mistake_reason(A, 1, 1, "نسيت")
    check("سبب اتحفظ", ok is True and "نسيت" in msg, msg)
    ok, msg = plus.set_mistake_reason(A, 1, 2, "  نسيت  ")
    check("مسافات بتتنضف", ok is True, msg)
    ok, msg = plus.set_mistake_reason(A, "1", "3", "فهم")
    check("نص المستوى مقبول", ok is True, msg)
    ok, msg = plus.set_mistake_reason(A, 1, 4, "نسيت الترتيب")
    check("سبب حر مقبول", ok is True, msg)

    ok, msg = plus.set_mistake_reason(A, "x", "y", "نسيت")
    check("مدخلات غلط", ok is False and "mistakereason" in msg, msg)
    ok, msg = plus.set_mistake_reason(A, 1, 1, "   ")
    check("سبب فاضي مرفوض", ok is False and "اكتب السبب" in msg, msg)

    rows = plus.mistake_reason_rows(A)
    by = {r["reason"]: r["n"] for r in rows}
    check("عدّ الأسباب", by.get("نسيت") == 2 and by.get("فهم") == 1, rows)
    check("السبب الحر منفصل", by.get("نسيت الترتيب") == 1, rows)

    txt = plus.reason_stats_text(A)
    check("عنوان", "أسباب أخطائك" in txt, txt[:200])
    check("فيه نسبة", "(50%)" in txt, txt[:400])
    check("أكتر سبب", "أكتر سبب" in txt and "نسيت" in txt, txt[:500])
    check("فيه علاج", "/cards" in txt, txt[:600])
    check("فيه الناقص", "من غير سبب" in txt, txt[:700])

    # ---------- اللي اتصحح يخرج من الحساب
    plus._exec("UPDATE mistakes SET mastered=1 WHERE user_id=? AND level=? AND qidx=?", (A, 1, 1))
    rows = plus.mistake_reason_rows(A)
    by = {r["reason"]: r["n"] for r in rows}
    check("المتصحح مستبعد", by.get("نسيت") == 1, rows)
    rows_all = plus.mistake_reason_rows(A, open_only=False)
    by_all = {r["reason"]: r["n"] for r in rows_all}
    check("الكل بيعد المتصحح", by_all.get("نسيت") == 2, rows_all)

    # ---------- من غير أسباب خالص بس فيه أخطاء
    plus._exec("UPDATE mistakes SET reason='' WHERE user_id=?", (A,))
    check("أخطاء من غير أسباب", "لسه محددتش" in plus.reason_stats_text(A),
          plus.reason_stats_text(A)[:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسباب الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
