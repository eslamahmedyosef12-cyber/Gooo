#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examkit all + /notedel في كوريو."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-bl-")
os.environ["DB_PATH"] = str(Path(TMP) / "bl.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 9401
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    # ---------- 1) الشنطة كلها
    items = plus.kit_items(uid)
    check("فيه عناصر", len(items) > 0, len(items))
    ok, msg = plus.kit_done_all(uid)
    check("اتعلّمت كلها", ok and "جاهز" in msg, msg)
    items = plus.kit_items(uid)
    check("كلها done", all(it["done"] for it in items), items[:3])
    again, msg2 = plus.kit_done_all(uid)
    check("التاني بيقول خلاص", not again, msg2)
    un, msg3 = plus.kit_unmark_all(uid)
    check("اتشالت العلامات", un and "اتشالت" in msg3, msg3)
    check("مفيش done", not any(it["done"] for it in plus.kit_items(uid)))

    # ---------- 2) مسح ملاحظات مستوى
    with plus.db.connection() as c:
        for i in range(3):
            c.execute("INSERT INTO px_notes(user_id,level,body) VALUES(?,?,?)",
                      (uid, 2, "ملاحظة %d" % i))
        c.execute("INSERT INTO px_notes(user_id,level,body) VALUES(?,?,?)",
                  (uid, 3, "ملاحظة تانية"))

    check("٣ ملاحظات مستوى ٢", plus.notes_level_count(uid, 2) == 3,
          plus.notes_level_count(uid, 2))
    bad, bmsg = plus.clear_level_notes(uid, 2, "")
    check("من غير تأكيد مرفوض", not bad and "confirm" in bmsg, bmsg)
    check("لسه موجودين", plus.notes_level_count(uid, 2) == 3, plus.notes_level_count(uid, 2))

    ok2, msg4 = plus.clear_level_notes(uid, 2, "confirm")
    check("اتمسحوا", ok2 and "اتمسحت" in msg4, msg4)
    check("مستوى ٢ فاضي", plus.notes_level_count(uid, 2) == 0, plus.notes_level_count(uid, 2))
    check("مستوى ٣ لسه", plus.notes_level_count(uid, 3) == 1, plus.notes_level_count(uid, 3))

    bad2, _b2 = plus.clear_level_notes(uid, 5, "confirm")
    check("مستوى فاضي مرفوض", not bad2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الشنطة ومسح الملاحظات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
