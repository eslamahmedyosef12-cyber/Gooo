#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كل شاشة في البوت بتفتح من غير استثناء: 17 مستوى × كل درس وتمرين وسؤال.

غير callback_test.py اللي بيجرب حالات مختارة، ده بيلف على كل مستوى وكل درس
وكل تمرين (حل + تلميح) وكل سؤال اختيار من متعدد وكل خيار فيه، ويتأكد إن كل
شاشة بترجّع نص مش فاضي ومش أطول من حد تيليجرام.

    python tests/all_screens_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-screens-")
os.environ["DB_PATH"] = str(Path(TMP) / "screens.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import bot  # noqa: E402
import content as C  # noqa: E402
import db  # noqa: E402

UID = 778
SEEN = []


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


class FakeMessage:
    def __init__(self, text="", uid=UID):
        self.text = text
        self.from_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def delete(self):
        return None

    async def reply_document(self, *a, **k):
        self.replies.append(("doc", None))


class FakeUpdate:
    def __init__(self, data=None, uid=UID):
        self.callback_query = FakeQuery(data, uid) if data is not None else None
        self.message = FakeMessage("", uid)
        self.effective_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.effective_message = self.message


def all_cases():
    cases = []
    for n in range(1, C.levels_count() + 1):
        d = C.level(n)
        cases += [f"lv:{n}", f"lfull:{n}:1"]
        for li, ls_ in enumerate(d["lessons"], start=1):
            cases.append(f"ls:{n}:{li}:0")
            for bi, b in enumerate(ls_["blocks"]):
                if b["t"] == "ex":
                    cases += [f"sol:{n}:{li}:{bi}", f"hint:{n}:{li}:{bi}"]
                if b["t"] == "ask" and b.get("answer", -1) >= 0:
                    for oi in range(max(1, len(b.get("options") or []))):
                        cases.append(f"ask:{n}:{li}:{bi}:{oi}")
        for qi, q in enumerate(d["quiz"]):
            cases.append(f"q:{n}:{qi}")
            for oi in range(len(q.get("options") or [])):
                cases.append(f"qa:{n}:{qi}:{oi}")
    return cases


async def run():
    db.init_db()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف", "الصف الثاني الثانوي", "")
    db.set_pin(UID, "4321")
    ctx = SimpleNamespace(user_data={}, bot=None, job_queue=None)
    bad = []
    cases = all_cases()
    for data in cases:
        before = len(SEEN)
        try:
            await bot.callback(FakeUpdate(data), ctx)
        except Exception as e:
            bad.append(f"{data}: {type(e).__name__}: {e}")
            continue
        if len(SEEN) == before:
            bad.append(f"{data}: مفيش رسالة اتبعتت")
            continue
        text = SEEN[-1][1]
        if not text.strip():
            bad.append(f"{data}: رسالة فاضية")
        elif len(text) > 4096:
            bad.append(f"{data}: الرسالة طويلة ({len(text)})")
    print(f"  اتراجعت {len(cases)} شاشة")
    assert not bad, f"{len(bad)} شاشة بايظة: {bad[:6]}"


if __name__ == "__main__":
    asyncio.run(run())
    print("✅ كل الشاشات في الـ17 مستوى بتفتح صح")
