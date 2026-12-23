#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تحدي الفصل الجماعي وهدف الأسبوع (كوريو).

    python tests/classgoal_weekgoal_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cg-")
os.environ["DB_PATH"] = str(Path(TMP) / "cg.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
SEEN = []
UID = 777


class FakeQuery:
    def __init__(self, data):
        self.data = data
        self.from_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")
        self.message = SimpleNamespace(delete=self._noop, reply_text=self._noop)

    async def _noop(self, *a, **k):
        return None

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **kw):
        SEEN.append((self.data, text, reply_markup))


class FakeMessage:
    def __init__(self, text=""):
        self.text = text
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def delete(self):
        return None


class FakeUpdate:
    def __init__(self, data=None, text=None):
        self.callback_query = FakeQuery(data) if data is not None else None
        self.message = FakeMessage(text or "")
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")
        self.effective_message = self.message


class FakeBot:
    async def send_message(self, *a, **k):
        return SimpleNamespace(message_id=1)

    async def send_photo(self, *a, **k):
        return SimpleNamespace(message_id=2)

    async def send_document(self, *a, **k):
        return SimpleNamespace(message_id=3)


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


def kb_keys(kb):
    out = []
    for row in (getattr(kb, "inline_keyboard", None) or []):
        for b in row:
            out.append(getattr(b, "callback_data", ""))
    return out


async def run():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "")
    ctx = FakeContext()

    # ---------------- تحدي الفصل
    prog = plus.class_goal_progress()
    check("الهدف الأدنى 200", prog["target"] == 200, prog)
    check("مفيش نقاط في الأول", prog["total"] == 0, prog)
    check("التقدم صفر", prog["pct"] == 0, prog)

    txt, kb = plus.class_challenge_text(UID)
    check("عنوان تحدي الفصل", "تحدي الفصل الجماعي" in txt, txt[:60])
    check("النص فيه الهدف", "200 XP" in txt, txt[:200])
    check("النص فيه المتبقي", "محتاجين" in txt, txt[:300])

    plus.note_event(UID, "xp", "quiz:120")
    plus.note_event(801, "xp", "quiz:90")
    prog = plus.class_goal_progress()
    check("الهدف بقى 200 لطالبين", prog["target"] == 200, prog)
    check("المجموع 210", prog["total"] == 210, prog)
    check("الهدف اتحقق", prog["left"] == 0 and prog["pct"] == 100, prog)

    txt, kb = plus.class_challenge_text(UID)
    check("رسالة الوصول للهدف", "وصل الهدف" in txt, txt[:400])
    check("نصيبي في النص", "نصيبك" in txt, txt[:400])

    plus.note_event(802, "xp", "quiz:100")
    prog = plus.class_goal_progress()
    check("الهدف بيكبر مع الطلاب", prog["target"] == 300, prog)
    check("الهدف الجديد 300 والمجموع 310", prog["target"] == 300 and prog["total"] == 310, prog)
    check("زرار مكاني في الفصل", "px:class" in kb_keys(kb), kb_keys(kb))

    txt = plus.class_text(UID)
    check("هدف الفصل ظاهر في مكاني", "هدف الفصل" in txt, txt[-200:])

    check("أيام الأسبوع منطقية", 0 <= plus.week_days_left() <= 6, plus.week_days_left())

    # ---------------- هدف الأسبوع
    check("مفيش هدف في الأول", plus.week_goal(UID) == 0, plus.week_goal(UID))
    txt, kb = plus.week_goal_text(UID)
    check("شاشة الهدف بتقول حدد", "لسه ما حددتش" in txt, txt[:200])
    check("اختيارات الهدف", any(k.startswith("px:wgoal:") for k in kb_keys(kb)), kb_keys(kb))

    plus.set_week_goal(UID, 200)
    check("الهدف اتسجل", plus.week_goal(UID) == 200, plus.week_goal(UID))
    check("نقاطي الحالية", plus.week_xp(UID) == 120, plus.week_xp(UID))
    txt, kb = plus.week_goal_text(UID)
    check("النص فيه التقدم", "120 XP" in txt and "200 XP" in txt, txt[:300])
    check("النص فيه المتبقي اليومي", "في اليوم" in txt or "آخر يوم" in txt, txt[:400])
    check("مش متحقق لسه", plus.week_goal_hit(UID) is False)

    plus.note_event(UID, "xp", "quiz:100")
    check("الهدف اتحقق", plus.week_goal_hit(UID) is True)
    check("مش بيتكرر", plus.week_goal_hit(UID) is False)

    # الكول باكس
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:classgoal"), ctx)
    check("زر تحدي الفصل شغال", bool(SEEN) and "تحدي الفصل" in SEEN[-1][1],
          SEEN[-1][1][:60] if SEEN else "")
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:wgoal"), ctx)
    check("زر الهدف شغال", bool(SEEN) and "هدفي الأسبوع" in SEEN[-1][1],
          SEEN[-1][1][:60] if SEEN else "")
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:wgoal:300"), ctx)
    check("تغيير الهدف بالزرار", plus.week_goal(UID) == 300, plus.week_goal(UID))
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:wgoal:0"), ctx)
    check("إلغاء الهدف", plus.week_goal(UID) == 0, plus.week_goal(UID))

    up = FakeUpdate()
    await plus.cmd_weekgoal(up, ctx)
    check("أمر /weekgoal شغال", bool(up.message.replies) and "هدفي" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")
    up = FakeUpdate()
    await plus.cmd_classgoal(up, ctx)
    check("أمر /classgoal شغال", bool(up.message.replies) and "تحدي الفصل" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")

    flat = []
    for row in plus.home_rows(UID):
        if isinstance(row, dict):
            flat.append(row.get("callback_data", ""))
        elif isinstance(row, (list, tuple)):
            for b in row:
                flat.append(getattr(b, "callback_data", ""))
        else:
            flat.append(getattr(row, "callback_data", ""))
    check("زرار الهدف في الرئيسية", "px:wgoal" in flat, flat[-8:])
    check("زرار تحدي الفصل في الرئيسية", "px:classgoal" in flat, flat[-8:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تحدي الفصل وهدف الأسبوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
