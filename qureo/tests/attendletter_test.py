#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /attendletter (نص للأهل عن الحضور) + /mistakecover (تغطية أسباب الأخطاء) — كوريو.

    python tests/attendletter_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-al-")
os.environ["DB_PATH"] = str(Path(TMP) / "al.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395211
U2 = 395212


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, nm in ((U, "يوسف"), (U2, "سارة")):
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "01000000048")
        db.touch_student(uid, nm, nm)
    t = plus.today()

    # ---------- ١) مفيش حصص
    b = plus.attend_letter(U)
    check("١ صفر", b["total"] == 0 and b["mine"] == 0, b)
    txt = plus.attend_letter_text(U)
    check("١ نص", "لسه مفيش حصص مسجلة" in txt, txt)

    # ---------- ٢) حصتين وأنا حضرت واحدة
    plus._ensure_attend()
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U, "2027-01-01 10:00"))
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U2, "2027-01-02 10:00"))
    b = plus.attend_letter(U)
    check("٢ الحصص", b["total"] == 2, b)
    check("٢ حضوري", b["mine"] == 1, b)
    check("٢ النسبة", b["pct"] == 50, b)
    check("٢ آخر حصة", b["last"] and b["last"][0].startswith("2027-01-01"), b)
    txt = plus.attend_letter_text(U)
    check("٢ نص", "حضر <b>1</b> من <b>2</b> حصة (50%)" in txt, txt)
    check("٢ نص واطي", "الحضور واطي عن ٧٠٪" in txt, txt)

    # ---------- ٣) حضور كامل
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U, "2027-01-02 10:00"))
    b = plus.attend_letter(U)
    check("٣ النسبة", b["pct"] == 100, b)
    txt = plus.attend_letter_text(U)
    check("٣ نص ممتاز", "حضور ممتاز" in txt, txt)

    # ---------- ٤) مفيش أخطاء
    b = plus.mistake_cover(U)
    check("٤ صفر", b["total"] == 0, b)
    txt = plus.mistake_cover_text(U)
    check("٤ نص", "مفيش أخطاء مفتوحة" in txt, txt)

    # ---------- ٥) أخطاء من غير أسباب
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 1, 0, 2, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered, seen_at) "
               "VALUES (?,?,?,?,?,?)", (U, 2, 0, 1, 0, t.isoformat()))
    b = plus.mistake_cover(U)
    check("٥ الإجمالي", b["total"] == 2, b)
    check("٥ من غير سبب", b["missing"] == 2, b)
    check("٥ مستويات", len(b["bare"]) == 2, b)
    txt = plus.mistake_cover_text(U)
    check("٥ نص", "0% من أخطائك عليها سبب" in txt, txt)
    check("٥ نص البدء", "أكتر مستوى من غير أسباب" in txt, txt)

    # ---------- ٦) سبب على واحد منهم
    plus._ensure_mistake_reason_col()
    plus._exec("UPDATE mistakes SET reason=? WHERE user_id=? AND level=1 AND qidx=0",
               ("مش فاهم الخطوة التانية", U))
    b = plus.mistake_cover(U)
    check("٦ سبب واحد", b["reason"] == 1, b)
    check("٦ فاضل واحد", b["missing"] == 1, b)
    check("٦ مستوى واحد فاضي", len(b["bare"]) == 1 and b["bare"][0]["lv"] == 2, b)
    txt = plus.mistake_cover_text(U)
    check("٦ نص ٥٠", "50% من أخطائك عليها سبب" in txt, txt)

    # ---------- ٧) كلهم عليهم أسباب
    plus._exec("UPDATE mistakes SET reason=? WHERE user_id=? AND level=2",
               ("الوحدة غلط", U))
    b = plus.mistake_cover(U)
    check("٧ الكل", b["missing"] == 0, b)
    txt = plus.mistake_cover_text(U)
    check("٧ نص تمام", "كل أخطائك عليها أسباب" in txt, txt)

    # ---------- ٨) الخطأ المقفول مش محسوب
    plus._exec("UPDATE mistakes SET mastered=1 WHERE user_id=? AND level=2", (U,))
    b = plus.mistake_cover(U)
    check("٨ المقفول مش محسوب", b["total"] == 1, b)

    # ---------- ٩) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("attendletter", "mistakecover"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/attendletter", "/mistakecover"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
