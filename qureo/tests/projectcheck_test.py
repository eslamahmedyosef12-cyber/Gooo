#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /projectcheck (فحص الكود) + /attendmissed (الحصص اللي غبت عنها)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-lint-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8825026
U2 = 8825027


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((UID, "طالب كود"), (U2, "طالب تاني")):
        db.register_user(uid, name, "الثالث الثانوي", "الأزهر", "01000000080")
        db.touch_student(uid, name, name)

    # ---------- ١) مفيش مشروع
    check("مفيش مشروع", plus.project_lint(UID) is None)
    txt = plus.project_lint_text(UID)
    check("نص فاضي", "/projects" in txt, txt[:200])

    # ---------- ٢) كود فيه مشاكل
    code = ("var x = 1;\\n"
            "if (x == 2) {\\n"
            "  console.log('a'); console.log('b'); console.log('c'); console.log('d');\\n"
            "}\\n")
    plus._exec("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)",
               (UID, "لعبة", "javascript", code))
    d = plus.project_lint(UID)
    check("اسم المشروع", d["name"] == "لعبة", d)
    kinds = {i["k"] for i in d["issues"]}
    check("== مرصود", "loose_eq" in kinds, kinds)
    check("var مرصود", "var" in kinds, kinds)
    check("console.log مرصود", "logs" in kinds, kinds)
    check("الدرجة نزلت", d["score"] < 100, d["score"])

    txt = plus.project_lint_text(UID)
    check("النص فيه الدرجة", "100" in txt, txt[:300])
    check("النص فيه ===", "===" in txt, txt[:500])

    # ---------- ٣) كود نضيف
    plus._exec("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)",
               (UID, "نضيف", "javascript", "const a = 1;\\nconst b = 2;\\n"))
    d = plus.project_lint(UID, "نضيف")
    check("مفيش مشاكل", d["issues"] == [], d)
    check("درجة كاملة", d["score"] == 100, d["score"])
    txt = plus.project_lint_text(UID, "نضيف")
    check("النص فيه نضيف", "نضيف" in txt, txt[:300])

    # ---------- ٤) أقواس مش متساوية
    plus._exec("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)",
               (UID, "مكسور", "javascript", "if (x) {\\n  y();\\n"))
    d = plus.project_lint(UID, "مكسور")
    kinds = {i["k"] for i in d["issues"]}
    check("الأقواس مرصودة", "braces" in kinds, kinds)

    # ---------- ٥) الحصص اللي غبت عنها
    plus._ensure_attend()
    check("مفيش غياب", plus.attend_missed(UID) == [], plus.attend_missed(UID))
    txt = plus.attend_missed_text(UID)
    check("نص مفيش غياب", "حضرت كل الحصص" in txt, txt[:200])

    t = plus.today()
    sess1 = (t - dt.timedelta(days=2)).isoformat() + " 08:00:00.000"
    sess2 = (t - dt.timedelta(days=1)).isoformat() + " 08:00:00.000"
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (sess1, UID, sess1))
    plus._exec("INSERT OR REPLACE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (sess2, U2, sess2))

    rows = plus.attend_missed(UID)
    check("غبت عن حصة واحدة", len(rows) == 1, rows)
    check("هي حصة امبارح", rows[0] == sess2, rows)
    txt = plus.attend_missed_text(UID)
    check("النص فيه غبت", "غبت عن" in txt, txt[:300])

    # ---------- ٦) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر projectcheck مسجل", "projectcheck" in names)
    check("أمر attendmissed مسجل", "attendmissed" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات فحص الكود والحصص الفايتة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
