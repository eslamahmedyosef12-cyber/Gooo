#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /difficulty (صعوبة الأسئلة) + /votedel (مسح تصويت)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-diff-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8828030


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب صعوبة", "الثالث الثانوي", "الأزهر", "01000000110")
    db.touch_student(UID, "طالب صعوبة", "طالب صعوبة")

    # ---------- ١) العرض الافتراضي
    rows = plus.difficulty_view(UID)
    check("فيه مستويات", len(rows) > 0, rows)
    check("الافتراضي normal", rows[0]["diff"] == "normal", rows[0])
    txt = plus.difficulty_text(UID)
    check("النص فيه عادي", "عادي" in txt, txt[:300])
    check("النص فيه الأمر", "/difficulty 3 hard" in txt, txt[:400])

    # ---------- ٢) التغيير
    ok, msg = plus.difficulty_set(UID, 1, "hard")
    check("اتغير لصعب", ok, msg)
    check("محفوظ", plus.level_diff(UID, 1) == "hard", plus.level_diff(UID, 1))
    ok2, _ = plus.difficulty_set(UID, 1, "سهل")
    check("بالعربي كمان", ok2 and plus.level_diff(UID, 1) == "easy", plus.level_diff(UID, 1))

    bad, _ = plus.difficulty_set(UID, 1, "مستحيل")
    check("قيمة غلط مرفوضة", not bad)
    bad2, _ = plus.difficulty_set(UID, 999, "hard")
    check("مستوى غلط مرفوض", not bad2)
    bad3, _ = plus.difficulty_set(UID, "x", "hard")
    check("رقم غلط مرفوض", not bad3)

    txt = plus.difficulty_text(UID)
    check("النص اتحدث", "سهل" in txt, txt[:300])

    # ---------- ٣) مسح تصويت
    bad4, _ = plus.poll_delete("x")
    check("رقم غلط مرفوض", not bad4)
    bad5, _ = plus.poll_delete(999)
    check("تصويت مش موجود", not bad5)

    plus.poll_start("سؤال أول", ["أ", "ب"])
    plus.poll_vote(UID, "1")
    hist = plus.poll_history()
    pid = hist[0]["id"]
    ok6, msg6 = plus.poll_delete(pid)
    check("اتمسح", ok6, msg6)
    check("مفيش تصويتات", plus.poll_history() == [], plus.poll_history())
    check("الأصوات اتمسحت",
          plus._scalar("SELECT COUNT(*) FROM px_vote WHERE poll_id=?", (pid,)) == 0)

    # ---------- ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر difficulty مسجل", "difficulty" in names)
    check("أمر votedel مسجل", "votedel" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الصعوبة ومسح التصويت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
