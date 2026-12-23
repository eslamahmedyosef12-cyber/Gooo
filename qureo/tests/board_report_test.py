#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ترتيب النهارده وكشف نقاطي (كوريو).

    python tests/board_report_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-board-")
os.environ["DB_PATH"] = str(Path(TMP) / "b.db")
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
    for uid, name in ((UID, "يوسف"), (901, "سارة"), (902, "أحمد")):
        db.touch_student(uid, "u%d" % uid, name)
        db.register_user(uid, name, "g2", "")
    plus.set_pref(UID, "global", "quiet", "off")

    check("لوحة فاضية في الأول", "محدش خد نقاط" in plus.day_board_text(UID), plus.day_board_text(UID)[:60])

    plus.award(901, 50, "test")
    plus.award(902, 20, "test")
    plus.award(UID, 35, "test")
    rows = plus.day_xp_rows(10)
    check("الترتيب صح", [r[0] for r in rows] == [901, UID, 902], [r[0] for r in rows])
    check("النقاط صح", [r[1] for r in rows] == [50, 35, 20], [r[1] for r in rows])
    check("الأسماء ظاهرة", rows[0][2] == "سارة", rows[0])

    text = plus.day_board_text(UID)
    check("مكاني في اللوحة", "#2" in text and "إنت" in text, text[:200])
    check("الفارق للأول", "تبقى الأول" in text, text[-100:])
    check("ميداليات", "🥇" in text, text[:80])

    # كشف النقاط
    check("كشف فاضي", "لسه مجاوبتش" in plus.level_report_text(UID))
    db.record_answer(UID, 1, 0, True, "س")
    db.record_answer(UID, 1, 1, True, "س")
    db.record_answer(UID, 1, 2, False, "س")
    db.record_answer(UID, 2, 0, False, "س")
    db.record_answer(UID, 2, 1, False, "س")
    rows = plus.level_report_rows(UID)
    check("مستويين في الكشف", len(rows) == 2, rows)
    lv1 = [r for r in rows if r["level"] == 1][0]
    check("دقة المستوى ١", lv1["acc"] == 67 and lv1["n"] == 3, lv1)
    lv2 = [r for r in rows if r["level"] == 2][0]
    check("دقة المستوى ٢", lv2["acc"] == 0, lv2)
    text = plus.level_report_text(UID)
    check("الكشف فيه الإجمالي", "الإجمالي" in text and "دقة" in text, text[:120])
    check("أضعف المستويات", "أضعف" in text, text)
    check("أقوى مستوى", "أقوى" in text, text)

    for key in ("px:board", "px:report"):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:40] if SEEN else "")
    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها الترتيب", "px:board" in datas, datas)
    check("الرئيسية فيها الكشف", "px:report" in datas, datas)
    check("الشرح فيه /board", "/board" in plus.help_lines())
    check("الشرح فيه /report", "/report" in plus.help_lines())


ctx = None


def main():
    global ctx
    ctx = FakeContext()
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
