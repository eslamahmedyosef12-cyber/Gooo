#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار مسار الرتب وخريطة المذاكرة (كوريو).

    python tests/ranks_map_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rm-")
os.environ["DB_PATH"] = str(Path(TMP) / "rm.db")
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
    def __init__(self, data):
        self.callback_query = FakeQuery(data)
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")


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
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "")
    plus.set_pref(UID, "global", "quiet", "off")
    ctx = FakeContext()

    # مسار الرتب
    text = plus.ranks_text(UID)
    check("المسار فيه الرتبة", "مسار الرتب" in text, text[:60])
    check("المسار فيه كل الرتب", text.count("XP") >= len(plus.RANKS), text.count("XP"))
    check("المسار فيه الفاضي", "فاضل" in text, text[:160])
    plus.award(UID, 150, "test")
    text = plus.ranks_text(UID)
    check("بعد النقاط اتغيرت الرتبة", plus.rank_of(db.xp_of(UID))[0] in text or "رتبتك" in text,
          text[:80])
    check("علامة الإنجاز موجودة", "✅" in text, text[-200:])

    # خريطة المذاكرة
    rows = plus.activity_map(UID, 4)
    check("٤ أسابيع = ٢٨ يوم", len(rows) == 28, len(rows))
    check("كل يوم فيه تاريخ", all(r["day"] for r in rows))
    text = plus.activity_map_text(UID, 4)
    check("الخريطة فيها مربعات", "░" in text or "▁" in text, text[:80])
    check("الخريطة فيها ٤ صفوف", text.count("<code>") == 4, text.count("<code>"))
    check("الخريطة فيها الإجمالي", "أيام نشاط" in text, text[-160:])

    # نشاط حقيقي يظهر
    plus._exec("INSERT OR IGNORE INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
               (UID, 1, 999, plus.today().isoformat() + " 10:00:00"))
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (UID, "xp", "daily:40", plus.today().isoformat() + " 10:05:00"))
    rows = plus.activity_map(UID, 4)
    today_row = rows[-1]
    check("نشاط النهارده ظاهر", today_row["lessons"] == 1 and today_row["xp"] >= 40, today_row)
    text = plus.activity_map_text(UID, 4)
    check("النشاط دخل في الخريطة", "█" in text or "▅" in text or "▃" in text, text[:120])

    for key in ("px:map", "px:ranks"):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:40] if SEEN else "")
    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها الخريطة", "px:map" in datas, datas)
    check("الرئيسية فيها المسار", "px:ranks" in datas, datas)
    check("الشرح فيه /map", "/map" in plus.help_lines())
    check("الشرح فيه /ranks", "/ranks" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
