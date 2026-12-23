#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تحدي الصديق وفهرس المستويات (كوريو).

    python tests/duel_levels_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-duel-")
os.environ["DB_PATH"] = str(Path(TMP) / "d.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
SEEN = []
HOST = 777
GUEST = 555


class FakeQuery:
    def __init__(self, data, uid=HOST):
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
    def __init__(self, data, uid=HOST):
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
    for uid, name in ((HOST, "يوسف"), (GUEST, "سارة")):
        db.touch_student(uid, "u%d" % uid, name)
        db.register_user(uid, name, "g2", "")
        plus.set_pref(uid, "global", "quiet", "off")
    ctx = FakeContext()

    text, kb = plus.duel_create(HOST)
    row = plus.duel_active(HOST)
    check("تحدي اتعمل", bool(row) and row["state"] == "waiting", row)
    code = row["code"]
    check("الكود ٥ حروف", len(code) == 5 and code.isalnum(), code)
    check("الرسالة فيها الكود", code in text and "تحدي صديق" in text, text[:80])
    check("الأسئلة ٥", len(plus.json.loads(row["picked"])) == 5, row["picked"][:40])

    text, kb = plus.duel_create(HOST)
    check("مش بيعمل تحدي تاني", plus._one("SELECT COUNT(*) n FROM px_duel WHERE host=?", (HOST,))["n"] == 1,
          "اتعمل أكتر من واحد")

    text, kb = plus.duel_join(GUEST, code.lower())
    row = plus._one("SELECT * FROM px_duel WHERE code=?", (code,))
    check("الضيف دخل", int(row["guest"]) == GUEST and row["state"] == "live", row["guest"])
    text, kb = plus.duel_join(999, "ZZZZZ")
    check("كود غلط مرفوض", "الكود غلط" in text, text[:40])
    text, kb = plus.duel_join(HOST, code)
    check("صاحب الكود مش بينضم لنفسه", "بتاعك" in text, text[:40])

    # الهوست يجاوب صح كل مرة
    for i in range(5):
        row = plus.duel_active(HOST)
        picked = plus.json.loads(row["picked"])
        lv, qidx = picked[i]
        q = plus.q_of(lv, qidx)
        plus.duel_answer(HOST, int(q.get("answer", 0)))
    row = plus._one("SELECT * FROM px_duel WHERE code=?", (code,))
    host_score = sum(1 for v in plus.json.loads(row["host_answers"]).values() if v == 1)
    check("كل إجابات الهوست صح", host_score == 5, host_score)
    text, kb = plus.duel_result(HOST)
    check("مستنيين الضيف", "مستنيين" in text, text[:80])

    # الضيف يجاوب غلط — آخر إجابة بتطلع النتيجة على طول
    host_xp = db.xp_of(HOST)
    guest_xp = db.xp_of(GUEST)
    text = ""
    for i in range(5):
        row = plus.duel_active(GUEST)
        picked = plus.json.loads(row["picked"])
        lv, qidx = picked[i]
        q = plus.q_of(lv, qidx)
        right = int(q.get("answer", 0))
        res = plus.duel_answer(GUEST, (right + 1) % 4)
        text = res[0] if isinstance(res, tuple) else res
    check("النتيجة ظهرت", "نتيجة التحدي" in text and "خسرت" in text, text[:100])
    check("الكسبان خد ٢٠ XP", db.xp_of(HOST) == host_xp + plus.DUEL_WIN_XP,
          (host_xp, db.xp_of(HOST)))
    check("الخسران خد ٥ XP", db.xp_of(GUEST) == guest_xp + plus.DUEL_PLAY_XP,
          (guest_xp, db.xp_of(GUEST)))
    row = plus._one("SELECT * FROM px_duel WHERE code=?", (code,))
    check("التحدي اتقفل", row["state"] == "done", row["state"])

    # فهرس المستويات
    text = plus.levels_index_text(HOST)
    check("الفهرس فيه المستويات", "فهرس المستويات" in text and "م1" in text, text[:80])
    check("عدد المستويات", text.count("م%d" % 1) >= 1 and text.count("—") >= C.levels_count() - 2,
          text.count("—"))
    kb = plus.levels_index_kb(HOST)
    datas = [b.callback_data for r in kb.inline_keyboard for b in r]
    check("أزرار المستويات", "lv:1" in datas and "lv:2" in datas, datas[:5])
    check("زر التخصيص", "px:prefs" in datas, datas[-3:])

    for key in ("px:duelnew", "px:levels"):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:40] if SEEN else "")
    datas = [b.callback_data for r in plus.home_rows(HOST) for b in r]
    check("الرئيسية فيها تحدي صديق", "px:duelnew" in datas, datas)
    check("الرئيسية فيها الفهرس", "px:levels" in datas, datas)
    check("الشرح فيه /duel", "/duel" in plus.help_lines())
    check("الشرح فيه /levels", "/levels" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
