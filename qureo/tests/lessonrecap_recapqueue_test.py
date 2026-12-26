#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملخص درس /lessonrecap + ملخص دروس الأسبوع /recapqueue (كوريو).

    python tests/lessonrecap_recapqueue_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lr2-")
os.environ["DB_PATH"] = str(Path(TMP) / "lr2.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 232001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ياسمين٢٢", "أولى ثانوي", "معهد", "01000000001")
    db.touch_student(A, "ياسمين٢٢", "ياسمين٢٢")

    # ---------- lessonrecap
    title, pts = plus.lesson_points(1, 1)
    check("نقاط الدرس متجيبة", bool(title) and len(pts) >= 1, (title, pts))
    check("مفيش درس غلط", plus.lesson_points(1, 999) == ("", []), plus.lesson_points(1, 999))

    txt = plus.lesson_recap_text(A, "x", "1")
    check("مدخلات غلط", "/lessonrecap" in txt, txt[:120])
    txt = plus.lesson_recap_text(A, "1", "999")
    check("درس مش موجود", "مفيش درس" in txt, txt[:120])

    txt = plus.lesson_recap_text(A, "1", "1")
    check("فيه العنوان", title[:10] in txt, txt[:300])
    check("فيه نقطة", pts[0][:15] in txt, txt[:500])
    check("بيقول لسه ما فتحتوش", "لسه ما فتحتوش" in txt, txt[:600])
    check("فيه drill", "/drill 1" in txt, txt[:700])

    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (A, 1, 1, plus.now().strftime("%Y-%m-%d %H:%M:%S")))
    plus.set_lesson_note(A, "1", "1", "ملاحظة الدرس")
    txt = plus.lesson_recap_text(A, "1", "1")
    check("بيقول فتحته", "فتحته قبل كده" in txt, txt[:600])
    check("فيه ملاحظتي", "ملاحظة الدرس" in txt, txt[:700])

    # ---------- recapqueue
    rows = plus.recap_queue(A)
    check("درس واحد في القائمة", len(rows) == 1, rows)
    check("المستوى صح", rows[0]["lv"] == 1 and rows[0]["lesson"] == 1, rows[0])
    check("فيه نقطة", bool(rows[0]["points"]), rows[0])

    txt = plus.recap_queue_text(A)
    check("النص فيه العدد", "1" in txt, txt[:300])
    check("النص فيه الدرس", "م1" in txt, txt[:400])
    check("النص فيه الأمر", "/lessonrecap 1 1" in txt, txt[:600])

    # درس قديم بره المدى
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)",
               (A, 1, 2, (plus.today() - dt.timedelta(days=30)).isoformat() + " 10:00:00"))
    rows = plus.recap_queue(A, 7)
    check("القديم مش في ٧ أيام", len(rows) == 1, rows)
    rows = plus.recap_queue(A, 60)
    check("القديم في ٦٠ يوم", len(rows) == 2, rows)

    # من غير دروس
    plus._exec("DELETE FROM lesson_progress WHERE user_id=?", (A,))
    txt = plus.recap_queue_text(A)
    check("نص فاضي", "ما فتحتش دروس" in txt, txt[:200])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("lessonrecap", "recapqueue"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملخصات الدروس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
