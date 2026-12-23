#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تحديد المستوى وتقرير الشهر (كوريو).

    python tests/place_month_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-pm-")
os.environ["DB_PATH"] = str(Path(TMP) / "pm.db")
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

    # تحديد المستوى
    text, kb = plus.place_start(UID)
    row = plus.place_row(UID)
    check("الاختبار بدأ", bool(row) and row["state"] == "live", row)
    picked = plus.json.loads(row["picked"])
    check("١٠ أسئلة", len(picked) == 10, len(picked))
    check("الأسئلة من مستويات مختلفة", len({p[0] for p in picked}) > 1, {p[0] for p in picked})
    check("السؤال ظاهر", "تحديد المستوى" in text, text[:60])
    buttons = [b for r in kb.inline_keyboard for b in r]
    check("أزرار إجابات", any(b.callback_data.startswith("px:pa:") for b in buttons),
          [b.callback_data for b in buttons][:4])

    # جاوب صح على الكل
    for i in range(10):
        row = plus.place_row(UID)
        picked = plus.json.loads(row["picked"])
        answers = plus.json.loads(row["answers"] or "{}")
        if len(answers) >= len(picked):
            break
        lv, qidx = picked[len(answers)]
        q = plus.q_of(lv, qidx)
        res = plus.place_answer(UID, int(q.get("answer", 0)))
        text = res[0] if isinstance(res, tuple) else res
    check("النتيجة ظهرت", "نتيجة تحديد المستوى" in text, text[:80])
    row = plus.place_row(UID)
    check("الاختبار اتقفل", row["state"] == "done", row["state"])
    check("مستوى مقترح", int(row["result"]) >= 1, row["result"])
    pos = db.get_student(UID) or {}
    check("البداية اتظبطت", int(pos.get("last_level") or 0) == int(row["result"]),
          (pos.get("last_level"), row["result"]))

    # كل غلط => مستوى ١
    UID2 = 902
    db.touch_student(UID2, "u", "طالب ٢")
    db.register_user(UID2, "طالب ٢", "g2", "")
    plus.place_start(UID2)
    for i in range(10):
        row = plus.place_row(UID2)
        picked = plus.json.loads(row["picked"])
        answers = plus.json.loads(row["answers"] or "{}")
        if len(answers) >= len(picked):
            break
        lv, qidx = picked[len(answers)]
        q = plus.q_of(lv, qidx)
        right = int(q.get("answer", 0))
        plus.place_answer(UID2, (right + 1) % 4)
    row = plus.place_row(UID2)
    check("كل غلط = مستوى ١", int(row["result"]) == 1, row["result"])

    # تقرير الشهر
    plus.award(UID, 40, "test")
    plus._exec("INSERT OR IGNORE INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
               (UID, 1, 501, plus.today().isoformat() + " 10:00:00"))
    db.record_answer(UID, 1, 0, True, "س")
    m = plus.month_report(UID)
    check("تقرير الشهر فيه دروس", m["lessons"] >= 1, m)
    check("تقرير الشهر فيه نقاط", m["xp"] >= 40, m["xp"])
    check("تقرير الشهر فيه أيام", m["days"] >= 1, m["days"])
    text = plus.month_text(UID)
    check("نص التقرير", "تقرير الشهر" in text and "XP" in text, text[:80])
    check("نص التقرير فيه توصية", any(w in text for w in ("منتظم", "متوسط", "ابدأ")), text[-80:])

    for key in ("px:place", "px:month", "px:pa:0"):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:40] if SEEN else "")
    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها تحديد المستوى", "px:place" in datas, datas)
    check("الرئيسية فيها تقرير الشهر", "px:month" in datas, datas)
    check("الشرح فيه /place", "/place" in plus.help_lines())
    check("الشرح فيه /month", "/month" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
