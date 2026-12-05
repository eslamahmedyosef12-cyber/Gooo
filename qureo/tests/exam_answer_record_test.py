# -*- coding: utf-8 -*-
"""غلطة الاختبار الشامل لازم تتسجل، عشان «راجع أخطائي» تلاقيها."""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-examrec-")
os.environ["DB_PATH"] = str(Path(TMP) / "rec.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import bot  # noqa: E402
import db  # noqa: E402

UID = 888777666
SENT = []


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
        SENT.append((self.data, text, reply_markup))


class FakeUpdate:
    def __init__(self, data, uid=UID):
        self.callback_query = FakeQuery(data, uid)
        self.message = SimpleNamespace(reply_text=self._noop, delete=self._noop)
        self.effective_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.effective_message = self.message

    async def _noop(self, *a, **k):
        return None


async def main():
    db.init_db()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف", "أولى ثانوي", "")
    db.set_pin(UID, "1234")
    import sqlite3

    con = sqlite3.connect(os.environ["DB_PATH"])
    con.execute("update students set last_level=9 where user_id=?", (UID,))
    con.commit()
    con.close()

    ctx = SimpleNamespace(user_data={}, bot=None, job_queue=None)
    await bot.callback(FakeUpdate("exam"), ctx)
    run = bot.load_run(UID)
    assert run and run["items"], "الاختبار مبدأش"
    lv, i = run["items"][run["pos"]]
    q = bot.C.level(lv)["quiz"][i]
    assert q["t"] == "mcq" and q.get("options"), "أول سؤال مش اختيار من متعدد"
    wrong_oi = next(k for k in range(len(q["options"])) if k != q["answer"])
    await bot.callback(FakeUpdate(f"qz:{wrong_oi}"), ctx)

    wrong = db.wrong_answers(UID, 50)
    assert (lv, i) in wrong, f"الغلطة مش متسجلة: {wrong} expected={(lv, i)}"
    amap = db.answer_map(UID, lv)
    assert amap.get(i) == 0, f"الإجابة متسجلتش: {amap}"
    print("✅ غلطة الاختبار الشامل بتتسجل في راجع أخطائي")


if __name__ == "__main__":
    asyncio.run(main())
