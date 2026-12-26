#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ورقة الأسباب /reasonsheet + سبب بالجملة /reasonall (كوريو).

    python tests/reason_sheet_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rs-")
os.environ["DB_PATH"] = str(Path(TMP) / "rs.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 266001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "هاجر٢٢", "أولى ثانوي", "معهد", "01000000004")
    db.touch_student(A, "هاجر٢٢", "هاجر٢٢")

    quiz = plus.C.level(1)["quiz"]
    check("فيه أسئلة في المستوى", len(quiz) >= 4, len(quiz))

    # ---------- ورقة فاضية
    check("ورقة فاضية", "مفيش أخطاء عليها سبب" in plus.reason_sheet_text(A),
          plus.reason_sheet_text(A)[:200])

    # ---------- نزرع أخطاء
    for qidx in range(4):
        plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                   "VALUES(?,?,?,?,?,?)", (A, 1, qidx, qidx + 1, 0, "2026-12-20 10:00:00"))
    plus.set_mistake_reason(A, 1, 0, "نسيان")
    plus.set_mistake_reason(A, 1, 1, "نسيان")
    plus.set_mistake_reason(A, 1, 2, "فهم")

    groups = plus.reason_sheet_rows(A)
    by = {g["reason"]: g for g in groups}
    check("مجموعتين", set(by) == {"نسيان", "فهم"}, list(by))
    check("الترتيب بالعدد", groups[0]["reason"] == "نسيان" and groups[0]["n"] == 2, groups)
    check("فيه سؤال", bool(by["نسيان"]["qs"]) and
          by["نسيان"]["qs"][0]["text"] == str(quiz[1]["q"]), by["نسيان"]["qs"][:1])

    txt = plus.reason_sheet_text(A)
    check("عنوان الورقة", "ورقة أسباب أخطائك" in txt, txt[:200])
    check("فيه السبب", "نسيان" in txt and "فهم" in txt, txt[:500])
    check("فيه نص السؤال", str(quiz[1]["q"])[:20] in txt, txt[:600])
    check("فيه العلاج", "/cards" in txt, txt[:800])

    # ---------- سبب بالجملة
    ok, msg = plus.tag_reason_all(A, 1, "تخمين")
    check("اتحط على الناقص", ok is True and "1" in msg, msg)
    groups = plus.reason_sheet_rows(A)
    by = {g["reason"]: g["n"] for g in groups}
    check("بقى ٣ أسباب", by.get("تخمين") == 1, by)

    ok, msg = plus.tag_reason_all(A, 1, "تخمين")
    check("مفيش ناقص تاني", ok is False and "من غير سبب" in msg, msg)
    ok, msg = plus.tag_reason_all(A, "x", "نسيان")
    check("مستوى غلط", ok is False and "reasonall" in msg, msg)
    ok, msg = plus.tag_reason_all(A, 1, "  ")
    check("سبب فاضي", ok is False and "اكتب السبب" in msg, msg)

    # ---------- مستوى تاني منفصل
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 2, 0, 1, 0, "2026-12-20 10:00:00"))
    ok, msg = plus.tag_reason_all(A, 2, "قراءة")
    check("مستوى ٢ لوحده", ok is True and "م2" in msg, msg)
    groups = plus.reason_sheet_rows(A)
    by = {g["reason"]: g["n"] for g in groups}
    check("قراءة اتضافت", by.get("قراءة") == 1, by)

    # ---------- اللي اتصحح يخرج
    plus._exec("UPDATE mistakes SET mastered=1 WHERE user_id=? AND level=? AND qidx=?", (A, 1, 0))
    groups = plus.reason_sheet_rows(A)
    by = {g["reason"]: g["n"] for g in groups}
    check("المتصحح مستبعد", by.get("نسيان") == 1, by)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ورقة الأسباب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
