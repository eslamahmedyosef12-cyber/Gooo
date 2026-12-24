#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار زرار الواجبات في الرئيسية وملخص الواجبات للمشرف (كوريو).

    python tests/homework_home_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-hw-")
os.environ["DB_PATH"] = str(Path(TMP) / "hw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 9201
OWNER = 777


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


SEEN = []


class FakeUpdate:
    def __init__(self, data=None):
        self.callback_query = FakeQuery(data) if data is not None else None
        self.message = SimpleNamespace(reply_text=self._noop)
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")

    async def _noop(self, *a, **k):
        return None


class FakeBot:
    async def send_message(self, *a, **k):
        return SimpleNamespace(message_id=1)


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


def flat_home(uid):
    plus._HOME_CACHE.clear()
    out = []
    for row in plus.home_rows(uid):
        if isinstance(row, dict):
            out.append((row.get("text", ""), row.get("callback_data", "")))
        elif isinstance(row, (list, tuple)):
            for b in row:
                out.append((getattr(b, "text", ""), getattr(b, "callback_data", "")))
        else:
            out.append((getattr(row, "text", ""), getattr(row, "callback_data", "")))
    return out


async def run():
    db.init_db()
    plus.ensure()
    plus.assign_table()
    db.register_user(UID, "طالب", "أولى ثانوي", "معهد", "01000000000")
    db.touch_student(UID, "t", "طالب")

    # من غير واجبات
    home = flat_home(UID)
    check("الزرار موجود من غير عدد", any(cb == "px:homework" for _t, cb in home), home[-4:])
    check("مفيش عدّاد من غير واجبات", any(t.strip() == "📝 واجباتي" for t, _cb in home),
          [t for t, _c in home if "واجب" in t])
    check("ملخص فاضي من غير واجبات", plus.assignment_summary_line() == "")

    # واجبين
    a1, _ = plus.create_assignment(2, 1, 3, (dt.date.today() + dt.timedelta(days=3)).isoformat())
    a2, _ = plus.create_assignment(4, 1, 2, "")
    check("عدد الواجبات المعلقة ٢", plus.pending_assignments(UID) == 2, plus.pending_assignments(UID))
    home = flat_home(UID)
    check("العدّاد ظاهر", any("(2)" in t for t, _c in home), [t for t, _c in home if "واجب" in t])

    # خلّص واحد
    for i in range(1, 4):
        db.mark_lesson(UID, 2, i)
    check("بعد ما خلّص واحد فضل ١", plus.pending_assignments(UID) == 1, plus.pending_assignments(UID))
    home = flat_home(UID)
    check("العدّاد اتحدّث", any("(1)" in t for t, _c in home), [t for t, _c in home if "واجب" in t])

    # ملخص المشرف
    line = plus.assignment_summary_line()
    check("الملخص فيه عدد الواجبات", "2" in line, line)
    check("الملخص فيه الاستحقاقات", "من" in line and "استحقاق" in line, line)

    # الزرار بيفتح صفحة الواجبات
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:homework"), FakeContext())
    check("الزرار بيفتح الواجبات", bool(SEEN) and "واجباتك" in SEEN[-1][1],
          SEEN[-1][1][:80] if SEEN else "")

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات زرار الواجبات وملخصها ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
