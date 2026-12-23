#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار «هبدأ بإيه؟» و«مكاني في الفصل» (كوريو).

    python tests/next_class_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-nc-")
os.environ["DB_PATH"] = str(Path(TMP) / "nc.db")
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

    # ---------------- مكاني في الفصل
    txt = plus.class_text(UID)
    check("الفصل فاضي في الأول", "محدش خد نقاط" in txt, txt[:60])

    plus.note_event(UID, "xp", "quiz:30")
    plus.note_event(888, "xp", "quiz:50")
    plus.note_event(999, "xp", "quiz:10")

    pos = plus.class_position(UID)
    check("نقاطي 30", pos["mine"] == 30, pos)
    check("3 لاعبين نشطين", pos["players"] == 3, pos)
    check("مكاني #2", pos["rank"] == 2, pos)
    check("أعلى واحد 50", pos["top"] == 50, pos)

    txt = plus.class_text(UID)
    check("التكست فيه مكاني", "#2" in txt, txt[:200])
    check("التكست فيه نقاطي", "30 XP" in txt, txt[:200])
    check("التكست فيه المتوسط", "متوسط الفصل" in txt, txt[:200])
    check("فاضل نقاط للأول", "تبقى الأول" in txt, txt[:200])

    txt0 = plus.class_text(4242)
    check("طالب صفر مش في القايمة", "مش في القايمة" in txt0, txt0[:200])
    check("صفر مكانه None", plus.class_position(4242)["rank"] is None)

    plus._exec("UPDATE px_events SET ts='2020-01-01 00:00:00' WHERE user_id=999")
    pos = plus.class_position(UID)
    check("النقاط القديمة مش محسوبة", pos["players"] == 2, pos)

    # ---------------- هبدأ بإيه
    body, kb = plus.next_step_text(UID)
    check("العنوان موجود", "هبدأ بإيه" in body, body[:60])
    check("بيبدأ بتحدي اليوم", "تحدي اليوم" in body, body[:200])
    check("زرار التحدي", "px:daily" in kb_keys(kb), kb_keys(kb))

    for i in range(6):
        plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,due) VALUES(?,?,?,?)",
                   (UID, 1, i, plus.today().isoformat()))
    body, kb = plus.next_step_text(UID)
    check("المراجعة أولوية", "بطاقة مراجعة" in body, body[:200])
    check("زرار المراجعة", "px:srs" in kb_keys(kb), kb_keys(kb))

    plus._exec("DELETE FROM px_srs WHERE user_id=?", (UID,))
    plus._exec("INSERT OR REPLACE INTO px_daily(user_id,day,picked,done) VALUES(?,?,?,1)",
               (UID, plus.today().isoformat(), "[]"))
    plus._exec("INSERT INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,0)", (UID, 2, 0))
    body, kb = plus.next_step_text(UID)
    check("بيقترح تدريب على الضعف", "أكتر مستوى بتغلط فيه" in body, body[:220])
    check("زرار التدريب", "px:drill" in kb_keys(kb), kb_keys(kb))
    check("عدد الغلطات صح", "غلطة" in body, body[:220])

    # ---------------- الأزرار والأوامر موصولة
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:next"), ctx)
    check("زر px:next شغال", bool(SEEN) and "هبدأ بإيه" in SEEN[-1][1],
          SEEN[-1][1][:60] if SEEN else "مفيش رد")
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:class"), ctx)
    check("زر px:class شغال", bool(SEEN) and "مكاني في الفصل" in SEEN[-1][1],
          SEEN[-1][1][:60] if SEEN else "مفيش رد")

    up = FakeUpdate()
    await plus.cmd_next(up, ctx)
    check("أمر /next شغال", bool(up.message.replies) and "هبدأ بإيه" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "مفيش رد")
    up = FakeUpdate()
    await plus.cmd_class(up, ctx)
    check("أمر /class شغال", bool(up.message.replies) and "مكاني في الفصل" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "مفيش رد")

    # الزرار موجود في الرئيسية
    rows = plus.home_rows(UID)
    flat = []
    for row in rows:
        if isinstance(row, dict):
            flat.append(row.get("callback_data", ""))
        elif isinstance(row, (list, tuple)):
            for b in row:
                flat.append(getattr(b, "callback_data", ""))
        else:
            flat.append(getattr(row, "callback_data", ""))
    check("زرار هبدأ بإيه في الرئيسية", "px:next" in flat, flat[-8:])
    check("زرار مكاني في الفصل في الرئيسية", "px:class" in flat, flat[-8:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات «هبدأ بإيه» و«مكاني في الفصل» ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
