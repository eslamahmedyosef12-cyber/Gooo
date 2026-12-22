#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات النظام الجديد (plus.py) — من غير تيليجرام ومن غير إنترنت.

    python tests/plus_test.py
"""
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TMP = tempfile.mkdtemp(prefix="qureo-plus-")
os.environ["DB_PATH"] = str(Path(TMP) / "plus.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "999"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 4242


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def setup():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "tester", "طالب تجربة")
    db.register_user(UID, "يوسف تجربة", "g1", "مدرسة", "")
    st = db.get_student(UID) or {}
    check("طالب اتسجل", bool(db.get_registration(UID)))
    check("صف الطالب موجود", "user_id" in st)


def test_rank():
    print("\n[1] الرتب والنقاط")
    check("مبتدئ عند صفر", plus.rank_of(0)[0].endswith("مبتدئ"))
    check("الرتبة بتطلع مع XP", plus.rank_of(700)[0] != plus.rank_of(0)[0])
    before = db.xp_of(UID)
    plus.award(UID, 50, "test")
    check("XP اتزاد", db.xp_of(UID) == before + 50, db.xp_of(UID))
    check("نقاط الأسبوع اتزادت", plus.league_points(UID) >= 50, plus.league_points(UID))
    check("منع XP السلبي", plus.award(UID, 0, "test") == 0)


def test_daily():
    print("\n[2] تحدي اليوم")
    pick1 = plus.daily_pick(UID, "2026-12-22")
    pick2 = plus.daily_pick(UID, "2026-12-22")
    check("نفس اليوم = نفس الأسئلة", pick1 == pick2)
    check("٥ أسئلة", len(pick1) == 5, len(pick1))
    ok_q = all(plus.q_of(lv, qi) for lv, qi in pick1)
    check("كلهم اختيار من متعدد صالح", ok_q)
    text, kb = plus.daily_view(UID)
    check("نص التحدي فيه السؤال", "تحدي اليوم" in text)
    check("كيبورد فيه ٤ اختيارات", len(kb.inline_keyboard) >= 4, len(kb.inline_keyboard))
    # نجاوب صح على كل الأسئلة
    row = plus.daily_row(UID)
    picked = json.loads(row["picked"])
    for i in range(len(picked)):
        lv, qidx = picked[i]
        q = plus.q_of(lv, qidx)
        plus.daily_answer(UID, i, q["answer"])
    row = plus.daily_row(UID, create=False)
    check("التحدي اتقفل", bool(row and row.get("done")))
    xp_first = int(row.get("xp") or 0)
    check("مكافأة كاملة (5*10+30)", xp_first == 80, xp_first)
    check("مفيش مكافأة تانية", plus.finish_daily(UID, row["day"]) == 0)
    res = plus.daily_result_text(row)
    check("نتيجة التحدي 5/5", "5/5" in res)


def test_mock():
    print("\n[3] امتحان المحاكاة")
    text, kb = plus.mock_start(UID)
    check("امتحان بدأ", "امتحان محاكاة" in text)
    live = plus.mock_live(UID)
    check("محفوظ في الداتابيز", bool(live))
    picked = json.loads(live["picked"])
    check("١٠ أسئلة", len(picked) == 10, len(picked))
    deadline = dt.datetime.fromisoformat(live["deadline"])
    started = dt.datetime.fromisoformat(live["started"])
    check("المدة ١٠ دقايق", 590 <= (deadline - started).total_seconds() <= 610)
    for i in range(len(picked)):
        lv, qidx = picked[i]
        q = plus.q_of(lv, qidx)
        plus.mock_answer(UID, q["answer"])
    row = db.best_exam(UID, "mock")
    check("النتيجة اتسجلت", bool(row and row["n"] >= 1), row)
    check("الامتحان اتقفل", plus.mock_live(UID) is None)
    check("100% صح", int(round(row["p"])) == 100, row["p"] if row else None)


def test_srs():
    print("\n[4] بطاقات المراجعة")
    added = plus.srs_seed(UID, 6)
    check("بطاقات اتزرعت", added >= 1, added)
    due = plus.srs_due(UID)
    check("فيه بطاقات مستحقة", len(due) >= 1, len(due))
    card = due[0]
    q = plus.q_of(card["level"], card["qidx"])
    plus.srs_grade(UID, card["level"], card["qidx"], 1)
    row = plus._one("SELECT * FROM px_srs WHERE user_id=? AND level=? AND qidx=?",
                    (UID, card["level"], card["qidx"]))
    check("المراجعة اتأجلت", row["due"] > plus.today().isoformat(), row["due"])
    check("الفترة >= يوم", int(row["interval_days"]) >= 1, row["interval_days"])
    card2 = plus.srs_due(UID)[0]
    plus.srs_grade(UID, card2["level"], card2["qidx"], 0)
    row2 = plus._one("SELECT * FROM px_srs WHERE user_id=? AND level=? AND qidx=?",
                     (UID, card2["level"], card2["qidx"]))
    check("الصعب يرجع النهارده", row2["due"] == plus.today().isoformat(), row2["due"])
    check("lapses اتسجل", int(row2["lapses"]) >= 1)
    check("سؤال البطاقة صح", q is not None)


def test_freeze():
    print("\n[5] حماية السلسلة")
    plus._exec("UPDATE students SET streak=5, best_streak=5, last_active=? WHERE user_id=?",
               ((plus.today() - dt.timedelta(days=3)).isoformat(), UID))
    plus._exec("INSERT INTO px_freeze(user_id,freezes,used) VALUES(?,1,0) "
               "ON CONFLICT(user_id) DO UPDATE SET freezes=1", (UID,))
    streak, used = plus.checkin(UID)
    check("التجميد اتستهلك", used)
    check("السلسلة اتحفظت", streak >= 6, streak)
    row = plus.freeze_row(UID)
    check("رصيد التجميد قل", int(row["freezes"]) == 0, row["freezes"])
    db.add_xp(UID, 200)
    ok, msg = plus.buy_freeze(UID)
    check("شراء تجميد", ok, msg)
    check("XP اتخصم", db.xp_of(UID) > 0)


def test_guard():
    print("\n[6] الحدود ومكافحة الإساءة")
    plus._hits.pop(UID, None)
    allowed = 0
    for _ in range(plus.RATE_MAX + 5):
        if plus.guard(UID):
            allowed += 1
    check("الحد بيوقف الزيادة", allowed <= plus.RATE_MAX + 1, allowed)
    check("فيه سبب منع", bool(plus.blocked_reason(UID)), plus.blocked_reason(UID))
    plus.reset_strikes(UID)
    plus._exec("UPDATE px_flags SET muted_until=NULL WHERE user_id=?", (UID,))
    check("بعد التصفير مسموح", plus.blocked_reason(UID) is None)
    plus.set_ban(UID, True, "test")
    check("الحظر شغال", bool(plus.blocked_reason(UID)))
    plus.set_ban(UID, False, "test")
    check("فك الحظر", plus.blocked_reason(UID) is None)


def test_texts():
    print("\n[7] نصوص التقارير")
    check("تقرير الأسبوع", "تقرير آخر" in plus.week_text(UID))
    check("البطولة", "البطولة الأسبوعية" in plus.league_text(UID))
    check("لوحة المالك", "لوحة المالك" in plus.owner_panel())
    check("أزرار الرئيسية", len(plus.home_rows(UID)) >= 4)
    check("تذكيرات بترجع ليستة", isinstance(plus.nudge_targets(), list))
    check("قائمة الشهادات", isinstance(plus.cert_list(UID), list))
    rollover = plus.rollover_league()
    check("قفل الأسبوع بيرجع None أو نتيجة", rollover is None or isinstance(rollover, tuple))


def test_certificate():
    print("\n[8] الشهادات")
    data = C.level(1)
    for lesson in data["lessons"]:
        db.mark_lesson(UID, 1, lesson["n"])
    for i, q in enumerate(data["quiz"]):
        db.record_answer(UID, 1, i, True)
    check("المستوى اتأهل", plus.level_done(UID, 1))
    res = plus.issue_cert(UID, "level", "1")
    check("شهادة اتولدت", bool(res.get("text")))
    if res.get("image"):
        path = Path(res["image"])
        check("ملف الصورة موجود", path.exists() and path.stat().st_size > 8000,
              path.stat().st_size if path.exists() else "missing")
        print("     صورة الشهادة: %s" % path)
    else:
        print("     (رسم الصور مش متاح هنا — اتحادلت نسخة نصية)")
    res2 = plus.issue_cert(UID, "level", "5")
    check("مستوى مش متأهل بيترفض", res2.get("image") is None and "محتاجة" in res2.get("text", ""))


def main():
    setup()
    test_rank()
    test_daily()
    test_mock()
    test_srs()
    test_freeze()
    test_guard()
    test_texts()
    test_certificate()
    print("\n%d فشل" % len(FAILS))
    if FAILS:
        for f in FAILS:
            print(" - " + f)
        return 1
    print("كل اختبارات النظام الجديد نجحت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
