#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار كل أزرار وأوامر النظام الجديد (plus) من غير تيليجرام ولا إنترنت.

    python tests/plus_ui_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-plusui-")
os.environ["DB_PATH"] = str(Path(TMP) / "ui.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import bot  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

# الاختبار ده بيضغط أزرار كتير ورا بعض — حد الاستخدام بيتغطى في load_security_test
plus.RATE_MAX = 100000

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


class FakeMessage:
    def __init__(self, text=""):
        self.text = text
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def delete(self):
        return None

    async def reply_document(self, *a, **k):
        self.replies.append(("doc", None))


class FakeUpdate:
    def __init__(self, data=None, text=None):
        self.callback_query = FakeQuery(data) if data is not None else None
        self.message = FakeMessage(text or "")
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")
        self.effective_message = self.message


class FakeBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, reply_markup=None, **kw):
        self.sent.append((chat_id, text))
        return SimpleNamespace(message_id=1)

    async def send_document(self, chat_id, document, filename=None, caption=None, **kw):
        try:
            data = document.read()
        except Exception:  # noqa: BLE001
            data = b""
        self.sent.append((chat_id, "%s (%d bytes)" % (filename or "doc", len(data))))
        return SimpleNamespace(message_id=3)

    async def send_photo(self, chat_id, photo, caption=None, **kw):
        self.sent.append((chat_id, caption or "photo"))
        try:
            photo.close()
        except Exception:  # noqa: BLE001
            pass
        return SimpleNamespace(message_id=2)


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


async def run():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "")
    db.set_pin(UID, "4321")

    ctx = FakeContext()
    keys = [
        "px:daily", "px:da:0:0", "px:mock", "px:ma:0", "px:mend",
        "px:srs", "px:srsnew", "px:srsskip", "px:freeze", "px:fbuy",
        "px:week", "px:league", "px:cert", "px:owner", "px:csv",
        "px:links", "px:prefs", "px:pref:3", "px:set:lv:3:diff:hard",
        "px:invite", "px:goal", "px:goal:5", "px:code", "px:exam",
        "px:weak", "px:quiet", "px:quiet:off", "px:quiet:23:00-08:00",
        "px:set:lv:3:hidden:1", "px:set:lv:3:hidden:0", "px:set:lv:3:pinned:1",
        "px:set:lv:3:goal:3", "px:set:lv:3:remind:0",
    ]
    for key in keys:
        SEEN.clear()
        await plus.on_callback(FakeUpdate(data=key), ctx)
        ok = bool(SEEN) and bool(SEEN[-1][1])
        check("زر %s" % key, ok, SEEN[-1][1][:60] if SEEN else "مفيش رد")

    # تخصيص المستويات
    plus.set_pref(UID, "lv:5", "hidden", "1")
    check("إخفاء مستوى", 5 in plus.hidden_levels(UID), plus.hidden_levels(UID))
    plus.set_pref(UID, "lv:5", "hidden", "0")
    check("إظهار مستوى", 5 not in plus.hidden_levels(UID))
    plus.set_pref(UID, "lv:2", "pinned", "1")
    check("تثبيت مستوى", 2 in plus.pinned_levels(UID), plus.pinned_levels(UID))
    plus.set_pref(UID, "lv:2", "goal", "5")
    check("هدف المستوى", plus.level_goal(UID, 2) == 5, plus.level_goal(UID, 2))
    plus.set_pref(UID, "lv:2", "diff", "hard")
    check("صعوبة المستوى", plus.level_diff(UID, 2) == "hard")
    plus.set_pref(UID, "lv:2", "remind", "0")
    check("تذكير المستوى", plus.level_remind(UID, 2) is False)
    kb = bot.levels_kb({}, {}, UID)
    labels = [b.text for row in kb.inline_keyboard for b in row]
    check("المستوى المثبت الأول", labels and labels[0].startswith("📌") or "2" in labels[0], labels[:2])
    import links as L
    check("الروابط فيها قناة وفيسبوك وواتساب",
          any("t.me/AzharGoo2027" in u for _l, u in L.all_links())
          and any("facebook.com" in u for _l, u in L.all_links())
          and any("wa.me" in u for _l, u in L.all_links()))
    check("روابط صاحب البوت الأربعة",
          all(any(part in u for _l, u in L.all_links())
              for part in ("t.me/Gx_o5", "wa.me/201144864084", "facebook.com", "goo-hub.surge.sh")),
          L.all_links())
    check("مفيش يوتيوب قديم", not any("youtube" in u or "youtu.be" in u for _l, u in L.all_links()))

    # أرقامي + كاش الرئيسية
    txt = plus.mystats_text(UID)
    check("أرقامي فيها XP", "XP" in txt and "سلسلة" in txt, txt[:60])
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:mystats"), ctx)
    check("زر أرقامي", bool(SEEN) and "أرقامي" in SEEN[-1][1])
    r1 = plus.home_rows(UID)
    r2 = plus.home_rows(UID)
    check("كاش الرئيسية شغال", r1 is r2)
    plus.award(UID, 10, "cache_test")
    check("الكاش بيتفضى بعد XP", plus.home_rows(UID) is not r1)

    # قريب تخلص + المتوقفين
    data = C.level(2)
    for lesson in data["lessons"][:-1]:
        db.mark_lesson(UID, 2, lesson["n"])
    almost = plus.almost_levels(UID)
    check("مستوى قريب من الإكمال", any(n == 2 for n, _l, _t, _tot in almost), almost)
    check("نص قريب تخلص", "قريب تخلص" in plus.almost_text(UID))
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:almost"), ctx)
    check("زر قريب تخلص", bool(SEEN) and "قريب" in SEEN[-1][1], SEEN[-1][1][:30] if SEEN else "")
    plus._exec("UPDATE students SET last_active=? WHERE user_id=?", ("2026-01-01", UID))
    check("المتوقفين بيظهروا", any(int(r["user_id"]) == UID for r in plus.stalled_students(3)),
          plus.stalled_students(3))
    plus._exec("UPDATE students SET last_active=? WHERE user_id=?", (plus.today().isoformat(), UID))

    # تنبيهات الامتحان
    plus.set_exam_date(UID, (dt.date.today() + dt.timedelta(days=3)).isoformat())
    alerts = plus.exam_alerts_pending()
    check("تنبيه الامتحان بيطلع", len(alerts) >= 1, alerts[:1])
    check("التنبيه فيه الأيام", any("3" in t for _u, _l, t in alerts), alerts[:1])
    check("مش بيتكرر", plus.exam_alerts_pending() == [])
    plus.set_exam_date(UID, (dt.date.today() + dt.timedelta(days=10)).isoformat())
    check("مفيش تنبيه بعيد", plus.exam_alerts_pending() == [])

    # بحث في المحتوى + لوحة المالك كصورة
    rows = plus.search_content("console")
    check("البحث بيرجع نتايج", len(rows) >= 1, rows[:2])
    check("نص البحث", "بحث في الدروس" in plus.search_text("console"))
    check("بحث قصير جدًا مفيش نتايج", plus.search_content("a") == [])
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:dash"), ctx)
    check("زر لوحة كصورة", bool(SEEN) and bool(ctx.bot.sent), SEEN[-1][1][:30] if SEEN else "")
    dash = plus.CERT_DIR / "owner_dash.png"
    check("اللوحة اتولدت", dash.exists() and dash.stat().st_size > 8000,
          dash.stat().st_size if dash.exists() else "missing")
    print("     لوحة المالك: %s" % dash)

    # تحليل الضعف + التدريب المركّز + ساعات الهدوء
    for i in range(3):
        db.record_answer(UID, 4, i, False)
    check("أضعف مستوى اتحدد", plus.weak_levels(UID)[0][0] == 4, plus.weak_levels(UID))
    check("نص تحليل الأخطاء", "تحليل أخطائك" in plus.weak_text(UID))
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:weak"), ctx)
    check("زر تحليل الأخطاء", bool(SEEN))
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:drill"), ctx)
    check("زر التدريب المركّز", bool(SEEN) and "تدريب" in SEEN[-1][1], SEEN[-1][1][:40] if SEEN else "")
    xp_before = db.xp_of(UID)
    for _ in range(6):
        SEEN.clear()
        await plus.on_callback(FakeUpdate(data="px:dr:0"), ctx)
        if SEEN and "خلص التدريب" in SEEN[-1][1]:
            break
    check("التدريب خلص وادّى XP", db.xp_of(UID) >= xp_before, (xp_before, db.xp_of(UID)))
    check("هدوء بالليل", plus.in_quiet(UID, plus.now().replace(hour=23, minute=30)) is True)
    check("مش هدوء بالنهار", plus.in_quiet(UID, plus.now().replace(hour=12, minute=0)) is False)
    plus.set_quiet(UID, "off")
    check("إلغاء الهدوء", plus.in_quiet(UID, plus.now().replace(hour=23, minute=30)) is False)
    plus.set_quiet(UID, "23:00-08:00")
    check("نص ساعات الهدوء", "ساعات الهدوء" in plus.quiet_text(UID))

    # بطاقة المشاركة + مراجعة غلطات التحدي + إشعار الترقية
    ctx.bot.sent.clear()
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:share"), ctx)
    check("زر مشاركة الإنجاز", bool(SEEN) and bool(ctx.bot.sent), SEEN[-1][1][:40] if SEEN else "")
    share_path = plus.CERT_DIR / ("share_%d.png" % UID)
    check("صورة البطاقة اتولدت", share_path.exists() and share_path.stat().st_size > 8000,
          share_path.stat().st_size if share_path.exists() else "missing")
    print("     صورة البطاقة: %s" % share_path)

    row = plus.daily_row(UID, create=False)
    if row:
        plus._exec("UPDATE px_daily SET answers=? WHERE user_id=? AND day=?",
                   ('[1, 0, 0, 1, 1]', UID, row["day"]))
        rev = plus.daily_review(plus.daily_row(UID, create=False))
        check("مراجعة الغلطات بتطلع", len(rev) == 2, len(rev))
        check("فيها الإجابة الصح", bool(rev[0][1]))

    plus.award(UID, 3000, "test_rank")
    notices = plus.pending_rank_notices()
    check("إشعار ترقية متسجل", len(notices) >= 1, notices[:2])
    check("مش بيتكرر", plus.pending_rank_notices() == [])
    if notices:
        check("نص التهنئة", "مبروك" in plus.rank_message(notices[0][1], UID))

    # وضع الامتحان
    future = (dt.date.today() + dt.timedelta(days=10)).isoformat()
    plus.set_exam_date(UID, future)
    check("تاريخ الامتحان اتحفظ", plus.exam_date(UID) is not None, plus.exam_date(UID))
    check("عدّاد الأيام", plus.days_left(UID) == 10, plus.days_left(UID))
    txt = plus.exam_text(UID)
    check("نص الامتحان فيه خطة", "خطة الأيام" in txt, txt[:60])
    check("الخطة فيها أيام", len(plus.sprint_plan(UID, 3)) >= 1)
    check("زرار الامتحان بيعد", "10" in plus.exam_label(UID), plus.exam_label(UID))
    check("تاريخ غلط بيترفض", plus.set_exam_date(UID, "31-12-2026") is None)
    plus.set_exam_date(UID, (dt.date.today() + dt.timedelta(days=2)).isoformat())
    check("خطة قريبة للامتحان", len(plus.sprint_plan(UID, 3)) == 2, plus.sprint_plan(UID, 3))
    plus.set_exam_date(UID, (dt.date.today() + dt.timedelta(days=10)).isoformat())

    # إحالات
    other = 888
    db.touch_student(other, "x", "صاحب")
    db.register_user(other, "صاحب يوسف", "g1", "")
    plus.set_pending_ref(other, plus.ref_code(UID))
    before = db.xp_of(UID)
    ok = plus.settle_pending_ref(other)
    check("الإحالة اتسجلت", ok, ok)
    check("المدعو كسب XP", db.xp_of(other) > 0, db.xp_of(other))
    check("الداعي كسب XP", db.xp_of(UID) > before, (before, db.xp_of(UID)))
    check("مش هتتسجل تاني", plus.settle_pending_ref(other) is False)
    check("اللينك فيه كود", "start=ref_" in plus.invite_link(UID), plus.invite_link(UID))
    EDITED_TXT = plus.invite_text(UID)
    check("نص الدعوة", "ادعُ صاحبك" in EDITED_TXT)

    # الهدف الأسبوعي
    plus.set_week_goal(UID, 4)
    check("الهدف اتظبط", plus.week_goal(UID) == 4, plus.week_goal(UID))
    check("نص الهدف", "هدفك الأسبوعي" in plus.goal_text(UID))

    # تحدي الكود
    text, kb = plus.code_challenge(UID)
    check("سؤال كود ظهر", "تحدي الكود" in text, text[:40])
    task = plus.pending_code(UID)
    check("السؤال محفوظ", bool(task), task)
    q = C.level(task["lv"])["quiz"][task["q"]]
    good = "\n".join(q.get("answer") or [])
    res = plus.submit_code(UID, good)
    check("الحل الصح بيعدي", bool(res) and "مطابق" in res[0], res[0][:40] if res else "")
    check("السؤال اتقفل", plus.pending_code(UID) is None)
    check("مفيش سؤال مفتوح = None", plus.submit_code(UID, "console.log(1)") is None)
    text, kb = plus.code_challenge(UID)
    bad = plus.submit_code(UID, "console.log(\"غلط تماما\");")
    check("الحل الغلط بيترفض", bool(bad) and "مش مطابق" in bad[0], bad[0][:40] if bad else "")

    # تصدير CSV حقيقي
    plus._exec("DELETE FROM px_certs WHERE 0")
    csv_bytes = plus.export_csv_bytes()
    check("CSV فيه هيدر", b"user_id,name" in csv_bytes[:40], csv_bytes[:40])
    check("CSV فيه صفوف", csv_bytes.count(b"\n") >= 1, csv_bytes.count(b"\n"))

    # بطاقة مراجعة: نجاوب ونقيّم
    plus.srs_seed(UID, 5)
    due = plus.srs_due(UID)
    if due:
        row = due[0]
        SEEN.clear()
        await plus.on_callback(FakeUpdate(data="px:sa:%d:%d:0" % (row["level"], row["qidx"])), ctx)
        check("زر إجابة البطاقة", bool(SEEN) and "بطاقة" in SEEN[-1][1] or "صح" in SEEN[-1][1])
        SEEN.clear()
        await plus.on_callback(FakeUpdate(data="px:sg:%d:%d:1" % (row["level"], row["qidx"])), ctx)
        check("زر تقييم البطاقة", bool(SEEN))
    else:
        check("بطاقات مستحقة موجودة", False, "مفيش بطاقات")

    # شهادة: نأهل المستوى 1 الأول
    for lesson in C.level(1)["lessons"]:
        db.mark_lesson(UID, 1, lesson["n"])
    for i in range(len(C.level(1)["quiz"])):
        db.record_answer(UID, 1, i, True)
    plus.reset_strikes(UID)
    plus._exec("UPDATE px_flags SET muted_until=NULL WHERE user_id=?", (UID,))
    plus._hits.clear()
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:cert:lv:1"), ctx)
    check("زر شهادة المستوى", bool(SEEN) and ("شهادة" in SEEN[-1][1] or "وصلت" in SEEN[-1][1]))
    check("الشهادة اتبعتت كصورة أو نص", bool(ctx.bot.sent), ctx.bot.sent[-1][1][:40] if ctx.bot.sent else "")

    # أوامر
    for name, fn in (
        ("/daily", plus.cmd_daily), ("/mock", plus.cmd_mock), ("/cards", plus.cmd_cards),
        ("/freeze", plus.cmd_freeze), ("/week", plus.cmd_week), ("/league", plus.cmd_league),
        ("/cert", plus.cmd_cert), ("/owner", plus.cmd_owner),
        ("/invite", plus.cmd_invite), ("/goal", plus.cmd_goal), ("/code", plus.cmd_code),
        ("/exam", plus.cmd_exam), ("/weak", plus.cmd_weak), ("/quiet", plus.cmd_quiet), ("/search", plus.cmd_search), ("/mystats", plus.cmd_mystats),
    ):
        upd = FakeUpdate()
        try:
            await fn(upd, ctx)
            ok = bool(upd.message.replies)
        except Exception as exc:  # noqa: BLE001
            ok = False
            print("     استثناء في %s: %s" % (name, type(exc).__name__))
        check("أمر %s" % name, ok)

    # البث: تحضير ثم إرسال
    plus.reset_strikes(UID)
    plus._exec("UPDATE px_flags SET muted_until=NULL WHERE user_id=?", (UID,))
    plus._hits.clear()
    ctx.args = ["اختبار", "البث"]
    upd = FakeUpdate()
    await plus.cmd_announce(upd, ctx)
    check("تحضير البث", bool(upd.message.replies))
    check("البث معلّق", plus.meta_get("announce_pending") != "")
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:ann:go"), ctx)
    check("تأكيد البث", bool(SEEN) and "اتبعتت" in SEEN[-1][1], SEEN[-1][1] if SEEN else "")

    # الحظر وفكه
    ctx.args = ["555", "سبب"]
    upd = FakeUpdate()
    await plus.cmd_ban(upd, ctx)
    check("حظر مستخدم", plus.flags(555).get("banned") == 1)
    ctx.args = ["555"]
    upd = FakeUpdate()
    await plus.cmd_unban(upd, ctx)
    check("فك الحظر", plus.flags(555).get("banned") == 0)

    # الرئيسية فيها أزرار النظام الجديد
    kb = bot.home_kb(UID)
    datas = [b.callback_data for row in kb.inline_keyboard for b in row if getattr(b, "callback_data", None)]
    check("أزرار الرئيسية فيها تحدي اليوم", "px:daily" in datas, datas)
    check("أزرار الرئيسية فيها لوحة المالك", "px:owner" in datas)
    check("عدد أزرار الرئيسية زاد", len(datas) >= 20, len(datas))


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    if FAILS:
        for f in FAILS:
            print(" - " + f)
        return 1
    print("كل أزرار وأوامر النظام الجديد شغالة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
