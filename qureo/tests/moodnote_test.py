#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /moodnote (ملاحظات أيامك) + /attendmix (حضورك أسبوع بأسبوع) — كوريو.

    python tests/moodnote_test.py
"""
import datetime as dt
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

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 395611
U2 = 395612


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
        db.register_user(uid, nm, "تالتة ثانوي", "معهد", "01000000052")
        db.touch_student(uid, nm, nm)
    t = plus.today()

    # ---------- ١) مفيش ملاحظات
    check("١ فاضي", plus.mood_note_rows(U) == [], plus.mood_note_rows(U))
    txt = plus.mood_note_text(U)
    check("١ نص", "لسه ما كتبتش ملاحظة" in txt, txt)

    # ---------- ٢) مزاج من غير ملاحظة مش محسوب
    plus.mood_log(U, 4)
    check("٢ من غير ملاحظة", plus.mood_note_rows(U) == [], plus.mood_note_rows(U))

    # ---------- ٣) ملاحظة مع المزاج
    plus.mood_log(U, 3, "خلصت نص المنهج")
    rows = plus.mood_note_rows(U)
    check("٣ صف واحد", len(rows) == 1, rows)
    check("٣ الملاحظة", rows[0]["note"] == "خلصت نص المنهج", rows)
    check("٣ المزاج", rows[0]["mood"] == 3, rows)
    check("٣ اليوم", rows[0]["day"] == t.isoformat(), rows)
    txt = plus.mood_note_text(U)
    check("٣ نص", "ملاحظات أيامك" in txt, txt)
    check("٣ نص الملاحظة", "خلصت نص المنهج" in txt, txt)
    check("٣ نص المتوسط", "متوسط طاقتك" in txt, txt)

    # ---------- ٤) حضور: مفيش حصص
    rows = plus.attend_mix_rows(U)
    check("٤ صفوف", len(rows) >= 1, rows)
    txt = plus.attend_mix_text(U)
    check("٤ نص", "لسه مفيش حصص مسجلة" in txt, txt)

    # ---------- ٥) حصص على أسبوعين
    plus._ensure_attend()
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U, (t - dt.timedelta(days=7)).isoformat() + " 10:00"))
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U2, (t - dt.timedelta(days=7)).isoformat() + " 10:00"))
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U, t.isoformat() + " 10:00"))
    rows = plus.attend_mix_rows(U)
    check("٥ فيه صفوف", len(rows) >= 2, rows)
    tot = sum(r["total"] for r in rows)
    mine = sum(r["mine"] for r in rows)
    check("٥ الإجمالي", tot == 2, rows)
    check("٥ حضوري", mine == 2, rows)
    txt = plus.attend_mix_text(U)
    check("٥ نص", "حضورك أسبوع بأسبوع" in txt, txt)
    check("٥ نص حضرت", "حضرت 1 من 1" in txt, txt)

    # ---------- ٦) أسبوع فيه غياب
    plus._exec("INSERT OR REPLACE INTO px_attend(user_id, session) VALUES (?,?)",
               (U2, t.isoformat() + " 12:00"))
    rows = plus.attend_mix_rows(U)
    cur = [r for r in rows if r["total"] and r["mine"] < r["total"]]
    check("٦ فيه غياب", len(cur) >= 1, rows)
    txt = plus.attend_mix_text(U)
    check("٦ نص ٥٠", "50%" in txt, txt)

    # ---------- ٧) الأوامر متسجلة
    names = [c for h in plus.command_handlers() for c in h.commands]
    for c in ("moodnote", "attendmix"):
        check("أمر %s متسجل" % c, c in names, names[-6:])
    h = plus.help_lines()
    for c in ("/moodnote", "/attendmix"):
        check("الدليل فيه %s" % c, c in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
