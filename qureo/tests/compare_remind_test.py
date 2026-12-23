#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار مقارنة الأسبوع والتذكير اليومي (كوريو).

    python tests/compare_remind_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-cmp-")
os.environ["DB_PATH"] = str(Path(TMP) / "cmp.db")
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


def seed(uid, days_ago, lessons, xp, answers=0, correct=0):
    day = (plus.today() - dt.timedelta(days=days_ago)).isoformat()
    for k in range(lessons):
        plus._exec("INSERT OR IGNORE INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
                   (uid, 1, 100 + days_ago * 10 + k, day + " 10:00:00"))
    if xp:
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (uid, "xp", "daily:%d" % xp, day + " 11:00:00"))
    for k in range(answers):
        plus._exec("INSERT OR IGNORE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
                   "VALUES(?,?,?,?,?)", (uid, 1, 500 + days_ago * 10 + k, 1 if k < correct else 0,
                                         day + " 12:00:00"))


async def run():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "")
    plus.set_pref(UID, "global", "quiet", "off")
    ctx = FakeContext()

    # مقارنة: الأسبوع ده أقوى
    seed(UID, 1, 2, 40, answers=4, correct=3)   # هذا الأسبوع
    seed(UID, 3, 1, 60)
    seed(UID, 8, 1, 10, answers=2, correct=0)   # الأسبوع اللي فات
    seed(UID, 10, 0, 10)
    this, last = plus.compare_rows(UID)
    check("دروس الأسبوع ده", this["lessons"] == 3, this)
    check("دروس الأسبوع اللي فات", last["lessons"] == 1, last)
    check("XP محسوب للفترتين", this["xp"] == 100 and last["xp"] == 20, (this["xp"], last["xp"]))
    check("أيام النشاط", this["days"] == 2 and last["days"] == 2, (this["days"], last["days"]))
    check("الدقة", this["acc"] == 75 and last["acc"] == 0, (this["acc"], last["acc"]))
    text = plus.compare_text(UID)
    check("نص المقارنة", "الأسبوع" in text and "⬆️" in text, text[:80])
    check("فيه نصيحة/حكم", any(w in text for w in ("أحسنت", "أهدى", "ركّز", "نفس المستوى")), text[-60:])

    # التذكير اليومي
    check("تذكير مش متظبط", plus.reminder_at(UID) == "", plus.reminder_at(UID))
    check("وقت غلط مرفوض", plus.set_reminder_at(UID, "25:99") is False)
    check("ضبط الوقت", plus.set_reminder_at(UID, "19:30") is True)
    check("الوقت محفوظ", plus.reminder_at(UID) == "19:30", plus.reminder_at(UID))
    text, kb = plus.reminder_text(UID)
    check("شاشة التذكير", "19:30" in text and "تذكيري" in text, text[:50])
    datas = [b.callback_data for r in kb.inline_keyboard for b in r]
    check("أزرار الأوقات", "px:remind:18:00" in datas and "px:remind:off" in datas, datas)

    plus.set_reminder_at(UID, "00:01")
    plus.meta_set("remind_sent:%d" % UID, "")
    targets = plus.reminder_targets()
    check("التذكير بيطلع بعد معاده", any(u == UID for u, _t, _k in targets), targets)
    check("التذكير مش بيتكرر", not any(u == UID for u, _t, _k in plus.reminder_targets()))
    plus.meta_set("remind_sent:%d" % UID, "")
    plus.set_pref(UID, "global", "quiet", "00:00-23:59")
    check("ساعات الهدوء بتوقف التذكير", not any(u == UID for u, _t, _k in plus.reminder_targets()))
    plus.set_pref(UID, "global", "quiet", "off")
    plus.set_reminder_at(UID, "off")
    plus.meta_set("remind_sent:%d" % UID, "")
    check("مقفول = مفيش تذكير", not any(u == UID for u, _t, _k in plus.reminder_targets()))

    # الأزرار
    plus.set_reminder_at(UID, "20:00")
    for key in ("px:compare", "px:remind", "px:remind:18:00", "px:remind:off"):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:40] if SEEN else "مفيش رد")
    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها مقارنة الأسبوع", "px:compare" in datas, datas)
    check("الرئيسية فيها تذكيري", "px:remind" in datas, datas)
    check("الشرح فيه /compare", "/compare" in plus.help_lines())
    check("الشرح فيه /remindme", "/remindme" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
