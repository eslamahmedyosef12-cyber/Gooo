#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات نظام البوت الخاص (yosefbot/plus.py) — من غير تيليجرام ولا إنترنت.

    python yosefbot/tests/plus_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-plus-")
os.environ["DATA_DIR"] = TMP

import plus  # noqa: E402

FAILS = []

SECTIONS = [
    {"k": "fiqh", "n": "الفقه", "emoji": "📗", "items": [
        {"t": "مراجعة الفقه كاملة", "p": 22, "pdf": "a.pdf", "video": ""},
        {"t": "الفقه ١ — الطهارة", "p": 10, "pdf": "b.pdf", "video": "http://v"},
        {"t": "الفقه ٢ — الصلاة", "p": 12, "pdf": "c.pdf", "video": ""},
    ]},
    {"k": "algebra", "n": "الجبر", "emoji": "📘", "items": [
        {"t": "الجبر ١ — الأعداد", "p": 9, "pdf": "d.pdf", "video": ""},
        {"t": "الجبر ٢ — المعادلات", "p": 11, "pdf": "e.pdf", "video": ""},
    ]},
]


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def reset():
    plus.save(json_state())


def json_state():
    import json

    st = json.loads(json.dumps(plus.DEFAULT))
    return st


def test_progress():
    print("\n[1] التقدم والنقاط")
    plus.update_sections(SECTIONS)
    st = plus.load()
    check("الحالة بتتحمل", isinstance(st, dict) and "items" in st)
    done, total, pct = plus.overall(st)
    check("البداية صفر", done == 0 and total == 5 and pct == 0, (done, total, pct))
    plus.mark("fiqh", "مراجعة الفقه كاملة", True)
    st = plus.load()
    done, total, pct = plus.overall(st)
    check("ملف اتسجل", done == 1 and pct == 20, (done, total, pct))
    check("XP زاد", int(st["xp"]) == 15, st["xp"])
    check("السلسلة بدأت", int(st["streak"]) == 1, st["streak"])
    check("الحفظ على القرص", Path(plus.STATE_PATH).exists())
    plus.mark("fiqh", "مراجعة الفقه كاملة", False)
    st = plus.load()
    check("التراجع شغال", plus.overall(st)[0] == 0)
    plus.mark("fiqh", "مراجعة الفقه كاملة", True)
    plus.mark("algebra", "الجبر ١ — الأعداد", True)


def test_plan_exams():
    print("\n[2] الخطة والامتحانات")
    plus.set_exam("fiqh", (dt.date.today() + dt.timedelta(days=3)).isoformat())
    plus.set_exam("algebra", (dt.date.today() + dt.timedelta(days=10)).isoformat())
    rows = plus.exam_rows()
    check("امتحانين متسجلين", len(rows) == 2, len(rows))
    check("الأقرب الأول", rows[0]["k"] == "fiqh", rows[0])
    check("عدّاد الأيام", rows[0]["days"] == 3, rows[0]["days"])
    items = plus.plan_items(3)
    check("الخطة فيها ٣", len(items) == 3, len(items))
    check("الخطة متكررش مكتمل", all(not plus.is_done(s, i["t"]) for s, _x, i in
                                    [(s, idx, plus.find_item(s, idx)) for s, idx, _t in items]))
    text = plus.plan_text()
    check("نص الخطة فيه أقرب امتحان", "أقرب امتحان" in text)
    check("نص الامتحانات", "امتحاناتي" in plus.exams_text())
    plus.set_exam("fiqh", "غير صالح")
    check("تاريخ غلط بيترفض", plus.exam_rows()[0]["k"] == "fiqh")


def test_find_saved():
    print("\n[3] البحث والمحفوظات")
    rows = plus.find("الصلاة")
    check("البحث لقى الملف", len(rows) == 1 and "الصلاة" in rows[0][2], rows)
    check("بحث فاضي", plus.find("") == [])
    check("بحث مفيش نتايج", plus.find("حاجة مش موجودة") == [])
    check("نص البحث", "نتائج البحث" in plus.find_text("الفقه"))
    on = plus.toggle_saved("algebra", "الجبر ٢ — المعادلات")
    check("حفظ", on)
    saved = plus.saved_items()
    check("قائمة المحفوظات", len(saved) == 1 and saved[0][0] == "algebra", saved)
    off = plus.toggle_saved("algebra", "الجبر ٢ — المعادلات")
    check("إلغاء الحفظ", not off and plus.saved_items() == [])


def test_review():
    print("\n[4] المراجعة المتباعدة")
    plus.mark("algebra", "الجبر ٢ — المعادلات", True)
    st = plus.load()
    k = plus.key("algebra", "الجبر ٢ — المعادلات")
    st["items"][k]["next"] = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    plus.save(st)
    due = plus.review_items(3)
    check("فيه مستحق للمراجعة", len(due) >= 1, len(due))
    gap = plus.mark_reviewed("algebra", "الجبر ٢ — المعادلات")
    check("المراجعة بتأجل", gap >= 3, gap)
    st = plus.load()
    rec = st["items"][k]
    check("next اتحدث", rec["next"] > dt.date.today().isoformat(), rec["next"])
    check("عدد المراجعات", int(rec["reviews"]) == 1, rec["reviews"])
    check("نص المراجعة", "مراجعة" in plus.review_text())


def test_focus():
    print("\n[5] التركيز")
    plus.focus_cancel()
    check("مفيش جلسة", plus.focus_state() is None)
    plus.focus_start(25)
    check("جلسة بدأت", plus.focus_state() is not None)
    check("الوقت لسه", 24 * 60 <= plus.focus_left() <= 25 * 60, plus.focus_left())
    check("نص الجلسة", "فاضل" in plus.focus_text())
    minutes = plus.focus_finish()
    st = plus.load()
    check("الدقايق اتسجلت", minutes == 25 and int(st["minutes"]) == 25, (minutes, st["minutes"]))
    check("XP التركيز", int(st["xp"]) >= 25)
    plus.focus_start(10)
    plus.focus_cancel()
    check("الإلغاء", plus.focus_state() is None)


def test_reminder():
    print("\n[6] التذكير")
    st = plus.load()
    st["remind"]["morning_on"] = False  # نقفل تذكير الصبح عشان نختبر المسائي
    plus.save(st)
    recent = (plus.now_local() - dt.timedelta(minutes=5)).strftime("%H:%M")
    plus.set_reminder(on=True, at=recent)
    note = plus.reminder_due()
    check("تذكير جه", bool(note) and "تذكير" in note)
    check("مش هيتكرر نفس اليوم", plus.reminder_due() is None)
    plus.set_reminder(on=False)
    plus._state_forget = None
    check("مقفول", plus.reminder_due() is None)
    plus.set_reminder(on=True, at="00:01")
    st = plus.load()
    st["last_remind"] = ""
    plus.save(st)
    check("تذكير قديم بقاله ساعات مبيتبعتش",
          plus.reminder_due(plus.now_local().replace(hour=23, minute=50)) is None)
    check("الوقت بتوقيت القاهرة", abs((plus.now_local() - dt.datetime.utcnow()).total_seconds() - 7200) < 7200)


def test_ui():
    print("\n[7] الأزرار والأوامر")
    keys = ["p:plan", "p:stats", "p:review", "p:saved", "p:exams", "p:focus",
            "p:findhint", "p:item:fiqh:1", "p:done:fiqh:1", "p:undo:fiqh:1",
            "p:save:fiqh:1", "p:rev:fiqh:1", "p:focus:start:15", "p:focus:done",
            "p:focus:cancel"]
    for k in keys:
        text, kb, doc = plus.handle_callback(k, SECTIONS)
        ok = bool(text) and isinstance(kb, dict)
        check("زر %s" % k, ok, (text or "")[:50])
    text, kb, doc = plus.handle_callback("p:item:fiqh:1", SECTIONS)
    check("زر الملف بيرجع الملف", doc == ("fiqh", 1), doc)
    check("كيبورد فيه خلصته", any("خلصته" in b["text"] or "رجّع" in b["text"]
                                  for row in kb["inline_keyboard"] for b in row))
    cmds = {
        "/plan": "خطة", "/stats": "إحصائياتي", "/find الفقه": "نتائج البحث",
        "/exams": "امتحاناتي", "/focus": "تركيز", "/remind": "التذكير",
        "/export": "جاهز",
    }
    for cmd, needle in cmds.items():
        res = plus.handle_command(cmd, SECTIONS)
        ok = bool(res) and (res[0] is None or needle in res[0] or res[2] == "export")
        check("أمر %s" % cmd, ok, (res[0] or "")[:50] if res else "None")
    res = plus.handle_command("/exam fiqh 2027-01-05", SECTIONS)
    check("أمر /exam", bool(res) and "امتحاناتي" in res[0])
    res = plus.handle_command("/exam fiqh clear", SECTIONS)
    check("مسح امتحان", bool(res))
    res = plus.handle_command("/find", SECTIONS)
    check("بحث من غير كلمة", bool(res) and "اكتب" in res[0])
    check("أمر غريب بيترجع None", plus.handle_command("مرحبا", SECTIONS) is None)
    check("قائمة الأزرار فيها خطة", any("خطة" in b["text"] for row in plus.menu_rows() for b in row))


def test_export():
    print("\n[8] التصدير")
    data = plus.export_csv()
    check("CSV فيه هيدر", b"subject,file" in data[:40], data[:40])
    check("CSV فيه صفوف", len(data.splitlines()) >= 6, len(data.splitlines()))
    check("الإحصائيات فيها المواد", "الفقه" in plus.stats_text())


def main():
    test_progress()
    test_plan_exams()
    test_find_saved()
    test_review()
    test_focus()
    test_reminder()
    test_ui()
    test_export()
    print("\n%d فشل" % len(FAILS))
    if FAILS:
        for f in FAILS:
            print(" - " + f)
        return 1
    print("كل اختبارات البوت الخاص نجحت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
