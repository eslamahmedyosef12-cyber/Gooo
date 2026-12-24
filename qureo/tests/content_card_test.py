#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار فحص المحتوى وكارت الطالب (كوريو).

    python tests/content_card_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-cc-")
os.environ["DB_PATH"] = str(Path(TMP) / "cc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
OWNER = 777
UID = 9801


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

    # ---------- فحص المحتوى على المحتوى الحقيقي
    problems, total = plus.content_audit()
    text = plus.content_check_text()
    check("الفحص رجع نتيجة", isinstance(total, int), total)
    check("النص فيه العنوان", "فحص محتوى المنهج" in text, text[:80])
    check("النص فيه عدد المستويات", "المستويات" in text, text[:200])
    if total == 0:
        check("مفيش مشاكل", "كل حاجة تمام" in text, text[:200])
    else:
        check("بيعرض مشاكل", "•" in text, text[:300])

    # ---------- كارت الطالب
    check("طالب مش موجود", "مفيش طالب" in plus.student_report_text(123456))

    db.register_user(UID, "طالب تجريبي", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(UID, "t", "طالب تجريبي")
    db.mark_lesson(UID, 2, 1)
    db.record_answer(UID, 2, 0, True, "س")
    db.record_answer(UID, 2, 1, False, "س")
    plus.create_assignment(2, 1, 3, (dt.date.today() + dt.timedelta(days=2)).isoformat())
    plus.set_exam_date(UID, (dt.date.today() + dt.timedelta(days=5)).isoformat())

    text = plus.student_report_text(UID)
    check("الكارت فيه الاسم", "طالب تجريبي" in text, text[:200])
    check("الكارت فيه الدروس", "دروس خلّصها" in text, text[:400])
    check("الكارت فيه الدقة", "50%" in text, text[:500])
    check("الكارت فيه الواجبات", "واجبات معلقة" in text, text[:600])
    check("الكارت فيه الامتحان", "امتحانه بعد" in text, text[:700])
    check("الكارت فيه أمر التشجيع", "/nudge" in text, text[-150:])

    # ---------- الأوامر والحماية
    up = FakeUpdate()
    await plus.cmd_contentcheck(up, FakeContext())
    check("أمر /contentcheck للمشرف", bool(up.message.replies) and "فحص محتوى" in up.message.replies[-1][0])
    up = FakeUpdate()
    await plus.cmd_card(up, FakeContext(args=[str(UID)]))
    check("أمر /card للمشرف", bool(up.message.replies) and "كارت الطالب" in up.message.replies[-1][0])
    up = FakeUpdate(user_id=UID)
    await plus.cmd_card(up, FakeContext(args=[str(UID)]))
    check("غير المشرف ممنوع", "للمشرف" in up.message.replies[-1][0])

    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأوامر متسجلة", any(c and "contentcheck" in c for c in handlers)
          and any(c and "card" in c for c in handlers))

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فحص المحتوى وكارت الطالب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
