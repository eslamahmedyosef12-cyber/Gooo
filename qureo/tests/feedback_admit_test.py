#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار اقتراحات المشرف وحد الاستخدام الموحّد (كوريو).

    python tests/feedback_admit_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-fb-")
os.environ["DB_PATH"] = str(Path(TMP) / "fb.db")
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
    def __init__(self, data, uid=UID):
        self.callback_query = FakeQuery(data, uid)
        self.effective_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")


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
    for uid, name in ((UID, "يوسف"), (501, "طالب تاني")):
        db.touch_student(uid, "u%d" % uid, name)
        db.register_user(uid, name, "g2", "")
        plus.set_pref(uid, "global", "quiet", "off")
    ctx = FakeContext()

    # الاقتراحات
    text = plus.feedback_text(UID)
    check("شاشة الاقتراحات", "اقتراحاتي" in text and "/suggest" in text, text[:80])
    ok, msg = plus.add_feedback(UID, "عايز قسم للمراجعة السريعة")
    check("اقتراح اتحفظ", ok and "شكرًا" in msg, msg)
    ok, msg = plus.add_feedback(UID, "قصير")
    check("اقتراح قصير مرفوض", not ok, msg)
    ok, msg = plus.add_feedback(UID, "ا" * 600)
    check("اقتراح طويل مرفوض", not ok, msg)
    plus.add_feedback(UID, "ملاحظة تانية")
    plus.add_feedback(UID, "ملاحظة تالتة")
    ok, msg = plus.add_feedback(UID, "رابع اقتراح")
    check("الحد اليومي", not ok and "الحد" in msg, msg)
    check("العدّاد", plus.feedback_today(UID) == 3, plus.feedback_today(UID))
    text = plus.feedback_text(UID)
    check("اقتراحاتي ظاهرة", "بعته قبل كده" in text, text[-160:])

    inbox = plus.feedback_inbox()
    check("صندوق المشرف فيه الاقتراحات", len(inbox) == 3, len(inbox))
    check("صندوق المشرف فيه الاسم", any(r.get("name") == "يوسف" for r in inbox), inbox[:1])
    panel = plus.feedback_panel()
    check("لوحة الاقتراحات", "الاقتراحات" in panel and "يوسف" in panel, panel[:100])
    check("بيتعلم كمقروء", plus._one("SELECT COUNT(*) n FROM px_feedback WHERE seen=0", ())["n"] == 0)

    # الأدمن بس يشوف الصندوق
    SEEN.clear()
    await plus.on_callback(FakeUpdate("px:inbox", 501), ctx)
    check("غير المشرف مرفوض", bool(SEEN) and "فقط" in SEEN[-1][1], SEEN[-1][1][:40] if SEEN else "")
    SEEN.clear()
    await plus.on_callback(FakeUpdate("px:inbox", UID), ctx)
    check("المشرف يشوف الصندوق", bool(SEEN) and "الاقتراحات" in SEEN[-1][1], SEEN[-1][1][:40] if SEEN else "")
    SEEN.clear()
    await plus.on_callback(FakeUpdate("px:feedback", UID), ctx)
    check("زر الاقتراح", bool(SEEN) and "اقتراحاتي" in SEEN[-1][1], SEEN[-1][1][:40] if SEEN else "")

    # admit: فحص واحد للفلاجز + الحد
    plus._hits.clear()
    allowed = 0
    for _ in range(plus.RATE_MAX + 3):
        ok2, _reason = plus.admit(9001)
        if ok2:
            allowed += 1
    check("الحد بيوقف", allowed <= plus.RATE_MAX, allowed)
    ok2, reason = plus.admit(9001)
    check("رسالة الهدوء", (not ok2) and ("هدوء" in reason or "استنى" in reason), reason)
    plus.set_ban(9002, True, "test")
    ok3, reason3 = plus.admit(9002)
    check("المحظور مرفوض", (not ok3) and "موقوف" in reason3, reason3)
    plus.set_ban(9002, False)
    plus._hits.clear()
    ok4, _ = plus.admit(9002)
    check("بعد فك الحظر بيعدي", ok4)

    # كاش التسجيل
    check("مسجل", plus.registered(UID) is True)
    check("غير مسجل", plus.registered(4242) is False)

    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها الاقتراح", "px:feedback" in datas, datas)
    check("الشرح فيه /suggest", "/suggest" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
