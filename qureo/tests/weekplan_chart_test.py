#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطة الأسبوع والتقدم في صورة (كوريو).

    python tests/weekplan_chart_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-plan-")
os.environ["DB_PATH"] = str(Path(TMP) / "plan.db")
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


class FakeBot:
    def __init__(self):
        self.photos = []

    async def send_message(self, *a, **k):
        return SimpleNamespace(message_id=1)

    async def send_photo(self, chat_id, photo, caption=None, **kw):
        self.photos.append((chat_id, caption))
        try:
            photo.close()
        except Exception:  # noqa: BLE001
            pass
        return SimpleNamespace(message_id=2)


class FakeContext:
    def __init__(self):
        self.bot = FakeBot()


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

    # خطة الأسبوع
    rows = plus.week_plan_rows(UID, 7)
    check("الخطة فيها أيام", len(rows) == 7, len(rows))
    total = sum(len(chunk) for _d, chunk in rows)
    rem = plus.remaining_lessons(UID)
    check("الخطة بتغطي المنهج", total == min(len(rem), total) and total > 0, (total, len(rem)))
    check("الخطة بتبدأ من أول درس فاضل", rows[0][1] and rows[0][1][0][:2] == rem[0][:2],
          (rows[0][1][:1], rem[:1]))
    text = plus.week_plan_text(UID)
    check("نص الخطة فيه أيام", "خطة الأسبوع" in text and "/" in text, text[:60])
    kb = plus.week_plan_kb(UID)
    datas = [b.callback_data for r in kb.inline_keyboard for b in r]
    check("زر البدء من المستوى", any(d.startswith("lv:") for d in datas), datas)

    plus.set_exam_date(UID, (plus.today() + dt.timedelta(days=3)).isoformat())
    rows3 = plus.week_plan_rows(UID, 7)
    check("الخطة بتقصر على أيام الامتحان", len(rows3) == 3, len(rows3))
    plus.set_exam_date(UID, "")

    # التقدم في صورة
    for i, n in enumerate([1, 0, 2, 3, 1, 4, 2]):
        day = (plus.today() - dt.timedelta(days=6 - i)).isoformat()
        for k in range(n):
            plus._exec("INSERT OR IGNORE INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
                       (UID, 2, 30 + i * 5 + k, day + " 12:00:00"))
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (UID, "xp", "daily:%d" % (n * 10), day + " 12:30:00"))
    data = plus.daily_activity(UID, 7)
    check("٧ أيام في الرسم", len(data) == 7, len(data))
    check("دروس الأيام محسوبة", [l for _d, l, _x in data] == [1, 0, 2, 3, 1, 4, 2],
          [l for _d, l, _x in data])
    check("XP الأيام محسوب", [x for _d, _l, x in data] == [10, 0, 20, 30, 10, 40, 20],
          [x for _d, _l, x in data])

    path = str(Path(TMP) / "chart.png")
    ok = plus.progress_png(UID, path)
    check("الرسم اتعمل", ok and Path(path).exists() and Path(path).stat().st_size > 5000,
          Path(path).stat().st_size if Path(path).exists() else 0)
    from PIL import Image
    img = Image.open(path)
    check("مقاس الرسم", img.size == (1000, 640), img.size)

    SEEN.clear()
    await plus.on_callback(FakeUpdate("px:chart"), ctx)
    check("زر الرسم بيبعت صورة", bool(ctx.bot.photos) and "٧ أيام" in (ctx.bot.photos[-1][1] or ""),
          ctx.bot.photos[-1][1] if ctx.bot.photos else None)
    SEEN.clear()
    await plus.on_callback(FakeUpdate("px:weekplan"), ctx)
    check("زر خطة الأسبوع", bool(SEEN) and "خطة" in SEEN[-1][1], SEEN[-1][1][:40] if SEEN else "")
    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها الخطة", "px:weekplan" in datas, datas)
    check("الرئيسية فيها الرسم", "px:chart" in datas, datas)
    check("الشرح فيه /weekplan", "/weekplan" in plus.help_lines())
    check("الشرح فيه /chart", "/chart" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
