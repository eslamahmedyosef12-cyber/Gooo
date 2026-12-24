#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار CSV الواجبات + إشعار الطلاب بواجب جديد (كوريو).

    python tests/assign_csv_notify_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-acn-")
os.environ["DB_PATH"] = str(Path(TMP) / "acn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
OWNER = 777
S1, S2 = 9601, 9602
SENT = []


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


async def run():
    db.init_db()
    plus.ensure()
    plus.assign_table()
    for uid, name in ((S1, "أحمد"), (S2, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    past = (dt.date.today() - dt.timedelta(days=3)).isoformat()
    a1, _ = plus.create_assignment(2, 1, 2, past)
    a2, _ = plus.create_assignment(3, 1, 1, "")
    db.mark_lesson(S1, 2, 1)
    db.mark_lesson(S1, 2, 2)

    # ---------- CSV
    data = plus.assignments_csv_bytes()
    text = data.decode("utf-8-sig")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    check("CSV فيه رأس", "assignment_id" in lines[0], lines[0])
    check("CSV فيه صفوف", len(lines) == 1 + 2 * 2, len(lines))
    check("CSV فيه حالة done", ",done" in text, text[:400])
    check("CSV فيه حالة late", ",late" in text, text[:400])
    check("CSV فيه حالة not_started", "not_started" in text, text[:400])
    check("CSV فيه اسم الطالب", "أحمد" in text, text[:400])

    # ---------- إشعار عند الإنشاء
    SENT.clear()
    up = FakeUpdate()
    await plus.cmd_assign(up, FakeContext(args=["4", "1-2", "2027-02-01"]))
    ids = [s[0] for s in SENT]
    check("اتبعت لكل الطلاب", S1 in ids and S2 in ids, ids)
    check("الرسالة فيها واجب جديد", any("واجب جديد" in (s[1] or "") for s in SENT), SENT[:1])
    check("رد المشرف فيه عدد", bool(up.message.replies) and "اتبعت لـ" in up.message.replies[-1][0],
          up.message.replies[-1][0] if up.message.replies else "")

    # ---------- الزرار
    kb = plus.owner_kb()
    flat = [getattr(b, "callback_data", "") for row in kb.inline_keyboard for b in row]
    check("زرار CSV الواجبات", "px:csvassign" in flat, flat)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات CSV الواجبات والإشعار ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
