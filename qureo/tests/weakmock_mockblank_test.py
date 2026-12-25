#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: محاكاة أضعف المستويات /weakmock + الأسئلة الفاضية /mockblank (كوريو).

    python tests/weakmock_mockblank_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-wm-")
os.environ["DB_PATH"] = str(Path(TMP) / "wm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 211401
B = 211402


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "هبة"), (B, "سامح")):
        db.register_user(uid, name, "تانية ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- محاكاة أضعف المستويات
    picked = plus.weak_mock_pick(A, 5)
    check("٥ أسئلة في الاختبار المختار", len(picked) == 5, len(picked))
    check("كل سؤال (مستوى، سؤال)", all(len(p) == 2 for p in picked), picked[:2])

    text, kb = plus.weak_mock_start(A)
    check("بدأت المحاكاة", "سؤال" in text or "محاكاة" in text, text[:200])
    live = plus.mock_live(A)
    check("محاكاة شغالة", live is not None, live)
    check("محاكاة كاملة MOCK_N", live and int(live["total"]) == plus.MOCK_N,
          live and live["total"])

    picked_db = json.loads(live["picked"])
    check("الأسئلة محفوظة", len(picked_db) == plus.MOCK_N, len(picked_db))

    # محاكاة شغالة تانية بترجع لنفس المحاكاة
    text2, _kb2 = plus.weak_mock_start(A)
    check("مش بيفتح محاكاة تانية", plus.mock_live(A)["id"] == live["id"],
          (plus.mock_live(A)["id"], live["id"]))

    # ---------- الأسئلة الفاضية
    check("من غير محاكاة مكتملة", "مفيش محاكاة مكتملة" in plus.mock_blank_text(B),
          plus.mock_blank_text(B)[:200])

    plus._exec("UPDATE px_mock SET state='done', score=3, "
               "answers=? WHERE id=?",
               (json.dumps({"0": 1, "1": 0, "2": 1}), int(live["id"])))
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (A, json.dumps([[1, 1], [1, 2], [2, 1]]), json.dumps({"0": 1, "1": 1, "2": 0}),
                "2026-12-20 12:00:00", "2026-12-20 12:10:00", "done", 2, 3))

    rows = plus.mock_blank(A)
    check("٢ محاكاة", len(rows) == 2, rows)
    check("الأحدث الأول ٣ أسئلة", rows[0]["total"] == 3, rows[0])
    check("الأحدث فاضي ٠", rows[0]["blank"] == 0, rows[0])
    check("التانية فاضي MOCK_N-3", rows[1]["blank"] == plus.MOCK_N - 3, rows[1])
    check("مستويات الفاضي بعددها", len(rows[1]["levels"]) == plus.MOCK_N - 3,
          rows[1]["levels"])

    txt = plus.mock_blank_text(A)
    check("النص فيه سيبتها فاضية", "فاضية" in txt, txt[:400])
    check("النص فيه أكتر مستوى", "أكتر مستوى" in txt, txt[:500])
    check("النص فيه weakmock", "weakmock" in txt, txt[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات محاكاة الأضعف والأسئلة الفاضية ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
