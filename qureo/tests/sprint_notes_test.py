#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تحدي الستين ثانية وملاحظات الدروس (كوريو).

    python tests/sprint_notes_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-sprint-")
os.environ["DB_PATH"] = str(Path(TMP) / "sp.db")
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

    # التحدي
    text, kb = plus.sprint_start(UID)
    row = plus.sprint_live(UID)
    check("التحدي بدأ", bool(row) and row["state"] == "live", row)
    check("الوقت ٦٠ ثانية", 50 <= plus.sprint_left(UID) <= 60, plus.sprint_left(UID))
    check("سؤال ظاهر", "تحدي الستين" in text and "مستوى" in text, text[:60])
    buttons = [b for r in kb.inline_keyboard for b in r]
    check("أزرار إجابات", any(b.callback_data.startswith("px:sp:") for b in buttons),
          [b.callback_data for b in buttons][:4])
    check("زر وقف", any(b.callback_data == "px:spstop" for b in buttons))

    xp_before = db.xp_of(UID)
    answers = 0
    for _ in range(5):
        row = plus.sprint_live(UID)
        if not row:
            break
        picked = plus.json.loads(row["picked"])
        done = plus.json.loads(row["answers"] or "{}")
        if len(done) >= len(picked):
            break
        plus.sprint_answer(UID, 0)
        answers += 1
    row = plus.sprint_live(UID)
    check("الإجابات اتسجلت", row and len(plus.json.loads(row["answers"] or "{}")) == answers, answers)

    text, kb = plus.sprint_finish(UID)
    check("التحدي اتقفل", plus.sprint_live(UID) is None)
    check("نتيجة ظاهرة", "خلصت التحدي" in text and "صح" in text, text[:60])
    done_row = plus._one("SELECT * FROM px_sprint WHERE user_id=? AND state='done'", (UID,))
    check("النتيجة محفوظة", done_row and int(done_row["total"]) == answers, done_row)
    check("XP اتحسب", db.xp_of(UID) >= xp_before, (xp_before, db.xp_of(UID)))
    check("أفضل نتيجة", plus.sprint_best(UID) == int(done_row["score"]), plus.sprint_best(UID))

    # انتهاء الوقت
    plus.sprint_start(UID)
    past = (plus.now() - dt.timedelta(seconds=5)).isoformat(timespec="seconds")
    plus._exec("UPDATE px_sprint SET deadline=? WHERE state='live'", (past,))
    check("الوقت خلص بيقفل لوحده", plus.sprint_left(UID) == 0)
    text, kb = plus.sprint_view(UID)
    check("رسالة النهاية", "خلصت التحدي" in text, text[:40])

    # ملاحظات الدروس
    ok, msg = plus.add_level_note(UID, 3, "راجع الفصل التاني")
    check("إضافة ملاحظة", ok and "المستوى 3" in msg, msg)
    ok, msg = plus.add_level_note(UID, 999, "كلام")
    check("مستوى غلط مرفوض", not ok, msg)
    ok, msg = plus.add_level_note(UID, 3, "")
    check("ملاحظة فاضية مرفوضة", not ok, msg)
    rows = plus.notes_for(UID)
    check("الملاحظة محفوظة", len(rows) == 1 and "الفصل التاني" in rows[0]["body"], rows)
    check("ملاحظات المستوى", len(plus.notes_for(UID, 3)) == 1)
    text = plus.notes_text(UID)
    check("شاشة الملاحظات", "ملاحظاتي" in text and "الفصل التاني" in text, text[:60])
    ok, msg = plus.delete_level_note(UID, 3)
    check("مسح الملاحظات", ok and not plus.notes_for(UID), msg)

    for key in ("px:sprint", "px:sp:0", "px:spstop", "px:notes"):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:40] if SEEN else "مفيش رد")
    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها التحدي", "px:sprint" in datas, datas)
    check("الرئيسية فيها الملاحظات", "px:notes" in datas, datas)
    check("الشرح فيه /sprint", "/sprint" in plus.help_lines())
    check("الشرح فيه /note", "/note" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
