#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: جلسات التركيز الملغية /focusdrop + نتايج تحديد المستوى /placeboard (كوريو).

    python tests/focusdrop_placeboard_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-fd-")
os.environ["DB_PATH"] = str(Path(TMP) / "fd.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210701
B = 210702
C = 210703


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def focus(uid, minutes, started, state):
    plus._exec("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
               (uid, minutes, started, started, state))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "حسام"), (B, "لينا"), (C, "عمر")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    td = plus.today()

    # ---------- جلسات التركيز
    check("من غير جلسات", "مفيش جلسات تركيز" in plus.focus_drop_text(A),
          plus.focus_drop_text(A)[:200])

    d0 = td.isoformat()
    d1 = (td - dt.timedelta(days=1)).isoformat()
    focus(A, 25, d0 + " 09:10:00", "done")
    focus(A, 25, d0 + " 21:15:00", "cancelled")
    focus(A, 45, d1 + " 21:40:00", "cancelled")
    focus(A, 25, d1 + " 08:00:00", "live")

    d = plus.focus_drops(A, 30)
    check("جلسة واحدة خلصت", d["done"] == 1, d)
    check("جلسة ملغية ٢", d["cancelled"] == 2, d)
    check("نسبة الإلغاء ٦٧٪", d["rate"] == 67, d["rate"])
    check("وقت ضاع ٧٠ دقيقة", d["lost"] == 70, d["lost"])
    check("أكتر ساعة إلغاء ٢١", d["top_hour"] == 21, d["top_hour"])
    check("الجلسة الشغالة مش محسوبة", d["done"] + d["cancelled"] == 3, d)

    txt = plus.focus_drop_text(A)
    check("النص فيه نسبة الإلغاء", "نسبة الإلغاء" in txt, txt[:300])
    check("النص فيه الوقت الضايع", "70" in txt, txt[:400])
    check("النص فيه ساعة الإلغاء", "21:00" in txt, txt[:500])
    check("النص فيه تحذير", "نص جلساتك" in txt, txt[:600])

    focus(B, 25, d0 + " 10:00:00", "done")
    txt = plus.focus_drop_text(B)
    check("من غير إلغاء: عادة قوية", "بتكمل جلساتك" in txt, txt[:400])

    # ---------- نتايج تحديد المستوى
    check("من غير نتايج", "مفيش حد عمل" in plus.place_board_text(),
          plus.place_board_text()[:200])

    for uid, lv in ((A, 3), (B, 5), (C, 1)):
        plus._exec("INSERT INTO px_place(user_id,picked,answers,state,result,ts) "
                   "VALUES(?,?,?,?,?,?)",
                   (uid, "[]", "{}", "done", lv, d0 + " 12:00:00"))

    rows = plus.place_board()
    check("٣ نتايج", len(rows) == 3, len(rows))
    check("الأعلى الأول", rows[0]["level"] == 5 and rows[0]["name"] == "لينا", rows[0])
    check("الأقل الأخير", rows[-1]["level"] == 1, rows[-1])

    txt = plus.place_board_text()
    check("النص فيه العدد", "3" in txt, txt[:300])
    check("النص فيه المتوسط", "متوسط المستوى" in txt, txt[:300])
    check("النص فيه توزيع", "مستوى 5" in txt, txt[:400])
    check("النص فيه تحذير المستوى الأول", "مستوى ١ أو أقل" in txt, txt[:600])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات جلسات التركيز وتحديد المستوى ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
