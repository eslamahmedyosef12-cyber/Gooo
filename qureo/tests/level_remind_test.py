#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تذكير مستوى معين /remind (كوريو).

    python tests/level_remind_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lr-")
os.environ["DB_PATH"] = str(Path(TMP) / "lr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 10041, 10042


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)
        plus.set_quiet(uid, "off")

    # ---------- مفيش تذكيرات
    check("مفيش تذكيرات", plus.my_reminds(A) == [], plus.my_reminds(A))
    text = plus.reminds_text(A)
    check("النص بيشرح", "مفيش تذكيرات" in text, text[:150])

    # ---------- إدخال غلط
    ok, msg = plus.add_level_remind(A, 0)
    check("مستوى صفر مرفوض", not ok, msg)
    ok, msg = plus.add_level_remind(A, C.levels_count() + 5)
    check("مستوى كبير مرفوض", not ok, msg)
    ok, msg = plus.add_level_remind(A, "x")
    check("مستوى مش رقم مرفوض", not ok, msg)

    # ---------- تذكير بكره
    ok, msg = plus.add_level_remind(A, 3)
    check("اتسجل", ok, msg)
    rows = plus.my_reminds(A)
    check("تذكير واحد", len(rows) == 1, rows)
    check("المستوى ٣", int(rows[0]["level"]) == 3, rows[0])
    check("ميعاده بكره", str(rows[0]["due"])[:10] ==
          (plus.today() + dt.timedelta(days=1)).isoformat(), rows[0])
    check("مش متبعت", int(rows[0]["sent"]) == 0, rows[0])

    text = plus.reminds_text(A)
    check("النص فيه المستوى", "مستوى" in text and "3" in text, text[:200])
    kb = plus.reminds_kb(A)
    datas = [b.callback_data for row in kb.inline_keyboard for b in row]
    check("زرار المسح", any(d.startswith("px:rmx:") for d in datas), datas)

    # ---------- النهارده يبعت
    ok, msg = plus.add_level_remind(A, 2, 0, note="راجع الأمثلة")
    check("تذكير النهارده", ok, msg)
    due = plus.due_reminds()
    uids = [u for u, _t, _k in due]
    check("أحمد في المستحق", A in uids, uids)
    my = [t for u, t, _k in due if u == A][0]
    check("النص فيه المستوى", "مستوى <b>2</b>" in my, my)
    check("النص فيه الملاحظة", "راجع الأمثلة" in my, my)
    check("اتعلم كمتبعت", plus.due_reminds() == [] or all(u != A for u, _t, _k in plus.due_reminds()),
          plus.due_reminds())
    check("لسه في القائمة كمعلّم", len(plus.my_reminds(A, pending_only=False)) == 2,
          plus.my_reminds(A, pending_only=False))

    # ---------- منى منفصلة
    check("منى مفيش تذكيرات", plus.my_reminds(B) == [], plus.my_reminds(B))

    # ---------- المسح
    rid = int(plus.my_reminds(A)[0]["id"])
    check("المسح شغال", plus.cancel_remind(A, rid) is True)
    check("اتمسح فعلاً", all(int(r["id"]) != rid for r in plus.my_reminds(A)),
          plus.my_reminds(A))
    check("مسح تذكير حد تاني مرفوض", plus.cancel_remind(B, rid) is False)

    # ---------- الحد الأقصى
    for i in range(12):
        plus.add_level_remind(A, 1 + (i % 3))
    ok, msg = plus.add_level_remind(A, 1)
    check("الحد ١٠ تذكيرات", not ok and "١٠" in msg, msg)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /remind متسجل", any(c and "remind" in c for c in handlers), handlers)
    check("الأمر /reminds متسجل", any(c and "reminds" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تذكير المستويات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
