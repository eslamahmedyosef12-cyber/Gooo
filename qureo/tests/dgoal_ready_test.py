#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار هدف اليوم وجاهزية الامتحان (كوريو).

    python tests/dgoal_ready_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-goal-")
os.environ["DB_PATH"] = str(Path(TMP) / "g.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
SEEN = []
UID = 777


class FakeQuery:
    def __init__(self, data, uid=UID):
        self.data = data
        self.from_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.message = SimpleNamespace(delete=self._noop, reply_text=self._noop)

    async def _noop(self, *a, **k):
        return None

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **kw):
        SEEN.append((self.data, text, reply_markup))


class FakeUpdate:
    def __init__(self, data):
        self.callback_query = FakeQuery(data)
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")


class FakeContext:
    class Bot:
        async def send_message(self, *a, **k):
            return SimpleNamespace(message_id=1)

    def __init__(self):
        self.bot = self.Bot()


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "")
    plus.set_pref(UID, "global", "quiet", "off")
    ctx = FakeContext()

    # هدف اليوم
    check("الهدف الافتراضي ٣٠", plus.daily_goal(UID) == 30, plus.daily_goal(UID))
    check("مفيش XP لسه", plus.daily_xp(UID) == 0, plus.daily_xp(UID))
    plus.award(UID, 20, "test")
    check("XP اليوم محسوب", plus.daily_xp(UID) == 20, plus.daily_xp(UID))
    g = plus.goal_state(UID)
    check("نسبة الهدف", g["pct"] == 67 and not g["done"], g)
    text, kb = plus.daily_goal_text(UID)
    check("شاشة الهدف", "هدف اليوم" in text and "20/30" in text, text[:80])
    plus.award(UID, 15, "test")
    g = plus.goal_state(UID)
    check("الهدف اتحقق", g["done"] and g["pct"] == 100, g)
    check("رسالة التحقيق", "خلّصت هدفك" in plus.daily_goal_text(UID)[0])
    check("ضبط الهدف", plus.set_daily_goal(UID, 50) and plus.daily_goal(UID) == 50)
    check("حد أدنى", plus.set_daily_goal(UID, 1) and plus.daily_goal(UID) == 5)
    check("حد أقصى", plus.set_daily_goal(UID, 9000) and plus.daily_goal(UID) == 500)
    check("قيمة غلط", plus.set_daily_goal(UID, "كلام") is False)

    # الجاهزية
    r = plus.readiness(UID)
    check("جاهزية رقم", isinstance(r["score"], int) and 0 <= r["score"] <= 100, r)
    check("تغطية المنهج", 0 <= r["coverage"] <= 100, r["coverage"])
    text = plus.readiness_text(UID)
    check("نص الجاهزية", "جاهزيتي" in text and "%" in text, text[:80])

    db.record_answer(UID, 1, 0, True, "س")
    db.record_answer(UID, 1, 1, True, "س")
    db.record_answer(UID, 1, 2, False, "س")
    r2 = plus.readiness(UID)
    check("الدقة اتغيرت", r2["acc"] == 67 and r2["answers"] == 3, r2)
    check("الجاهزية بقت أعلى", r2["score"] >= r["score"], (r["score"], r2["score"]))
    plus.set_exam_date(UID, (plus.today() + dt.timedelta(days=3)).isoformat())
    r3 = plus.readiness(UID)
    check("أيام الامتحان", r3["days_left"] == 3, r3["days_left"])
    check("نص فيه الأيام", "فاضل" in plus.readiness_text(UID))

    for key in ("px:dgoal", "px:dgoal:50", "px:ready"):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:40] if SEEN else "")
    check("الهدف من الزر", plus.daily_goal(UID) == 50, plus.daily_goal(UID))
    datas = [b.callback_data for r_ in plus.home_rows(UID) for b in r_]
    check("الرئيسية فيها الهدف", "px:dgoal" in datas, datas)
    check("الرئيسية فيها الجاهزية", "px:ready" in datas, datas)
    check("الشرح فيه /dgoal", "/dgoal" in plus.help_lines())
    check("الشرح فيه /ready", "/ready" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
