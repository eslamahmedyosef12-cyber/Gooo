#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ملاحظة على الغلطة /mistakenote + ورقة مراجعة مستوى /mistakesheet (كوريو).

    python tests/mistakenote_sheet_test.py
"""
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
U = 215001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mistake(uid, lv, qidx, hits=1, mastered=0):
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)",
               (uid, lv, qidx, hits, mastered, plus.now().strftime("%Y-%m-%d %H:%M:%S")))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "ياسمين٥", "أولى ثانوي", "معهد", "01000000001")
    db.touch_student(U, "ياسمين٥", "ياسمين٥")

    # ---------- ملاحظة على الغلطة
    check("من غير ملاحظات", "لسه مفيش ملاحظات" in plus.mistakenotes_text(U),
          plus.mistakenotes_text(U)[:200])
    ok, msg = plus.set_mistake_note(U, "x", "1", "سبب")
    check("مستوى مش رقم", ok is False, msg)
    ok, msg = plus.set_mistake_note(U, "2", "3", "سبب")
    check("سؤال مش في الأخطاء", ok is False and "مش في أخطاءك" in msg, msg)

    add_mistake(U, 2, 3, hits=2)
    ok, msg = plus.set_mistake_note(U, "2", "3", "")
    check("ملاحظة فاضية مرفوضة", ok is False, msg)
    ok, msg = plus.set_mistake_note(U, "2", "3", "نسيت ترتيب الخطوات")
    check("الملاحظة اتسجلت", ok is True, msg)
    check("الرسالة فيها المستوى", "م2" in msg and "س3" in msg, msg)

    rows = plus.mistake_note_rows(U)
    check("ملاحظة واحدة", len(rows) == 1, rows)
    check("نص الملاحظة صح", rows[0]["note"] == "نسيت ترتيب الخطوات", rows[0])
    check("المستوى صح", rows[0]["lv"] == 2, rows[0])

    txt = plus.mistakenotes_text(U)
    check("النص فيه الملاحظة", "نسيت ترتيب الخطوات" in txt, txt[:300])
    check("النص فيه مفتوحة", "🔴" in txt, txt[:300])

    add_mistake(U, 2, 4, hits=1, mastered=1)
    ok, msg = plus.set_mistake_note(U, "2", 4, "اتقفلت")
    check("ملاحظة على غلطة متقنة", ok is True, msg)
    txt = plus.mistakenotes_text(U)
    check("المتقنة عليها علامة ✅", "✅" in txt, txt[:400])

    # ---------- ورقة المراجعة
    txt = plus.mistakes_sheet_text(U, "abc")
    check("مستوى غلط في الورقة", "/mistakesheet" in txt, txt[:150])
    txt = plus.mistakes_sheet_text(U, "9")
    check("مفيش أخطاء في المستوى", "مفيش أخطاء مفتوحة" in txt, txt[:200])

    add_mistake(U, 5, 1, hits=3)
    rows = plus.mistakes_sheet(U, 5)
    check("الورقة فيها سؤال", rows and len(rows) == 1, rows)
    q = rows[0]
    check("نص السؤال موجود", bool(q["q"]), q)
    check("الإجابة الصح في المدى", 0 <= q["ans"] < max(1, len(q["opts"])), q)
    check("الشرح موجود", bool(q["why"]), q)

    ok, msg = plus.set_mistake_note(U, "5", "1", "اتلخبطت في الإشارة")
    check("ملاحظة على سؤال الورقة", ok is True, msg)
    txt = plus.mistakes_sheet_text(U, "5")
    check("الورقة فيها الإجابة الصح", "الإجابة" in txt, txt[:300])
    check("الورقة فيها ملاحظتي", "اتلخبطت في الإشارة" in txt, txt[:400])
    check("الورقة فيها عدد الغلطات", "3" in txt, txt[:400])
    check("الورقة فيها drill", "/drill 5" in txt, txt[:500])

    # ---------- الأوامر موصولة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /mistakenote متسجل", 'CommandHandler("mistakenote"' in src)
    check("أمر /mistakesheet متسجل", 'CommandHandler("mistakesheet"' in src)
    check("الأوامر في المساعدة", "/mistakenote" in src and "/mistakesheet" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ملاحظات الأخطاء وورقة المراجعة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
