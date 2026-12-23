#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تفاعلي لكل أزرار البوت (من غير تيليجرام ولا إنترنت).

بيبني تحديثات وهمية ويمرّرها على نفس دوال المعالجة الحقيقية، ويتأكد إن كل زر
بيرجّع نص + كيبورد من غير استثناءات.

    python tests/callback_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cb-")
os.environ["DB_PATH"] = str(Path(TMP) / "cb.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"  # الاختبار بيلعب دور المشرف

import content as C  # noqa: E402
import bot  # noqa: E402
import db  # noqa: E402

FAILS = []
SEEN = []


class FakeQuery:
    def __init__(self, data, uid=777):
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
    def __init__(self, text="", uid=777):
        self.text = text
        self.from_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def delete(self):
        return None

    async def reply_document(self, *a, **k):
        self.replies.append(("doc", None))


class FakeUpdate:
    def __init__(self, data=None, text=None, uid=777):
        self.callback_query = FakeQuery(data, uid) if data is not None else None
        self.message = FakeMessage(text or "", uid) if data is None else FakeMessage("", uid)
        self.effective_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.effective_message = self.message


async def run():
    db.init_db()
    db.touch_student(777, "t", "طالب")
    db.register_user(777, "يوسف", "الصف الثاني الثانوي", "")
    db.set_pin(777, "4321")

    lvl1 = bot.C.level(1)
    ex_ls, ex_i, ask_ls, ask_i = 1, 0, None, None
    for li, ls_ in enumerate(lvl1["lessons"], start=1):
        for bi, b in enumerate(ls_["blocks"]):
            if b["t"] == "ex" and ex_ls == 1:
                ex_ls, ex_i = li, bi
            if b["t"] == "ask" and b.get("answer", -1) >= 0 and ask_i is None:
                ask_ls, ask_i = li, bi
    cases = [
        "home", "levels", "quizmenu", "progress", "editor", "resume",
        "lv:3", "ls:3:1:0", "ls:3:1:1", "ls:17:1:0",
        f"sol:1:{ex_ls}:{ex_i}", f"hint:1:{ex_ls}:{ex_i}",
        "quiz:2", "q:2:0", "qa:2:0:0", "qa:2:0:1", "qc:2:2", "qk:2:2:1",
        "quick:0", "unknown:thing", "login:hint",
        "sol:99:99:99", "ask:1:1:0:0",
        "badges", "top", "assist", "exam", "qs:2", "review", "plan",
    ]
    if ask_i is not None:
        cases.append(f"ask:1:{ask_ls}:{ask_i}:0")
    ctx = SimpleNamespace(user_data={}, bot=None, job_queue=None)
    for data in cases:
        before = len(SEEN)
        try:
            await bot.callback(FakeUpdate(data), ctx)
        except Exception as e:
            FAILS.append(f"{data}: {type(e).__name__}: {e}")
            continue
        if len(SEEN) == before:
            FAILS.append(f"{data}: مفيش رسالة اتبعتت")
        else:
            text, kb = SEEN[-1][1], SEEN[-1][2]
            if len(text) > 4096:
                FAILS.append(f"{data}: الرسالة طويلة ({len(text)})")
            if not text.strip():
                FAILS.append(f"{data}: رسالة فاضية")
    print(f"  ✅ اتجربت {len(cases)} شاشة")

    # اختبار سريع كامل: 3 أسئلة من الأول للآخر
    SEEN.clear()
    await bot.callback(FakeUpdate("qs:5"), ctx)
    for step in range(6):
        run = bot.load_run(777)
        if not run or run["pos"] >= len(run["items"]):
            break
        await bot.callback(FakeUpdate("qz:0"), ctx)
    await bot.callback(FakeUpdate("qzend"), ctx)
    if not SEEN or "خلصت الاختبار" not in SEEN[-1][1]:
        FAILS.append("الاختبار السريع مكملش صح")

    # الاختبار الشامل
    SEEN.clear()
    await bot.callback(FakeUpdate("exam"), ctx)
    run = bot.load_run(777)
    if not run or run["kind"] != "exam" or len(run["items"]) < 10:
        FAILS.append("الاختبار الشامل ما اتولّدش")
    for step in range(len(run["items"]) + 2):
        cur = bot.load_run(777)
        if not cur or cur["pos"] >= len(cur["items"]):
            break
        await bot.callback(FakeUpdate("qz:0"), ctx)
    await bot.callback(FakeUpdate("qzend"), ctx)
    if db.best_exam(777)["n"] != 1:
        FAILS.append("نتيجة الاختبار الشامل ما اتحفظتش")

    # المساعد
    txt, kb = bot.assist_answer("ازاي استخدم for")
    if "المستوى" not in txt:
        FAILS.append("المساعد مش لاقي for")
    txt2, _ = bot.assist_answer("NaN")
    if "NaN" not in txt2:
        FAILS.append("المساعد مش بيفسر NaN")
    ctx_ask = SimpleNamespace(user_data={}, bot=None, job_queue=None, args=["typeof"])
    await bot.cmd_ask(FakeUpdate(text="/ask typeof"), ctx_ask)
    ctx_ask.args = []
    await bot.cmd_ask(FakeUpdate(text="/ask"), ctx_ask)
    await bot.on_text(FakeUpdate(text="array"), ctx_ask)

    # الشارات والتقدم
    if "XP" not in bot.achievements_text(777) or "من الكورس" not in bot.progress_text(777):
        FAILS.append("نصوص الإنجازات/التقدم ناقصة")

    # أزرار كل الاختبارات لكل المستويات
    ok = 0
    for n in range(1, 18):
        total = len(bot.C.level(n)["quiz"])
        for i in range(total):
            try:
                kb = bot.quiz_kb(n, i)
                rows = kb.inline_keyboard
                assert rows, "كيبورد فاضي"
                for row in rows:
                    for b in row:
                        assert len(b.callback_data.encode()) <= 64, b.callback_data
                txt = bot.quiz_question_text(n, i)
                assert len(txt) < 4096, f"L{n}Q{i} طويل"
                ok += 1
            except Exception as e:
                FAILS.append(f"quiz L{n}Q{i}: {e}")
    print(f"  ✅ {ok} سؤال كيبوردهم ونصوصهم سليمة")

    # التسجيل: المحادثة كاملة
    ctx = SimpleNamespace(user_data={}, bot=None, job_queue=None)
    fresh = FakeUpdate(text="مريم", uid=888)
    await bot.reg_start(FakeUpdate(data="reg:start", uid=888), ctx)
    await bot.reg_name(fresh, ctx)
    await bot.reg_grade(FakeUpdate(data="grade:g2", uid=888), ctx)
    await bot.reg_school(FakeUpdate(text="الأزهر", uid=888), ctx)
    await bot.reg_pin(FakeUpdate(text="5566", uid=888), ctx)
    reg = db.get_registration(888)
    if not reg or reg["grade"] != "الصف الثاني الثانوي":
        FAILS.append("التسجيل من المحادثة فشل")
    if not db.check_login(reg["code"], "5566"):
        FAILS.append("PIN المسجل الجديد مش شغال")

    # الدخول من حساب تاني
    ctx2 = SimpleNamespace(user_data={}, bot=None, job_queue=None)
    db.touch_student(999, "n", "جهاز جديد")
    await bot.login_start(FakeUpdate(text="/login", uid=999), ctx2)
    await bot.login_code(FakeUpdate(text=reg["code"], uid=999), ctx2)
    await bot.login_pin(FakeUpdate(text="5566", uid=999), ctx2)
    if db.get_registration(999) is None or db.get_registration(888) is not None:
        FAILS.append("الدخول من حساب تاني منقلش الحساب")

    # تدريب الدرس: كل درس فيه تمارين لازم يفتح ويكون فيه كيبورد سليم
    practiced = 0
    for lv in range(1, C.levels_count() + 1):
        for ls in range(1, len(C.level(lv)["lessons"]) + 1):
            ex = bot.lesson_exercises(lv, ls)
            if not ex:
                continue
            for i in range(len(ex)):
                txt = bot.practice_text(lv, ls, i, {})
                kb = bot.practice_kb(lv, ls, i, {})
                if not txt or not kb.inline_keyboard:
                    FAILS.append(f"تدريب المستوى {lv} درس {ls} تمرين {i + 1} ناقص")
                practiced += 1
    if practiced < 150:
        FAILS.append(f"تمارين التدريب قليلة: {practiced}")

    # تعليم تمرين: done + review
    db.mark_exercise(888, 3, 2, bot.lesson_exercises(3, 2)[0][0], "done")
    if db.exercise_marks(888, 3, 2).get(bot.lesson_exercises(3, 2)[0][0]) != "done":
        FAILS.append("تعليم التمرين مش اتحفظ")
    summ = bot.practice_summary(888, 3, 2)
    if "حليتها" not in summ:
        FAILS.append("ملخص تدريب الدرس ناقص")

    # كل صفحة في كل درس: نصها مش طويل، وكيبوردها فيه طريقة خروج/تنقل
    pages = 0
    for lv_ in range(1, 18):
        for ls_ in range(1, len(C.level(lv_)["lessons"]) + 1):
            cards_ = bot.lesson_cards(lv_, ls_)
            if not cards_:
                FAILS.append(f"درس من غير صفحات: L{lv_}.{ls_}")
            for pg in range(len(cards_)):
                txt_, kb_, _, _ = bot.render_lesson(lv_, ls_, pg)
                pages += 1
                if len(txt_) > 4096:
                    FAILS.append(f"صفحة طويلة: L{lv_}.{ls_} ص{pg + 1} ({len(txt_)})")
                cbs = [b.callback_data for row in kb_.inline_keyboard for b in row]
                if not any(c in ("home", f"lv:{lv_}") or c.startswith(f"ls:{lv_}:{ls_}:") for c in cbs):
                    FAILS.append(f"صفحة من غير تنقل: L{lv_}.{ls_} ص{pg + 1}")
    print(f"  ✅ {pages} صفحة درس اتفحصت (طول + تنقل)")

    # مراجعة الأخطاء: الأسئلة الغلط ترجع في المراجعة وتتصحح
    db.record_answer(777, 1, 0, 0, "سؤال تجريبي 1")
    db.record_answer(777, 1, 1, 0, "سؤال تجريبي 2")
    wrong_before = set(db.wrong_answers(777, 50))
    if not wrong_before:
        FAILS.append("الأخطاء مش بتتسجل في wrong_answers")
    SEEN.clear()
    await bot.callback(FakeUpdate("review"), ctx)
    run = bot.load_run(777)
    if not run or run["kind"] != "review" or not run["items"]:
        FAILS.append("مراجعة الأخطاء ما بدأتش")
    else:
        reviewed = [tuple(x) for x in run["items"]]
        if not set(reviewed) <= wrong_before:
            FAILS.append("المراجعة فيها أسئلة مش من قائمة الأخطاء")
        for step in range(len(run["items"]) + 2):
            cur = bot.load_run(777)
            if not cur or cur["pos"] >= len(cur["items"]):
                break
            lv_, i_ = cur["items"][cur["pos"]]
            q_ = bot.C.level(lv_)["quiz"][i_]
            if q_.get("t") == "mcq" and q_.get("options"):
                await bot.callback(FakeUpdate(f"qz:{q_['answer']}"), ctx)
            else:
                await bot.callback(FakeUpdate("qzs"), ctx)
                await bot.callback(FakeUpdate("qzok:1"), ctx)
        await bot.callback(FakeUpdate("qzend"), ctx)
        if "مراجعة أخطائك" not in SEEN[-1][1]:
            FAILS.append("نتيجة مراجعة الأخطاء ناقصة")
        left = set(db.wrong_answers(777, 50))
        if left & set(reviewed):
            FAILS.append("الأسئلة اللي اتراجعت ما اتصححتش")
        if len(left) >= len(wrong_before):
            FAILS.append("عدد الأخطاء ما قلش بعد المراجعة")

    # زر «الدرس المرتبط»: لازم يفضل جوه نفس المستوى
    for lv in range(1, 18):
        for i in range(len(bot.C.level(lv)["quiz"])):
            t = bot.related_target(lv, i)
            if not t or t[1] != lv:
                FAILS.append(f"الدرس المرتبط برّه المستوى: L{lv}Q{i + 1} -> {t}")
                break
            row = bot.related_row(lv, i)
            if not row or len(row[0].callback_data.encode()) > 64:
                FAILS.append(f"زر الدرس المرتبط ناقص: L{lv}Q{i + 1}")
                break

    # بعد الاختبار: لستة الأخطاء + زر المراجعة
    SEEN.clear()
    await bot.callback(FakeUpdate("qs:5"), ctx)
    for _ in range(8):
        cur = bot.load_run(777)
        if not cur or cur["pos"] >= len(cur["items"]):
            break
        lv_, i_ = cur["items"][cur["pos"]]
        q_ = bot.C.level(lv_)["quiz"][i_]
        wrong_opt = next((k for k in range(len(q_["options"])) if k != q_["answer"]), 0)
        await bot.callback(FakeUpdate(f"qz:{wrong_opt}"), ctx)
    await bot.callback(FakeUpdate("qzend"), ctx)
    last_text, last_kb = SEEN[-1][1], SEEN[-1][2]
    if "غلطت في" not in last_text:
        FAILS.append("لستة الأخطاء مش ظاهرة بعد الاختبار")
    flat = [b.callback_data for row in last_kb.inline_keyboard for b in row]
    if "review" not in flat:
        FAILS.append("زر المراجعة مش موجود بعد الاختبار")

    # توقيت التذكير اليومي: 7م بتوقيت القاهرة = 5م UTC شتاءً
    import datetime as _dt
    from zoneinfo import ZoneInfo as _ZI

    t_utc = bot.daily_plan_time_utc(19, "Africa/Cairo")
    winter = _dt.datetime.combine(_dt.date(2026, 12, 15), t_utc, tzinfo=_dt.timezone.utc)
    if winter.astimezone(_ZI("Africa/Cairo")).hour != 19:
        FAILS.append(f"توقيت التذكير اليومي غلط: {t_utc}")

    # التذكير اليومي: تشغيل/إيقاف
    db.set_reminder(777, True)
    ctx_r = SimpleNamespace(user_data={}, bot=None, job_queue=None, args=["off"])
    await bot.cmd_reminder(FakeUpdate(text="/reminder off"), ctx_r)
    if db.reminder_on(777):
        FAILS.append("أمر /reminder off مش بيوقف التذكير")
    ctx_r.args = ["on"]
    await bot.cmd_reminder(FakeUpdate(text="/reminder on"), ctx_r)
    if not db.reminder_on(777):
        FAILS.append("أمر /reminder on مش بيرجّع التذكير")
    SEEN.clear()
    await bot.callback(FakeUpdate("remindoff"), ctx)
    if db.reminder_on(777) or not SEEN or "وقّفت التذكير" not in SEEN[-1][1]:
        FAILS.append("زر وقف التذكير مش شغال")
    db.set_reminder(777, True)

    # خطة النهارده
    SEEN.clear()
    await bot.callback(FakeUpdate("plan"), ctx)
    if not SEEN or "خطة النهارده" not in SEEN[-1][1]:
        FAILS.append("خطة النهارده مش بتطلع")
    plan = bot.plan_items(777)
    if not (1 <= len(plan) <= 3):
        FAILS.append(f"خطة النهارده عددها غلط: {len(plan)}")
    for kind, lv, ls, label, cb in plan:
        if not label or not cb:
            FAILS.append(f"عنصر خطة ناقص: {kind}")
    kb = bot.plan_kb(777)
    for row in kb.inline_keyboard:
        for b in row:
            if len(b.callback_data.encode()) > 64:
                FAILS.append("callback طويل في خطة النهارده")
    # التذكير اليومي: لازم يبعت للطلاب النشطين ومايقعش لو واحد حظر البوت
    class FakeBot:
        def __init__(self):
            self.sent = []
        async def send_message(self, uid, text, reply_markup=None):
            if uid == 888:
                raise bot.TelegramError("blocked")
            self.sent.append(uid)
    fake = FakeBot()
    recent = db.recent_students(7)
    if 777 not in recent:
        FAILS.append("recent_students مش راجع الطالب النشط")
    for uid in recent:
        try:
            await fake.send_message(uid, bot.plan_text(uid), reply_markup=bot.plan_kb(uid))
        except bot.TelegramError:
            pass
    if 777 not in fake.sent:
        FAILS.append("تذكير الخطة ما وصلش للطالب النشط")

    # لوحة المشرف
    await bot.cmd_admin(FakeUpdate(text="/admin"), ctx)
    adm = FakeUpdate(text="/admin")
    await bot.cmd_admin(adm, ctx)
    if not adm.message.replies or "لوحة المشرف" not in adm.message.replies[-1][0]:
        FAILS.append("لوحة المشرف مش بتطلع")
    stats = db.site_stats()
    if stats["students"] < 2 or stats["answers"] < 2:
        FAILS.append(f"إحصائيات المشرف ناقصة: {stats}")

    # بوابة التسجيل: مستخدم مش مسجل
    SEEN.clear()
    await bot.callback(FakeUpdate("levels", uid=555), ctx2)
    if not SEEN or "التسجيل" not in SEEN[-1][1]:
        FAILS.append("البوابة مانعتش المستخدم غير المسجل")


def main():
    asyncio.run(run())
    print()
    if FAILS:
        print(f"❌ {len(FAILS)} مشكلة:")
        for f in FAILS:
            print("   -", f)
        sys.exit(1)
    print("✅ كل أزرار البوت شغالة")


if __name__ == "__main__":
    main()
