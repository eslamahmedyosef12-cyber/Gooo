#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار فحص سؤال للمشرف (/q) وخطوة «هبدأ بإيه» مع الواجبات (كوريو).

    python tests/question_next_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-qn-")
os.environ["DB_PATH"] = str(Path(TMP) / "qn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 9301
OWNER = 777


class FakeMessage:
    def __init__(self):
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def delete(self):
        return None


class FakeUpdate:
    def __init__(self, user_id=OWNER):
        self.message = FakeMessage()
        self.effective_user = SimpleNamespace(id=user_id, username="t", first_name="x", full_name="x")
        self.effective_message = self.message
        self.callback_query = None


class FakeBot:
    async def send_message(self, *a, **k):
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


async def run():
    db.init_db()
    plus.ensure()
    plus.assign_table()
    db.register_user(UID, "طالب", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(UID, "t", "طالب")

    # ---------- فحص سؤال
    text = plus.question_text(2, 1)
    check("السؤال ظاهر", "سؤال 1" in text, text[:80])
    check("فيه الإجابة الصح", "✅" in text, text[:400])
    check("فيه الشرح", "الحساب" in text or "log" in text, text[:600])
    check("فيه إحصائيات", "غلطوا فيها" in text, text[-200:])
    check("سؤال غلط بيترفض", "مفيش سؤال" in plus.question_text(2, 999))
    check("إدخال غلط بيترفض", "اكتب كده" in plus.question_text("x", "y"))

    # إحصائيات حقيقية
    db.record_answer(UID, 2, 0, False, "س")
    db.record_answer(9302, 2, 0, True, "س")
    text = plus.question_text(2, 1)
    check("عدد اللي غلطوا اتحدّث", "1</b> طالب" in text, text[-160:])

    # الأمر للمشرف فقط
    up = FakeUpdate()
    await plus.cmd_question(up, FakeContext(args=["2", "1"]))
    check("أمر /q للمشرف", bool(up.message.replies) and "سؤال 1" in up.message.replies[-1][0])
    up = FakeUpdate(user_id=UID)
    await plus.cmd_question(up, FakeContext(args=["2", "1"]))
    check("غير المشرف ممنوع", "للمشرف" in up.message.replies[-1][0])

    # ---------- هبدأ بإيه مع واجب
    a, _ = plus.create_assignment(2, 1, 4, (dt.date.today() + dt.timedelta(days=2)).isoformat())
    pend = plus.next_pending_assignment(UID)
    check("الواجب المعلق اتحدد", pend is not None and pend[0]["id"] == a, pend and pend[0]["id"])
    check("الدرس الجاي صح", pend and pend[1] == 1, pend and pend[1])

    db.mark_lesson(UID, 2, 1)
    pend = plus.next_pending_assignment(UID)
    check("بعد درس واحد الجاي بقى ٢", pend and pend[1] == 2 and pend[2] == 1, pend and (pend[1], pend[2]))

    # في next_step: لو مفيش بطاقات ودليلي متعمل، الواجب يظهر
    plus._HOME_CACHE.clear()
    text, kb = plus.next_step(UID)
    check("هبدأ بإيه بيقول الواجب", "واجب" in text, text[:200])
    flat = [getattr(b, "callback_data", "") for row in kb.inline_keyboard for b in row]
    check("فيه زرار الدرس", any(c == "lv:2" for c in flat), flat)
    check("فيه زرار تفاصيل الواجب", "px:homework" in flat, flat)

    # لما الواجب يخلص مبيظهرش
    for i in range(2, 5):
        db.mark_lesson(UID, 2, i)
    check("الواجب المخلص مش معلق", plus.next_pending_assignment(UID) is None,
          plus.next_pending_assignment(UID))

    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /q متسجل", any(c and "q" in c for c in handlers))

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فحص السؤال وخطوة الواجب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
