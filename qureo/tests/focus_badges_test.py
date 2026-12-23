#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار جلسة المذاكرة (المؤقت) والأوسمة في Qureo — من غير تيليجرام ولا إنترنت.

    python tests/focus_badges_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-focus-")
os.environ["DB_PATH"] = str(Path(TMP) / "focus.db")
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
        self.sent = []

    async def send_message(self, chat_id, text, reply_markup=None, **kw):
        self.sent.append((chat_id, text))
        return SimpleNamespace(message_id=1)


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
    db.set_pin(UID, "4321")
    plus.set_pref(UID, "global", "quiet", "off")
    ctx = FakeContext()

    s = plus.focus_stats(UID)
    check("مفيش جلسات في الأول", s["today"] == 0 and s["total"] == 0, s)

    text, kb = plus.focus_start(UID, 25)
    row = plus.focus_row(UID)
    check("الجلسة اتسجلت", bool(row) and int(row["minutes"]) == 25, row)
    check("رسالة البداية", "25" in text and "15" in text, text[:60])
    check("زر إلغاء الجلسة", any("px:focus:off" == b.callback_data
                                 for r in kb.inline_keyboard for b in r))
    check("الوقت الفاضل", 20 <= plus.focus_left(UID) <= 26, plus.focus_left(UID))

    plus.focus_start(UID, 7)
    row = plus.focus_row(UID)
    check("مدة غريبة تتحول ٢٥", int(row["minutes"]) == 25, row["minutes"] if row else None)
    check("جلسة واحدة بس شغالة", len(plus._all(
        "SELECT * FROM px_focus WHERE user_id=? AND state='live'", (UID,))) == 1)

    past = (plus.now() - dt.timedelta(minutes=1)).isoformat(timespec="seconds")
    plus._exec("UPDATE px_focus SET ends=? WHERE state='live' AND user_id=?", (past, UID))
    xp_before = db.xp_of(UID)
    done = plus.focus_scan()
    check("الجلسة اتقفلت", len(done) == 1 and "خلصت" in done[0][1], done[0][1][:40] if done else "")
    check("XP اتحسب", db.xp_of(UID) == xp_before + 15, db.xp_of(UID))
    check("الدقايق اتسجلت", plus.focus_stats(UID)["today"] == 25, plus.focus_stats(UID))
    check("مفيش حساب تاني", plus.focus_scan() == [], "اتحسبت مرتين")
    check("XP ما اتضاعفش", db.xp_of(UID) == xp_before + 15, db.xp_of(UID))

    text, kb = plus.focus_start(UID, 45)
    check("جلسة ٤٥ بدأت", plus.focus_left(UID) > 40, plus.focus_left(UID))
    text, kb = plus.focus_cancel(UID)
    check("الإلغاء شغال", "قفلت" in text and plus.focus_row(UID) is None, text[:40])
    check("الإلغاء مفيش XP", db.xp_of(UID) == xp_before + 15, db.xp_of(UID))

    # ساعات الهدوء: الرسالة بتتأجل مش بتضيع
    plus.set_pref(UID, "global", "quiet", "00:00-23:59")
    plus.focus_start(UID, 25)
    plus._exec("UPDATE px_focus SET ends=? WHERE state='live' AND user_id=?", (past, UID))
    xp_q = db.xp_of(UID)
    check("هدوء: مفيش رسالة", plus.focus_scan() == [], "اتبعتت في الهدوء")
    check("هدوء: XP اتحسب", db.xp_of(UID) == xp_q + 15, db.xp_of(UID))
    plus.set_pref(UID, "global", "quiet", "off")
    later = plus.focus_scan()
    check("الرسالة وصلت بعد الهدوء", len(later) == 1 and "خلصت" in later[0][1],
          later[0][1][:40] if later else "مفيش")
    check("الرسالة مبتتكررش", plus.focus_scan() == [], "اتكررت")

    # الأوسمة
    got = {b["code"] for b in plus.badges_progress(UID) if b["got"]}
    check("لسه مفيش أوسمة", not got, got)
    plus._BADGE_CACHE.clear()
    plus.award(UID, 100, "test")
    got = {b["code"] for b in plus.badges_progress(UID) if b["got"]}
    check("وسام ١٠٠ XP اتفتح", "xp100" in got, got)
    notices = plus.pending_badge_notices()
    check("إشعار الوسام", bool(notices) and "١٠٠" in notices[0][1][0], notices)
    check("الإشعار مبيتكررش", plus.pending_badge_notices() == [], "اتكرر")

    text, kb = plus.badges_text(UID)
    check("شاشة الأوسمة", "أوسمتي" in text and "١٠٠ XP" in text, text[:60])
    prog = {b["code"]: b for b in plus.badges_progress(UID)}
    check("تقدم الوسام المفتوح كامل", prog["xp100"]["cur"] == prog["xp100"]["target"])
    check("وسام مقفول عنده تقدم",
          prog["xp500"]["cur"] == db.xp_of(UID) and prog["xp500"]["cur"] < 500,
          (prog["xp500"]["cur"], db.xp_of(UID)))

    plus._BADGE_CACHE.clear()
    plus.award(UID, 400, "test")
    got = {b["code"] for b in plus.badges_progress(UID) if b["got"]}
    check("وسام ٥٠٠ XP اتفتح", "xp500" in got, got)

    for key in ["px:focus", "px:badges", "px:focus:25", "px:focus:off"]:
        SEEN.clear()
        await plus.on_callback(FakeUpdate(key), ctx)
        check("زر %s" % key, bool(SEEN) and bool(SEEN[-1][1]), SEEN[-1][1][:50] if SEEN else "مفيش رد")

    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها جلسة مذاكرة", "px:focus" in datas, datas)
    check("الرئيسية فيها أوسمتي", "px:badges" in datas, datas)
    check("الشرح فيه /focus", "/focus" in plus.help_lines())
    check("الشرح فيه /badges", "/badges" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
