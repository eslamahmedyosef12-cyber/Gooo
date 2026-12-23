#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تذكير الواجبات وتفاصيل واجب واحد (كوريو).

    python tests/assign_reminder_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-aremind-")
os.environ["DB_PATH"] = str(Path(TMP) / "ar.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
OWNER = 777
S1, S2 = 9101, 9102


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
    for uid, name in ((S1, "أحمد"), (S2, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- من غير واجبات
    check("مفيش تذكيرات من غير واجبات", plus.assignment_reminders() == [])

    today = dt.date.today()
    # واجب تسليمه بكرة
    aid1, _ = plus.create_assignment(3, 1, 4, (today + dt.timedelta(days=1)).isoformat())
    rems = plus.assignment_reminders()
    check("تذكير قبل التسليم بيوم", len(rems) == 2, len(rems))
    check("التذكير بيقول فاضل يوم", any("فاضل يوم" in t for _u, t in rems), rems[0][1][:80])
    check("التذكير فيه التقدم", any("0</b> من <b>4" in t for _u, t in rems), rems[0][1][:200])

    # مفيش تكرار في نفس اليوم
    check("التذكير مش بيتكرر", plus.assignment_reminders() == [])

    # ---------- اللي خلّص مش بيوصله
    for i in range(1, 5):
        db.mark_lesson(S1, 3, i)
    aid2, _ = plus.create_assignment(4, 1, 2, (today + dt.timedelta(days=1)).isoformat())
    rems = plus.assignment_reminders()
    ids = [u for u, _t in rems]
    check("اللي خلّص الواجب القديم لسه بياخد تذكير الواجب الجديد", S1 in ids and S2 in ids, ids)

    # ---------- واجب معاده عدّى
    aid3, _ = plus.create_assignment(5, 1, 2, (today - dt.timedelta(days=1)).isoformat())
    rems = plus.assignment_reminders()
    check("تذكير واجب عدّى معاده", any("عدّى معاده" in t for _u, t in rems), [t[:40] for _u, t in rems])

    # ---------- واجب من غير تاريخ: مفيش تذكير
    aid4, _ = plus.create_assignment(6, 1, 2, "")
    before = len(plus.assignment_reminders())
    check("واجب من غير تاريخ مش بيبعت تذكير", before == 0, before)

    # ---------- تفاصيل واجب
    text = plus.assignment_detail_text(aid1)
    check("التفاصيل فيها رقم الواجب", "#%d" % aid1 in text, text[:80])
    check("التفاصيل فيها أحمد", "أحمد" in text, text[:300])
    check("التفاصيل فيها خلّصوا", "خلّصوا" in text, text[:300])
    text = plus.assignment_detail_text(9999)
    check("واجب مش موجود", "مفيش واجب" in text, text[:80])

    # ---------- الأمر show
    up = FakeUpdate()
    await plus.cmd_assign(up, FakeContext(args=["show", str(aid1)]))
    check("أمر /assign show", bool(up.message.replies) and "أحمد" in up.message.replies[-1][0],
          up.message.replies[-1][0][:120] if up.message.replies else "")

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تذكير الواجبات وتفاصيلها ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
