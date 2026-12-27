#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظات التمارين في ورقة الامتحان + البحث فيها (كوريو).

    python tests/exnotes_examfind_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ef-")
os.environ["DB_PATH"] = str(Path(TMP) / "ef.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398601


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "لمى٣٠", "أولى ثانوي", "معهد", "01000000026")
    db.touch_student(A, "لمى٣٠", "لمى٣٠")

    # ---------- ورقة الامتحان فيها ملاحظات التمارين
    d0 = plus.exam_day(A, 3)
    check("العدد صفر", int(d0.get("ex_notes") or 0) == 0, d0)
    t0 = plus.exam_day_text(A, 3)
    check("السطر موجود", "ملاحظات تمارين" in t0, t0[:300])

    plus.set_ex_note(A, 3, 2, 1, "راجع الخطوة ٢ في الكسر")
    plus.set_ex_note(A, 3, 4, 3, "سؤال النسبة صعب")
    plus.set_ex_note(A, 5, 1, 1, "مستوى تاني")

    d1 = plus.exam_day(A, 3)
    check("اتعدّت", int(d1.get("ex_notes") or 0) == 2, d1)
    t1 = plus.exam_day_text(A, 3)
    check("فيه الخطوة", "/exnotes 3" in t1, t1[:600])
    check("فيه العدد", "ملاحظات تمارين: <b>2</b>" in t1, t1[:400])

    d5 = plus.exam_day(A, 5)
    check("مستوى ٥ واحدة", int(d5.get("ex_notes") or 0) == 1, d5)

    # ---------- البحث
    check("بحث فاضي", "اكتب كلمة" in plus.ex_notes_find_text(A, ""), "")
    res = plus.ex_notes_find(A, "الكسر")
    check("لقى واحدة", len(res) == 1 and res[0]["ex"] == 1, res)
    res = plus.ex_notes_find(A, "صعب")
    check("لقى التانية", len(res) == 1 and res[0]["lesson"] == 4, res)
    res = plus.ex_notes_find(A, "مستوى")
    check("لقى بره المستوى", len(res) == 1 and res[0]["level"] == 5, res)

    txt = plus.ex_notes_find_text(A, "الكسر")
    check("عنوان البحث", "نتايج البحث" in txt, txt[:150])
    check("فيه النتيجة", "راجع الخطوة ٢" in txt, txt[:400])
    txt = plus.ex_notes_find_text(A, "حاجة مش موجودة")
    check("مفيش نتايج", "مفيش ملاحظة فيها" in txt, txt[:200])

    # بحث في عنوان الدرس كمان
    titles = [r["title"] for r in plus.ex_notes_rows(A) if r["title"]]
    if titles:
        res = plus.ex_notes_find(A, titles[0][:3])
        check("بحث بالعنوان", len(res) >= 1, (titles[0], res))

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه exnotefind", "/exnotefind" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات-التمارين-في-الامتحان والبحث ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
