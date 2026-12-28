#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: هدف التركيز اليومي /focusgoal + ورقة الامتحان /exampaper (كوريو).

    python tests/focusgoal_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-fg-")
os.environ["DB_PATH"] = str(Path(TMP) / "fg.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400501
B = 400502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_focus(uid, minutes):
    plus._exec("INSERT INTO px_focus(user_id, minutes, started, ends, state) "
               "VALUES(?,?,?,?,?)",
               (int(uid), int(minutes), "%s 10:00:00" % plus.today(),
                "%s 10:30:00" % plus.today(), "done"))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ماهر٥٣", "أولى ثانوي", "معهد", "01000000091")
    db.touch_student(A, "ماهر٥٣", "ماهر٥٣")
    db.register_user(B, "نادر٥٣", "أولى ثانوي", "معهد", "01000000092")

    # هدف التركيز
    check("مفيش هدف", plus.focus_goal(A) == 0, plus.focus_goal(A))
    check("مفيش سطر", plus.focus_goal_line(A) == "", plus.focus_goal_line(A))
    ok, msg = plus.set_focus_goal(A, 60)
    check("اتحدد", ok and plus.focus_goal(A) == 60, msg)
    check("حد تاني صفر", plus.focus_goal(B) == 0)
    check("حروف مرفوضة", plus.set_focus_goal(A, "س")[0] is False)
    check("سالب مرفوض", plus.set_focus_goal(A, -3)[0] is False)
    check("كبير مرفوض", plus.set_focus_goal(A, 900)[0] is False)

    add_focus(A, 25)
    line = plus.focus_goal_line(A)
    check("فيه النسبة", "42%" in line, line)
    check("فيه الأرقام", "25" in line and "60" in line, line)

    txt = plus.focus_goal_text(A)
    check("فيه الهدف", "60" in txt, txt[:400])
    check("فيه الفاضل", "35" in txt, txt[:500])

    add_focus(A, 45)
    line = plus.focus_goal_line(A)
    check("اتحقق", "✅" in line, line)

    # الهدف بيبان في شاشة التركيز
    ft, _kb = plus.focus_text(A)
    check("في شاشة التركيز", "هدف التركيز" in ft, ft[:600])
    ft_b, _kb2 = plus.focus_text(B)
    check("مش عند حد تاني", "هدف التركيز" not in ft_b, ft_b[:400])

    # صفر يلغي
    ok, msg = plus.set_focus_goal(A, 0)
    check("اتلغى", ok and plus.focus_goal(A) == 0, msg)

    # ورقة الامتحان
    rows = plus.exam_paper_rows(A)
    check("فيه أسئلة", len(rows) > 0, len(rows))
    check("كل سؤال له اختيارات", all(len(r["options"]) >= 2 for r in rows), rows[:2])
    check("الإجابة في المدى", all(0 <= r["answer"] < len(r["options"]) for r in rows), rows[:2])

    path, info = plus.exam_paper_file(A)
    check("الملف اتجهز", bool(path) and info == "exam_paper.txt", (path, info))
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "ورقة امتحان" in body, body[:200])
    check("فيه مفتاح الإجابة", "مفتاح الإجابة" in body, body[-400:])
    check("فيه ترقيم", "1)" in body, body[:600])
    check("عدد الأسئلة صح", "عدد الأسئلة: %d" % len(rows) in body, body[:300])

    # مستوى واحد لكل سؤال
    check("المستوى متسجل", all(r["lv"] >= 1 for r in rows), rows[:2])

    h = plus.help_lines()
    check("الدليل فيه focusgoal", "/focusgoal" in h)
    check("الدليل فيه exampaper", "/exampaper" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات هدف-التركيز ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
