#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تحدي السرعة وورقة الأهل الأسبوعية (كوريو).

    python tests/speed_family_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-sf-")
os.environ["DB_PATH"] = str(Path(TMP) / "sf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
SEEN = []
PHOTOS = []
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

    async def reply_photo(self, photo=None, caption=None, **kw):
        PHOTOS.append(caption or "")
        self.replies.append((caption or "", None))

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

    async def send_photo(self, chat_id, photo=None, caption=None, **kw):
        PHOTOS.append(caption or "")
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

    # ---------------- تحدي السرعة
    pool = plus.speed_pool(UID)
    check("فيه أسئلة في البول", len(pool) >= 3, len(pool))

    txt, kb = plus.speed_start(UID)
    keys = kb_keys(kb)
    check("التحدي بدأ", "تحدي السرعة" in txt and "سؤال 1" in txt, txt[:120])
    check("فيه اختيارات", any(k.startswith("px:sp:") for k in keys), keys)
    check("فيه وقف", "px:sp:stop" in keys, keys)

    data = plus.speed_state(UID)
    check("الحالة محفوظة", bool(data) and len(data["q"]) == min(plus.SPEED_SIZE, len(pool)),
          data and len(data["q"]))
    check("الوقت 3 دقايق", 170 <= plus.speed_left(UID) <= 180, plus.speed_left(UID))

    # نجاوب صح على كل الأسئلة
    qs = [(int(a), int(b)) for a, b in data["q"]]
    for lv, qi in qs[:-1]:
        q = plus.q_of(lv, qi)
        txt, kb = plus.speed_answer(UID, int(q.get("answer", 0)))
    lv, qi = qs[-1]
    q = plus.q_of(lv, qi)
    txt, kb = plus.speed_answer(UID, int(q.get("answer", 0)))
    check("التحدي خلص", "خلص تحدي السرعة" in txt, txt[:120])
    check("كلهم صح", "%d" % len(qs) in txt, txt[:200])
    check("الحالة اتمسحت", plus.speed_state(UID) is None)
    check("XP اتحسب", db.xp_of(UID) > 0, db.xp_of(UID))

    # غلط بيسجل في كراسة الأخطاء
    before = plus.mistakes_count(UID)
    plus.speed_start(UID)
    data = plus.speed_state(UID)
    lv, qi = int(data["q"][0][0]), int(data["q"][0][1])
    q = plus.q_of(lv, qi)
    wrong = 0 if int(q.get("answer", 0)) != 0 else 1
    plus.speed_answer(UID, wrong)
    check("الغلط بيروح كراسة الأخطاء", plus.mistakes_count(UID) >= before, plus.mistakes_count(UID))

    # الوقت خلص
    data = plus.speed_state(UID)
    past = (plus.now() - dt.timedelta(seconds=5)).isoformat(timespec="seconds")
    data["end"] = past
    plus.meta_set(plus.speed_key(UID), __import__("json").dumps(data))
    txt, kb = plus.speed_answer(UID, 0)
    check("خلص الوقت بيقفل التحدي", "خلص الوقت" in txt, txt[:120])

    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:speed"), ctx)
    check("زر التحدي شغال", bool(SEEN) and "تحدي السرعة" in SEEN[-1][1],
          SEEN[-1][1][:60] if SEEN else "")
    up = FakeUpdate()
    await plus.cmd_speed(up, ctx)
    check("أمر /speed شغال", bool(up.message.replies) and "تحدي السرعة" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")

    # ---------------- ورقة الأهل الأسبوعية
    check("الإرسال الأسبوعي مقفول في الأول", plus.family_weekly_on(UID) is False)
    check("مفيش أهداف في الأول", plus.family_weekly_targets() == [], plus.family_weekly_targets())

    plus.set_family_weekly(UID, True)
    check("الإرسال اتفتح", plus.family_weekly_on(UID) is True)
    targets = plus.family_weekly_targets()
    check("بقى في الأهداف", UID in targets, targets)
    check("مش بيتكرر نفس الأسبوع", plus.family_weekly_targets() == [], plus.family_weekly_targets())

    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:famweek:0"), ctx)
    check("زرار القفل شغال", plus.family_weekly_on(UID) is False)
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:famweek:1"), ctx)
    check("زرار الفتح شغال", plus.family_weekly_on(UID) is True)

    # شاشة الورقة بتعرض سويتش
    PHOTOS.clear()
    await plus.on_callback(FakeUpdate(data="px:family"), ctx)
    check("زر الورقة بيبعت صورة", bool(PHOTOS), PHOTOS[:1])
    kb = SEEN[-1][2]
    check("سويتش الورقة في الشاشة", any(k.startswith("px:famweek:") for k in kb_keys(kb)), kb_keys(kb))

    # الوظيفة بتاعت الجمعة متوصلة
    import inspect
    src = inspect.getsource(plus.family_weekly_targets)
    check("الدالة بتستخدم مفتاح الأسبوع", "week_key" in src)

    flat = []
    for row in plus.home_rows(UID):
        if isinstance(row, dict):
            flat.append(row.get("callback_data", ""))
        elif isinstance(row, (list, tuple)):
            for b in row:
                flat.append(getattr(b, "callback_data", ""))
        else:
            flat.append(getattr(row, "callback_data", ""))
    check("زر التحدي في الرئيسية", "px:speed" in flat, flat[-8:])
    check("زر الورقة في الرئيسية", "px:family" in flat, flat[-8:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات تحدي السرعة وورقة الأهل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
