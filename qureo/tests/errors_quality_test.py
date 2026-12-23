#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار سجل الأخطاء وجودة الأسئلة للمشرف (كوريو).

    python tests/errors_quality_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-err-")
os.environ["DB_PATH"] = str(Path(TMP) / "err.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
OWNER = 777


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

    # ---------- سجل الأخطاء فاضي
    text = plus.errors_text()
    check("السجل بادئ فاضي", "مفيش أخطاء" in text, text[:80])

    # ---------- أخطاء متكررة
    plus.note_event(0, "error", "TimeoutError @ bot.py:120")
    plus.note_event(5, "error", "TimeoutError @ bot.py:120")
    plus.note_event(5, "error", "KeyError @ plus.py:88")
    plus.note_event(6, "xp", "10")  # مش خطأ
    rows = plus.error_rows()
    check("عدد الأخطاء ٣", len(rows) == 3, len(rows))
    text = plus.errors_text()
    check("السجل فيه النوع", "TimeoutError" in text, text[:300])
    check("السجل بيعد المتكرر", "2</b> مرة" in text, text[:400])
    check("السجل مش بيعد غير الأخطاء", "xp" not in text)
    check("السجل فيه أمر المسح", "clear" in text)

    # ---------- المسح
    msg = plus.clear_errors()
    check("المسح رجّع رسالة", "اتمسح" in msg, msg)
    check("السجل فضل فاضي", len(plus.error_rows()) == 0)

    # ---------- جودة الأسئلة
    for uid in (9001, 9002):
        with db.connection() as c:
            c.execute("INSERT OR REPLACE INTO students(user_id, username, full_name) VALUES(?,?,?)",
                      (uid, "s%d" % uid, "طالب %d" % uid))
    for i in range(3):
        db.record_answer(9001, 4, 2, False, "سؤال صعب")
        db.record_answer(9002, 4, 2, False, "سؤال صعب")
    db.record_answer(9001, 4, 5, False, "سؤال")
    db.record_answer(9002, 7, 1, False, "سؤال")

    text = plus.quality_text()
    check("جودة: العنوان", "جودة الأسئلة" in text, text[:80])
    check("جودة: أصعب سؤال", "م4 سؤال 2" in text, text[:300])
    check("جودة: عدد الطلاب", "2 طالب" in text, text[:300])
    check("جودة: مستوى محتاج مراجعة", "مستوى 4" in text, text[:500])

    # ---------- الأوامر والحماية
    up = FakeUpdate()
    await plus.cmd_errors(up, FakeContext())
    check("أمر /errors للمشرف", bool(up.message.replies) and "سجل أخطاء" in up.message.replies[-1][0])
    up = FakeUpdate()
    await plus.cmd_quality(up, FakeContext())
    check("أمر /quality للمشرف", bool(up.message.replies) and "جودة" in up.message.replies[-1][0])
    up = FakeUpdate(user_id=42)
    await plus.cmd_errors(up, FakeContext())
    check("غير المشرف ممنوع", "للمشرف" in up.message.replies[-1][0], up.message.replies[-1][0])

    kb = plus.owner_kb()
    flat = [getattr(b, "callback_data", "") for row in kb.inline_keyboard for b in row]
    check("زرار الأخطاء في لوحة المالك", "px:errors" in flat, flat)
    check("زرار الجودة في لوحة المالك", "px:quality" in flat, flat)

    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأوامر متسجلة", any(c and "errors" in c for c in handlers)
          and any(c and "quality" in c for c in handlers))

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سجل الأخطاء وجودة الأسئلة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
