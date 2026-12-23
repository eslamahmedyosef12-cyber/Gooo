#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطة المراجعة للامتحان (كوريو).

    python tests/examplan_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-ep-")
os.environ["DB_PATH"] = str(Path(TMP) / "ep.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 777


class FakeMessage:
    def __init__(self, text=""):
        self.text = text
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def delete(self):
        return None


class FakeUpdate:
    def __init__(self, text=None):
        self.message = FakeMessage(text or "")
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")
        self.effective_message = self.message
        self.callback_query = None


class FakeBot:
    async def send_message(self, *a, **k):
        return SimpleNamespace(message_id=1)


class FakeContext:
    def __init__(self):
        self.bot = FakeBot()
        self.args = []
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
    db.touch_student(UID, "t", "طالب")

    # الطالب خلّص مستوى 1، ولسه في مستوى 2 — ومستواه 2 ضعيف (٢ صح من ٥)
    db.mark_lesson(UID, 1, 1)
    for i in range(1, 6):
        db.record_answer(UID, 2, i, i <= 2, "سؤال %d" % i)

    weak = plus.exam_weak_levels(UID)
    check("المستوى الضعيف اتحدد", any(w["lv"] == 2 for w in weak), weak)
    acc2 = next((w["acc"] for w in weak if w["lv"] == 2), None)
    check("دقة المستوى ٢ = 40%", acc2 is not None and abs(acc2 - 0.4) < 0.01, acc2)

    # من غير تاريخ امتحان: خطة ٧ أيام
    plan = plus.exam_plan(UID, rebuild=True)
    check("من غير امتحان الخطة ٧ أيام", len(plan["days"]) == 7, len(plan["days"]))
    check("كل يوم فيه مهمة", all(d["items"] for d in plan["days"]))
    check("أول يوم فيه مراجعة المستوى الضعيف",
          any(it.get("k") == "review" and it.get("lv") == 2 for it in plan["days"][0]["items"]),
          plan["days"][0]["items"])

    # بتاريخ امتحان بعد ١٠ أيام
    exam = dt.date.today() + dt.timedelta(days=10)
    plus.set_exam_date(UID, exam.isoformat())
    plan = plus.exam_plan(UID)
    check("الخطة اتبنت تاني على ١٠ أيام", len(plan["days"]) == 10, len(plan["days"]))
    check("الخطة مربوطة بتاريخ الامتحان", plan["exam"] == exam.isoformat(), plan.get("exam"))

    text = plus.examplan_text(UID)
    check("النص فيه العنوان", "خطة المراجعة" in text)
    check("النص فيه النهارده", "النهارده" in text)
    check("النص فيه دقة المستوى الضعيف", "40%" in text, text[:300])
    check("النص بيقول فاضل كام يوم", "10" in text)

    # تعليم النهارده
    done_text = plus.examplan_done(UID)
    d_count, t_count, pct = plus.examplan_progress(UID)
    check("النهارده اتسجل", d_count == 1 and t_count == 10, (d_count, t_count))
    check("النسبة اتظبطت", pct == 10, pct)
    check("النص فيه علامة تم", "✅" in done_text)
    again = plus.examplan_done(UID)
    check("مش بيتسجل مرتين", "متسجل خلاص" in again, again[:80])

    # إعادة البناء بتحافظ على اللي خلص
    plan = plus.exam_plan(UID, rebuild=True)
    check("إعادة البناء بتحافظ على الإنجاز", len(plan.get("done") or []) == 1, plan.get("done"))

    # تغيير تاريخ الامتحان بيغيّر الخطة
    plus.set_exam_date(UID, (dt.date.today() + dt.timedelta(days=3)).isoformat())
    plan = plus.exam_plan(UID)
    check("الخطة اتبنت على ٣ أيام", len(plan["days"]) == 3, len(plan["days"]))

    # الأمر نفسه (بعد التسجيل عشان الحماية)
    db.register_user(UID, "طالب", "أولى ثانوي", "معهد", "01000000000")
    ctx = FakeContext()
    up = FakeUpdate()
    await plus.cmd_examplan(up, ctx)
    check("أمر /examplan شغال", bool(up.message.replies) and "خطة المراجعة" in up.message.replies[-1][0],
          up.message.replies[-1][0][:80] if up.message.replies else "")

    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر متسجل في الهاندلرز", any(c and "examplan" in c for c in handlers), handlers[-5:])

    # زرار في شاشة الامتحان
    kb = plus.exam_kb(UID)
    flat = [getattr(b, "callback_data", "") for row in kb.inline_keyboard for b in row]
    check("زرار خطة المراجعة في شاشة الامتحان", "px:examplan" in flat, flat)

    # كل يوم فيه مهام لحد آخر يوم
    plan = plus.exam_plan(UID, rebuild=True)
    check("مفيش يوم فاضي", all(d["items"] for d in plan["days"]))

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة المراجعة للامتحان ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
