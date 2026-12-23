#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار ربط النظام الجديد بالبوت الخاص (bot.py) من غير تيليجرام ولا إنترنت.

    python yosefbot/tests/bot_test.py
"""
import datetime as _dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-bot-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import bot  # noqa: E402
import plus  # noqa: E402

FAILS = []
SENT = []
EDITED = []
DOCS = []
ANSWERED = []


def fake_send(chat_id, text, keyboard=None, reply_to=None):
    SENT.append((chat_id, text, keyboard))
    return {"ok": True}


def fake_edit(chat_id, message_id, text, keyboard=None):
    EDITED.append((chat_id, message_id, text, keyboard))
    return {"ok": True}


def fake_doc(chat_id, item, caption, keyboard=None):
    DOCS.append((chat_id, caption, item.get("t"), keyboard))
    return {"ok": True}


def fake_answer(cb_id, text=None):
    ANSWERED.append((cb_id, text))
    return {"ok": True}


def fake_upload(method, fields, files, mime="application/pdf"):
    DOCS.append((fields.get("chat_id"), fields.get("caption"), list(files), mime))
    return {"ok": True}


bot.send = fake_send
bot.edit = fake_edit
bot.send_document = fake_doc
bot.answer_cb = fake_answer
bot.upload = fake_upload

OWNER = 7664967160
OTHER = 111

CATALOG = {
    "base": "https://example.com/",
    "updated": "2026-12-20T10:00:00",
    "count": {"pages": 100},
    "subjects": [
        {"k": "fiqh", "n": "الفقه", "emoji": "📗", "groups": [{"n": "", "items": [
            {"t": "مراجعة الفقه كاملة", "p": 22, "pdf": "a.pdf"},
            {"t": "الفقه ١ — الطهارة", "p": 10, "pdf": "b.pdf", "v": {"src": "http://v"}},
        ]}]},
        {"k": "algebra", "n": "الجبر", "emoji": "📘", "groups": [{"n": "", "items": [
            {"t": "الجبر ١ — الأعداد", "p": 9, "pdf": "d.pdf"},
        ]}]},
    ],
}


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def msg(text):
    return {"chat": {"id": OWNER}, "from": {"id": OWNER, "username": "y", "first_name": "يوسف"},
            "text": text, "message_id": 5}


def cb(data):
    return {"id": "cb1", "from": {"id": OWNER}, "data": data,
            "message": {"chat": {"id": OWNER}, "message_id": 9}}


def main():
    bot.apply_catalog(CATALOG, "test")
    check("الكتالوج اتحمل", len(bot.STATE["sections"]) >= 2, len(bot.STATE["sections"]))
    check("plus شايف المواد", len(plus.SECTIONS) >= 2, len(plus.SECTIONS))

    text = bot.menu_text()
    check("القائمة فيها إنجاز", "إنجازك" in text, text[:60])
    kb = bot.menu_keyboard()["inline_keyboard"]
    flat = [b["text"] for row in kb for b in row]
    check("أزرار الخطة في القائمة", any("خطة النهارده" in t for t in flat), flat[:4])
    check("أزرار المواد موجودة", any("الفقه" in t for t in flat))

    SENT.clear()
    bot.show_menu(OWNER)
    check("القائمة اتبعتت", bool(SENT))

    EDITED.clear()
    bot.show_section(OWNER, 9, "fiqh")
    check("قسم الفقه اتفتح", bool(EDITED))
    rows = EDITED[-1][3]["inline_keyboard"]
    check("ملف الفقه ظاهر", any("مراجعة الفقه" in b["text"] for r in rows for b in r))

    DOCS.clear()
    bot.send_item(OWNER, "fiqh", 0)
    check("الملف اتبعت", bool(DOCS), DOCS[:1])
    doc_kb = DOCS[-1][3]["inline_keyboard"]
    labels = [b["text"] for r in doc_kb for b in r]
    check("زر خلصته موجود", any("خلصته" in t for t in labels), labels)
    check("زر احفظ موجود", any("احفظ" in t for t in labels), labels)

    # روابطي + تخصيص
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
    EDITED.clear()
    bot.handle_callback(cb("p:links"))
    check("زر روابطي", bool(EDITED) and "المصري Goo" in EDITED[-1][2], EDITED[-1][2][:40] if EDITED else "")
    links_kb = EDITED[-1][3]["inline_keyboard"]
    check("أزرار اللينكات URLs", all("url" in b for row in links_kb[:-1] for b in row),
          links_kb[:2])
    EDITED.clear()
    bot.handle_callback(cb("p:prefs"))
    check("زر تخصيص", bool(EDITED) and "تخصيص" in EDITED[-1][2])
    bot.handle_callback(cb("p:pref:fiqh"))
    check("صفحة تخصيص مادة", "الهدف اليومي" in EDITED[-1][2], EDITED[-1][2][:40])
    bot.handle_callback(cb("p:set:fiqh:goal:2"))
    check("حفظ الهدف", plus.subject_goal("fiqh") == 2, plus.subject_goal("fiqh"))
    bot.handle_callback(cb("p:set:fiqh:diff:hard"))
    check("حفظ الصعوبة", plus.subject_diff("fiqh") == "hard")
    bot.handle_callback(cb("p:set:fiqh:remind:0"))
    check("قفل تذكير مادة", plus.subject_remind("fiqh") is False)
    bot.handle_callback(cb("p:set:fiqh:hide:1"))
    labels = [b["text"] for row in bot.menu_keyboard()["inline_keyboard"] for b in row]
    check("المادة المخفية مش في القائمة", not any("الفقه" in t for t in labels), labels[:6])
    bot.handle_callback(cb("p:set:fiqh:hide:0"))
    labels = [b["text"] for row in bot.menu_keyboard()["inline_keyboard"] for b in row]
    check("المادة رجعت للقائمة", any("الفقه" in t for t in labels))

    # تعليم ملف كمكتمل عبر الزر
    EDITED.clear()
    bot.handle_callback(cb("p:done:fiqh:0"))
    check("تعليم كمكتمل", plus.is_done("fiqh", "مراجعة الفقه كاملة"), plus.load()["items"])
    check("رسالة تأكيد", any("اتسجل" in row[2] for row in EDITED), EDITED[-1][2][:60] if EDITED else "")

    EDITED.clear()
    bot.show_section(OWNER, 9, "fiqh")
    rows = EDITED[-1][3]["inline_keyboard"]
    check("علامة ✅ في القسم", any(b["text"].startswith("✅") for r in rows for b in r),
          [b["text"] for r in rows for b in r][:3])

    EDITED.clear()
    bot.handle_callback(cb("p:stats"))
    check("زر الإحصائيات", bool(EDITED) and "إحصائياتي" in EDITED[-1][2], EDITED[-1][2][:40] if EDITED else "")

    EDITED.clear()
    bot.handle_callback(cb("p:plan"))
    check("زر الخطة", bool(EDITED) and "خطة" in EDITED[-1][2])

    EDITED.clear()
    bot.handle_callback(cb("p:focus"))
    check("زر التركيز", bool(EDITED) and "تركيز" in EDITED[-1][2])

    # ملاحظات
    EDITED.clear()
    bot.handle_callback(cb("p:note:fiqh:0"))
    check("طلب ملاحظة", bool(EDITED) and "ملاحظة" in EDITED[-1][2], EDITED[-1][2][:40] if EDITED else "")
    check("البوت مستني ملاحظة", plus.pending_note() is not None)
    SENT.clear()
    bot.handle_message(msg("افتكر قاعدة الطهارة"))
    check("الملاحظة اتحفظت", plus.get_note("fiqh", "مراجعة الفقه كاملة") == "افتكر قاعدة الطهارة",
          plus.get_note("fiqh", "مراجعة الفقه كاملة"))
    check("الانتظار اتفضى", plus.pending_note() is None)
    DOCS.clear()
    bot.send_item(OWNER, "fiqh", 0)
    check("الملاحظة بتظهر مع الملف", any("افتكر قاعدة الطهارة" in str(d[1]) for d in DOCS), DOCS[:1])
    SENT.clear()
    bot.handle_message(msg("/notes"))
    check("أمر /notes", bool(SENT) and "ملاحظاتي" in SENT[-1][1])

    # نسخة احتياطية
    payload = plus.backup_bytes()
    check("النسخة الاحتياطية JSON", b"progress" in payload and b"notes" in payload, payload[:40])
    DOCS.clear()
    bot.handle_message(msg("/backup"))
    check("أمر /backup بيبعت ملف", bool(DOCS), DOCS[:1])
    check("الملف json", any(d[3] == "application/json" for d in DOCS), DOCS[:1])

    # نسبة المادة في القسم + تحذير الغياب في تذكير الصباح
    EDITED.clear()
    bot.show_section(OWNER, 9, "fiqh")
    check("نسبة المادة في القسم", "%" in EDITED[-1][2] and "خلصت" in EDITED[-1][2],
          EDITED[-1][2][:60])
    st_ = plus.load()
    st_["last_active"] = (plus.now_local().date() - _dt.timedelta(days=3)).isoformat()
    st_["remind"] = {"on": True, "time": "23:59",
                     "morning": (plus.now_local() - _dt.timedelta(minutes=5)).strftime("%H:%M"),
                     "morning_on": True, "last_morning": ""}
    st_["last_morning"] = ""
    plus.save(st_)
    note = plus.reminder_due()
    check("تحذير الغياب في الصباح", bool(note) and "بقالك" in note, (note or "")[:60])

    # ملخص المادة + تنبيه الامتحان
    info = plus.subject_summary("fiqh")
    check("ملخص المادة", bool(info) and info["total"] >= 1, info)
    EDITED.clear()
    bot.handle_callback(cb("p:subj:fiqh"))
    check("زر ملخص المادة", bool(EDITED) and "الفقه" in EDITED[-1][2], EDITED[-1][2][:40] if EDITED else "")
    SENT.clear()
    bot.handle_message(msg("/subject fiqh"))
    check("أمر /subject", bool(SENT) and "الفقه" in SENT[-1][1])
    plus.set_exam("algebra", (_dt.date.today() + _dt.timedelta(days=1)).isoformat())
    alerts = plus.exam_alerts_pending()
    check("تنبيه امتحان بكرة", any("بكرة" in a for a in alerts), alerts)
    check("مش بيتكرر", plus.exam_alerts_pending() == [])

    # إحصاء الأسبوع + بحث في الملاحظات
    plus.add_note("algebra", "الجبر ١ — الأعداد", "كلمة سر البحث: تفاضل")
    check("البحث بيلاقي في الملاحظات", any("الجبر ١" in t for _s, _i, t in plus.find("تفاضل")),
          plus.find("تفاضل"))
    EDITED.clear()
    bot.handle_callback(cb("p:weekstats"))
    check("زر آخر ٧ أيام", bool(EDITED) and "آخر ٧ أيام" in EDITED[-1][2],
          EDITED[-1][2][:40] if EDITED else "")
    SENT.clear()
    bot.handle_message(msg("/weekstats"))
    check("أمر /weekstats", bool(SENT) and "آخر ٧ أيام" in SENT[-1][1])

    # النهارده (كل حاجة في رسالة) + تذكير الصباح
    EDITED.clear()
    bot.handle_callback(cb("p:today"))
    check("زر النهارده", bool(EDITED) and "النهارده" in EDITED[-1][2], EDITED[-1][2][:40] if EDITED else "")
    SENT.clear()
    bot.handle_message(msg("/today"))
    check("أمر /today", bool(SENT) and "النهارده" in SENT[-1][1])
    plus.set_reminder(on=True, morning=(plus.now_local() - _dt.timedelta(minutes=5)).strftime("%H:%M"))
    st_ = plus.load()
    st_["last_morning"] = ""
    st_["last_remind"] = plus.today()
    plus.save(st_)
    note = plus.reminder_due()
    check("تذكير الصباح بيوصل", bool(note) and "صباح" in note, (note or "")[:40])
    check("مش بيتكرر", plus.reminder_due() is None)

    # مراجعة قبل الامتحان
    plus.set_exam("fiqh", (_dt.date.today() + _dt.timedelta(days=5)).isoformat())
    EDITED.clear()
    bot.handle_callback(cb("p:sprint"))
    check("زر مراجعة قبل الامتحان", bool(EDITED) and "مراجعة قبل الامتحان" in EDITED[-1][2],
          EDITED[-1][2][:40] if EDITED else "")
    check("خطة السباق فيها أيام", len(plus.sprint_items(3)) >= 1)

    # كاش file_id (سرعة الإرسال)
    calls = []
    bot.api = lambda method, params=None, timeout=65: (
        calls.append((method, params)), {"ok": True, "result": {"document": {"file_id": "FID-1"}}})[1]
    bot.remember_file_id("algebra::x.pdf", {"ok": True, "result": {"document": {"file_id": "FID-1"}}})
    ids = bot.load_fileids()
    check("file_id اتخزن", ids.get("algebra::x.pdf") == "FID-1", ids)
    calls.clear()
    resp = bot.send_by_file_id(OWNER, "FID-1", "كابشن")
    check("الإرسال بـfile_id", resp.get("ok") and any((pr or {}).get("document") == "FID-1"
                                                       for _m, pr in calls), calls[:1])

    # خطة الأسبوع + تقرير صورة
    EDITED.clear()
    bot.handle_callback(cb("p:weekplan"))
    check("زر خطة الأسبوع", bool(EDITED) and "خطة الأسبوع" in EDITED[-1][2], EDITED[-1][2][:40] if EDITED else "")
    DOCS.clear()
    bot.handle_callback(cb("p:report"))
    check("زر التقرير المصور", bool(DOCS), DOCS[:1])
    check("التقرير صورة", any(d[3] == "image/png" for d in DOCS), DOCS[:1])
    SENT.clear()
    bot.handle_message(msg("/weekplan"))
    check("أمر /weekplan", bool(SENT) and "خطة الأسبوع" in SENT[-1][1])
    DOCS.clear()
    bot.handle_message(msg("/report"))
    check("أمر /report", bool(DOCS))

    # أوامر
    for cmd, needle in (("/plan", "خطة"), ("/stats", "إحصائياتي"), ("/exams", "امتحاناتي"),
                        ("/find الفقه", "نتائج البحث"), ("/remind", "التذكير")):
        SENT.clear()
        bot.handle_message(msg(cmd))
        check("أمر %s" % cmd, bool(SENT) and needle in SENT[-1][1],
              SENT[-1][1][:40] if SENT else "مفيش رد")

    # التصدير
    DOCS.clear()
    bot.handle_message(msg("/export"))
    check("تصدير CSV", bool(DOCS), DOCS[:1])

    # حد تاني مرفوض
    SENT.clear()
    bot.handle_message({"chat": {"id": OTHER}, "from": {"id": OTHER, "username": "x"}, "text": "/start"})
    check("غير المالك مرفوض", bool(SENT) and "خاص" in SENT[-1][1], SENT[-1][1] if SENT else "")

    # القائمة الرئيسية من زر
    EDITED.clear()
    bot.handle_callback(cb("home"))
    check("زر الرئيسية", bool(EDITED))

    print("\n%d فشل" % len(FAILS))
    if FAILS:
        for f in FAILS:
            print(" - " + f)
        return 1
    print("البوت الخاص: كل الأزرار والأوامر شغالة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
