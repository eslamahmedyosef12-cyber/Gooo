#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار واجبات المشرف (/assign) وتقريرها و/homework للطالب (كوريو).

    python tests/assign_homework_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-assign-")
os.environ["DB_PATH"] = str(Path(TMP) / "assign.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
OWNER = 777
STUDENT = 9001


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
        self.effective_user = SimpleNamespace(id=user_id, username="t", first_name="طالب", full_name="طالب")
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
    db.register_user(STUDENT, "طالب", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(STUDENT, "t", "طالب")

    # ---------- مفيش واجبات
    text = plus.homework_text(STUDENT)
    check("من غير واجبات", "مفيش واجب" in text, text[:80])
    rep_text = plus.assign_report_text()
    check("تقرير فاضي بيشرح", "مفيش واجبات" in rep_text, rep_text[:80])

    # ---------- إنشاء واجب
    aid, msg = plus.create_assignment(2, 1, 4, "2027-01-10", "اقرأ الدرس")
    check("الواجب اتعمل", aid and msg == "تمام", (aid, msg))
    rows = plus.list_assignments()
    check("الواجب في القائمة", len(rows) == 1 and rows[0]["level"] == 2, rows)
    check("عدد دروس الواجب ٤", plus.assignment_lessons(rows[0]) == 4, plus.assignment_lessons(rows[0]))

    # ---------- تقدم الطالب
    done, total = plus.assignment_progress(STUDENT, rows[0])
    check("الطالب لسه مابدأش", done == 0 and total == 4, (done, total))
    db.mark_lesson(STUDENT, 2, 1)
    db.mark_lesson(STUDENT, 2, 2)
    done, total = plus.assignment_progress(STUDENT, rows[0])
    check("الطالب خلّص ٢", done == 2 and total == 4, (done, total))
    text = plus.homework_text(STUDENT)
    check("النص فيه الواجب", "مستوى 2" in text, text[:200])
    check("النص فيه التقدم", "2/4" in text, text[:300])
    check("النص فيه الملاحظة", "اقرأ الدرس" in text, text[:300])
    check("النص فيه التسليم", "01-10" in text, text[:300])

    # ---------- تقرير المشرف
    rep_text = plus.assign_report_text()
    check("التقرير فيه الواجب", "مستوى 2" in rep_text, rep_text[:200])
    check("التقرير فيه عدد اللي بدأوا", "بدأوا" in rep_text, rep_text[:300])

    # ---------- الطالب يخلص الواجب
    for i in range(3, 5):
        db.mark_lesson(STUDENT, 2, i)
    done, total = plus.assignment_progress(STUDENT, rows[0])
    check("الواجب اتخلص", done == 4 and total == 4, (done, total))
    text = plus.homework_text(STUDENT)
    check("النص بيقول خلّصت", "خلّصت كل الواجبات" in text, text[-200:])
    rep_text = plus.assign_report_text()
    check("التقرير بيعد اللي خلّصوا", "خلّصوا" in rep_text, rep_text[:300])

    # ---------- أمر المشرف
    up = FakeUpdate()
    await plus.cmd_assign(up, FakeContext(args=["3", "2-5", "2027-02-01"]))
    check("أمر /assign شغال", bool(up.message.replies) and "واجب جديد" in up.message.replies[-1][0],
          up.message.replies[-1][0] if up.message.replies else "")
    check("بقى فيه واجبين", len(plus.list_assignments()) == 2, len(plus.list_assignments()))

    up = FakeUpdate()
    await plus.cmd_assign(up, FakeContext(args=[]))
    check("من غير وسايط بيعرض التقرير", "تقرير الواجبات" in up.message.replies[-1][0])

    up = FakeUpdate()
    await plus.cmd_assign(up, FakeContext(args=["bad"]))
    check("إدخال غلط بيترفض", "اكتب كده" in up.message.replies[-1][0],
          up.message.replies[-1][0])

    up = FakeUpdate(user_id=STUDENT)
    await plus.cmd_assign(up, FakeContext(args=["1", "1-2"]))
    check("غير المشرف ممنوع", "للمشرف" in up.message.replies[-1][0])

    # ---------- الطالب: /homework
    up = FakeUpdate(user_id=STUDENT)
    await plus.cmd_homework(up, FakeContext())
    check("أمر /homework للطالب", bool(up.message.replies) and "واجباتك" in up.message.replies[-1][0],
          up.message.replies[-1][0][:80] if up.message.replies else "")

    # ---------- مسح واجب
    up = FakeUpdate()
    await plus.cmd_assign(up, FakeContext(args=["del", str(aid)]))
    check("مسح واجب", "اتمسح" in up.message.replies[-1][0], up.message.replies[-1][0])
    check("فضل واجب واحد", len(plus.list_assignments()) == 1, len(plus.list_assignments()))

    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأوامر متسجلة", any(c and "homework" in c for c in handlers)
          and any(c and "assign" in c for c in handlers))

    kb = plus.owner_kb()
    flat = [getattr(b, "callback_data", "") for row in kb.inline_keyboard for b in row]
    check("زرار الواجبات في لوحة المالك", "px:assigns" in flat, flat)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الواجبات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
