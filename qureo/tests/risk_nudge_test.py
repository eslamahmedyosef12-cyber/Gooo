#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار «طلاب محتاجين متابعة» والأمر /nudge (كوريو).

    python tests/risk_nudge_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-risk-")
os.environ["DB_PATH"] = str(Path(TMP) / "risk.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
OWNER = 777
SENT = []


class FakeMessage:
    def __init__(self, text=""):
        self.text = text
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def delete(self):
        return None


class FakeUpdate:
    def __init__(self, user_id=OWNER):
        self.message = FakeMessage()
        self.effective_user = SimpleNamespace(id=user_id, username="t", first_name="مشرف", full_name="مشرف")
        self.effective_message = self.message
        self.callback_query = None


class FakeBot:
    async def send_message(self, chat_id=None, text=None, **kw):
        SENT.append((chat_id, text))
        return SimpleNamespace(message_id=1)


class FakeContext:
    def __init__(self, args=None):
        self.bot = FakeBot()
        self.args = args or []
        self.user_data = {}


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_student(uid, name, last_active=None, answers=(), misses=0, level=3, streak=0):
    with db.connection() as c:
        c.execute(
            "INSERT OR REPLACE INTO students(user_id, username, full_name, last_active, "
            "last_level, streak, answered) VALUES(?,?,?,?,?,?,?)",
            (uid, name, name, last_active, level, streak, len(answers)))
    for i, correct in enumerate(answers, 1):
        db.record_answer(uid, level, i, correct)
    if misses:
        with db.connection() as c:
            for i in range(misses):
                c.execute(
                    "INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
                    "VALUES(?,?,?,1,0)", (uid, level, 100 + i))


async def run():
    db.init_db()
    plus.ensure()
    today = dt.date.today()
    add_student(9001, "غايب", (today - dt.timedelta(days=5)).isoformat())
    add_student(9002, "ضعيف", today.isoformat(), [True, False, False, False, False,
                                                  False, False, True, False, False], misses=6)
    add_student(9003, "شاطر", today.isoformat(), [True] * 10)
    add_student(9004, "لسه", None)

    rows = plus.at_risk_students()
    ids = [r["uid"] for r in rows]
    check("الغايب اتحدد", 9001 in ids, ids)
    check("الضعيف اتحدد", 9002 in ids, ids)
    check("اللسه مابدأش اتحدد", 9004 in ids, ids)
    check("الشاطر مش في القائمة", 9003 not in ids, ids)

    ghaeb = next(r for r in rows if r["uid"] == 9001)
    check("سبب الغياب مكتوب", any("غايب 5 يوم" in x for x in ghaeb["reasons"]), ghaeb["reasons"])
    check("سبب عدم البدء", any("مابدأش" in x for x in ghaeb["reasons"]), ghaeb["reasons"])

    daeef = next(r for r in rows if r["uid"] == 9002)
    check("سبب الدقة", any("دقته 20%" in x for x in daeef["reasons"]), daeef["reasons"])
    check("سبب الأخطاء", any("غلطة متراكمة" in x for x in daeef["reasons"]), daeef["reasons"])
    check("الترتيب بالأهم", rows[0]["weight"] >= rows[-1]["weight"], [r["weight"] for r in rows])

    text = plus.risk_text()
    check("النص فيه العنوان", "طلاب محتاجين متابعة" in text, text[:80])
    check("النص فيه الغايب", "غايب" in text)
    check("النص فيه أمر nudge", "/nudge" in text)

    # رسالة التشجيع
    msg = plus.nudge_message(9001)
    check("رسالة تلقائية فيها الاسم", msg and "غايب" in msg, msg)
    check("رسالة فيها المستوى", msg and "مستوى" in msg, msg)
    msg2 = plus.nudge_message(9001, "كمّل يا بطل")
    check("الرسالة المخصصة بتتحط", msg2 and "كمّل يا بطل" in msg2, msg2)
    check("طالب مش موجود", plus.nudge_message(123456) is None)

    # الأمر: مشرف بيبعت
    ctx = FakeContext(args=["9001"])
    up = FakeUpdate()
    await plus.cmd_nudge(up, ctx)
    check("المشرف قدر يبعت", bool(SENT) and SENT[-1][0] == 9001, SENT[-1:] )
    check("رسالة تأكيد", bool(up.message.replies) and "اتبعتت" in up.message.replies[-1][0],
          up.message.replies[-1][0] if up.message.replies else "")

    # التهدئة
    left = plus.nudge_cooldown_left(9001)
    check("فيه تهدئة بعد الإرسال", left > 0, left)
    up2 = FakeUpdate()
    await plus.cmd_nudge(up2, FakeContext(args=["9001"]))
    check("مش بيبعت تاني على طول", bool(up2.message.replies) and "استنى" in up2.message.replies[-1][0],
          up2.message.replies[-1][0] if up2.message.replies else "")
    check("مفيش إرسال زيادة", len([s for s in SENT if s[0] == 9001]) == 1, SENT)

    # من غير رقم: بيعرض القائمة
    up3 = FakeUpdate()
    await plus.cmd_nudge(up3, FakeContext(args=[]))
    check("من غير رقم بيعرض القائمة",
          bool(up3.message.replies) and "محتاجين متابعة" in up3.message.replies[-1][0])

    # مش مشرف
    up4 = FakeUpdate(user_id=555)
    before = len(SENT)
    await plus.cmd_nudge(up4, FakeContext(args=["9001"]))
    check("غير المشرف ممنوع", len(SENT) == before and "للمشرف" in up4.message.replies[-1][0],
          up4.message.replies[-1][0] if up4.message.replies else "")

    # زرار في لوحة المالك
    kb = plus.owner_kb()
    flat = [getattr(b, "callback_data", "") for row in kb.inline_keyboard for b in row]
    check("زرار محتاجين متابعة في لوحة المالك", "px:risk" in flat, flat)

    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر متسجل", any(c and "nudge" in c for c in handlers))

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات طلاب المتابعة والتشجيع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
