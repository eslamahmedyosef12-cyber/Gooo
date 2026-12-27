#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مسح سبب غلطة /reasonclear + ملف ملاحظات التمارين /exnotesfile (كوريو).

    python tests/reasonclear_exnotesfile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rc-")
os.environ["DB_PATH"] = str(Path(TMP) / "rc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 399001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def reason_of(lv, q):
    plus._ensure_mistake_reason_col()
    row = plus._one("SELECT reason FROM mistakes WHERE user_id=? AND level=? AND qidx=?",
                    (A, lv, q))
    return str(row["reason"] or "") if row else None


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "مروة٣٦", "أولى ثانوي", "معهد", "01000000029")
    db.touch_student(A, "مروة٣٦", "مروة٣٦")

    # ---------- مسح سبب غلطة
    ok, msg = plus.clear_mistake_reason(A, 3, 5)
    check("مش في الأخطاء", ok is False and "مش في أخطاءك" in msg, msg)
    ok, msg = plus.clear_mistake_reason(A, "x", 5)
    check("مدخلات غلط", ok is False and "المستوى ورقم السؤال" in msg, msg)

    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, 3, 5, 2, 0))
    ok, msg = plus.clear_mistake_reason(A, 3, 5)
    check("مفيش سبب", ok is False and "مفيهوش سبب" in msg, msg)

    plus.set_mistake_reason(A, 3, 5, "نسيان")
    check("السبب اتسجل", reason_of(3, 5) == "نسيان", reason_of(3, 5))
    ok, msg = plus.clear_mistake_reason(A, 3, 5)
    check("اتشال", ok is True and "نسيان" in msg, msg)
    check("الداتا نضيفة", reason_of(3, 5) == "", reason_of(3, 5))

    # ---------- ملف ملاحظات التمارين
    path, info = plus.ex_notes_file(A)
    check("مفيش ملاحظات", path is None and "مفيش ملاحظات" in info, info)

    plus.set_ex_note(A, 3, 2, 1, "راجع الخطوة ٢")
    plus.set_ex_note(A, 3, 2, 4, "حل تاني")
    plus.set_ex_note(A, 4, 1, 2, "مستوى تاني")

    path, info = plus.ex_notes_file(A)
    check("اتعمل ملف", path is not None and Path(path).exists(), (path, info))
    check("الاسم", info == "ex_notes_all.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه الملاحظة", "راجع الخطوة ٢" in body, body[:300])
    check("فيه العنوان", "م3 درس 2" in body, body[:400])
    check("فيه المستوى التاني", "مستوى تاني" in body, body[:600])

    path3, info3 = plus.ex_notes_file(A, 3)
    body3 = Path(path3).read_text(encoding="utf-8")
    check("لمستوى واحد", info3 == "ex_notes_3.txt", info3)
    check("فيه بتاع ٣", "راجع الخطوة ٢" in body3, body3[:300])
    check("مش فيه بتاع ٤", "مستوى تاني" not in body3, body3[:500])

    path9, info9 = plus.ex_notes_file(A, 9)
    check("مستوى فاضي", path9 is None and "مفيش ملاحظات" in info9, info9)

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه reasonclear", "/reasonclear" in h, "")
    check("الدليل فيه exnotesfile", "/exnotesfile" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مسح-السبب وملف-ملاحظات-التمارين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
