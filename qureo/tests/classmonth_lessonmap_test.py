#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملخص الشهر /classmonth + خريطة الدروس /lessonmap (كوريو).

    python tests/classmonth_lessonmap_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cm-")
os.environ["DB_PATH"] = str(Path(TMP) / "cm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 227001, 227002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()

    # ---------- classmonth على قاعدة فاضية
    d = plus.class_month()
    check("مفيش طلاب", d["roster"] == 0, d)
    check("نص فاضي", "مفيش طلاب" in plus.class_month_text(), plus.class_month_text()[:200])

    for uid, name in ((A, "ياسمين١٧"), (B, "عمر١٧")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    now_ts = plus.now().strftime("%Y-%m-%d %H:%M:%S")
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (A, "daily_answer", "lv1:ok", now_ts))
    plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
               "VALUES(?,?,?,?)", (A, 1, 1, now_ts))
    plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) VALUES(?,?,?,?,?)",
               (A, 1, "q", 1, now_ts))
    plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) VALUES(?,?,?,?,?)",
               (A, 1, "q2", 0, now_ts))
    plus.ask_teacher(A, "سؤال")
    plus._ensure_attend()
    sess = now_ts + ".001"
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (sess, A, now_ts))

    d = plus.class_month()
    check("طلاب ٢", d["roster"] == 2, d)
    check("نشط واحد", d["active"] == 1, d)
    check("درس واحد", d["lessons"] == 1, d)
    check("إجابتين", d["answers"] == 2, d)
    check("دقة ٥٠", d["acc"] == 50, d)
    check("حصة واحدة", d["sessions"] == 1 and d["present"] == 1, d)
    check("سؤال واحد", d["qs"] == 1 and d["qa"] == 0, d)

    txt = plus.class_month_text()
    check("النص فيه النشطين", "1" in txt, txt[:300])
    check("النص فيه الدقة", "50%" in txt, txt[:400])
    check("النص فيه الحصص", "حصص" in txt, txt[:500])
    check("النص بيحذر من اللي ما دخلوش", "ما دخلوش" in txt, txt[:600])

    # ---------- lessonmap
    txt = plus.lesson_map_text(A, "abc")
    check("مستوى غلط", "/lessonmap" in txt, txt[:120])
    txt = plus.lesson_map_text(A, "999")
    check("مستوى بره المدى", "/lessonmap" in txt, txt[:120])

    rows = plus.lesson_map(A, 1)
    check("دروس المستوى", rows and len(rows) > 0, rows)
    check("الدرس الأول خلص", rows[0]["done"] is True, rows[0])
    check("الدرس التاني لسه", rows[1]["done"] is False, rows[1])
    check("عناوين موجودة", all(r["title"] for r in rows), rows[:2])

    txt = plus.lesson_map_text(A, "1")
    check("النص فيه خلصت", "خلصت" in txt, txt[:300])
    check("النص فيه الجاي", "الجاي" in txt, txt[:600])
    check("النص فيه resume", "/resume" in txt, txt[:700])

    # كل الدروس خلصت
    for r in rows:
        plus._exec("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson,seen_at) "
                   "VALUES(?,?,?,?)", (A, 1, r["n"], now_ts))
    txt = plus.lesson_map_text(A, "1")
    check("خلص المستوى", "خلّصت كل دروس المستوى" in txt, txt[:600])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("classmonth", "lessonmap"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملخص الشهر وخريطة الدروس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
