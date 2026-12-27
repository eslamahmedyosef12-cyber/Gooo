#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظة المحاكاة /mocknote ومسحها /mockdel (كوريو).

    python tests/mocknote_del_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mn-")
os.environ["DB_PATH"] = str(Path(TMP) / "mn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398101


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mock(score, total, started, state="done"):
    plus._exec("INSERT INTO px_mock(user_id, picked, answers, started, deadline, state, "
               "score, total) VALUES(?,?,?,?,?,?,?,?)",
               (A, "[]", "{}", started, started, state, score, total))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "منة٢٣", "أولى ثانوي", "معهد", "01000000019")
    db.touch_student(A, "منة٢٣", "منة٢٣")

    # ---------- من غير محاكاة
    check("مفيش محاكاة", "لسه ما خلصتش" in plus.mock_note_text(A), plus.mock_note_text(A)[:80])
    ok, msg = plus.mock_note_set(A, "حاجة")
    check("مفيش محاكاة للكتابة", ok is False and "لسه ما خلصتش" in msg, msg)

    # ---------- محاكاة جارية متتحسبش
    add_mock(0, 10, "2026-12-20T10:00:00", state="live")
    check("الجارية متتحسبش", plus.last_done_mock(A) is None, plus.last_done_mock(A))

    add_mock(6, 10, "2026-12-21T10:00:00")
    row = plus.last_done_mock(A)
    check("لقى المحاكاة", row is not None and int(row["score"]) == 6, row)
    check("ملاحظة فاضية", str(row["note"] or "") == "", row)
    check("نص فاضي", "مفيش ملاحظة لسه" in plus.mock_note_text(A), plus.mock_note_text(A)[:200])

    ok, msg = plus.mock_note_set(A, "  كنت مستعجل   في آخر ٣ أسئلة ")
    check("اتكتبت", ok is True and "اتسجلت" in msg, msg)
    check("مسافات متنضفة", "كنت مستعجل في آخر ٣ أسئلة" in msg, msg)
    row = plus.last_done_mock(A)
    check("متخزنة", str(row["note"]) == "كنت مستعجل في آخر ٣ أسئلة", row["note"])
    txt = plus.mock_note_text(A)
    check("بتتعرض", "كنت مستعجل" in txt and "6/10" in txt, txt[:200])

    ok, msg = plus.mock_note_set(A, "   ")
    check("نص فاضي مرفوض", ok is False and "اكتب الملاحظة" in msg, msg)

    # ---------- الملاحظة تبان في مراجعة المحاكاة
    rev = plus.mock_review_text(A)
    check("في المراجعة", "ملاحظتك" in rev and "كنت مستعجل" in rev, rev[:300])

    # ---------- المسح
    ok, msg = plus.mock_delete(A)
    check("تأكيد مطلوب", ok is False and "mockdel yes" in msg, msg)
    check("لسه موجودة", plus.last_done_mock(A) is not None, "")
    ok, msg = plus.mock_delete(A, "yes")
    check("اتمسحت", ok is True and "اتمسحت" in msg, msg)
    check("اتشالت من الداتا", plus.last_done_mock(A) is None, "")
    check("سجل فاضي", plus.mock_history(A) == [], plus.mock_history(A))

    ok, msg = plus.mock_delete(A, "yes")
    check("مفيش حاجة تمسح", ok is False and "مفيش محاكاة" in msg, msg)

    # ---------- المسح بيسيب الأخطاء
    add_mock(4, 10, "2026-12-22T10:00:00")
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits) VALUES(?,?,?,?)",
               (A, 1, 0, 2))
    ok, msg = plus.mock_delete(A, "نعم")
    check("نعم مقبولة", ok is True, msg)
    hits = plus._scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=?", (A,))
    check("الأخطاء لسه", int(hits or 0) == 1, hits)

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه mocknote", "/mocknote" in h, "")
    check("الدليل فيه mockdel", "/mockdel" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظة المحاكاة ومسحها ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
