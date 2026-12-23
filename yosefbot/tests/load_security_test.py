#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حمل وأمان البوت الخاص: استرجاع نسخة، درجات، حد استخدام، وتزامن.

    python yosefbot/tests/load_security_test.py
"""
import json
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-load-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import bot  # noqa: E402
import links as L  # noqa: E402
import plus  # noqa: E402

FAILS = []
SENT = []


def fake_send(chat_id, text, keyboard=None, reply_to=None):
    SENT.append((chat_id, text, keyboard))
    return {"ok": True, "result": {"message_id": 1}}


def fake_edit(chat_id, message_id, text, keyboard=None):
    SENT.append((chat_id, text, keyboard))
    return {"ok": True}


bot.send = fake_send
bot.edit = fake_edit
bot.answer_cb = lambda *a, **k: {"ok": True}
bot.upload = lambda *a, **k: {"ok": True}


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.update_sections([
        {"k": "fiqh", "t": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "t": "الجبر", "items": [{"t": "درس ١"}]},
    ])

    # ١) الروابط: مصدر واحد
    check("روابط صاحب البوت", len(L.PROFILE_LINKS) == 4, L.PROFILE_LINKS)
    check("مفيش دومين ممنوع", L.check_links() == [], L.check_links())
    kb = plus.links_kb()["inline_keyboard"]
    urls = [b["url"] for row in kb[:-1] for b in row]
    check("الأربعة موجودين",
          all(any(part in u for u in urls)
              for part in ("t.me/Gx_o5", "wa.me/201144864084", "facebook.com", "goo-hub.surge.sh")),
          urls)

    # ٢) الاسترجاع
    plus.mark("fiqh", "درس ١")
    plus.set_exam("fiqh", "2027-01-05")
    plus.add_note("fiqh", "درس ١", "ملاحظة مهمة")
    backup = plus.backup_bytes()
    check("النسخة الاحتياطية JSON", isinstance(backup, bytes) and b'"progress"' in backup, backup[:40])

    ok, msg = plus.restore_bytes(backup)
    check("استرجاع نسخة سليمة", ok and "رجّعت" in msg, msg[:60])
    check("الاسترجاع بيرجّع العناصر", bool((plus.load().get("items") or {})), plus.load().get("items"))

    ok, msg = plus.restore_bytes(b"not json")
    check("ملف مش JSON مرفوض", (not ok) and "JSON" in msg, msg)

    ok, msg = plus.restore_bytes(json.dumps({"foo": 1}).encode("utf-8"))
    check("ملف غريب مرفوض", not ok, msg)

    ok, msg = plus.restore_bytes(b"x" * (6 * 1024 * 1024))
    check("ملف ضخم مرفوض", not ok, msg)

    # ٣) حاسبة الدرجات
    ok, msg = plus.add_grade("fiqh", "18/20", "الشفوي")
    check("تسجيل درجة", ok, msg)
    plus.add_grade("fiqh", "17/20")
    g = plus.grade_stats("fiqh")
    check("المتوسط محسوب", g["pct"] is not None and 85 <= g["pct"] <= 90, g)
    plus.add_grade("alg", "10/10", "واجب", )
    plus.add_grade("alg", "10/10", "واجب ٢")
    txt = plus.grades_text()
    check("شاشة الدرجات", "درجاتي" in txt and "الفقه" in txt, txt[:60])
    ok, msg = plus.add_grade("fiqh", "25/20")
    check("درجة أكبر من المجموع مرفوضة", not ok, msg)
    ok, msg = plus.add_grade("fiqh", "كلام")
    check("درجة مش رقم مرفوضة", not ok, msg)
    ok, msg = plus.add_grade("nope", "5/10")
    check("مادة مش موجودة مرفوضة", not ok, msg)
    check("تقدير ممتاز", plus.grade_label(95) == "ممتاز", plus.grade_label(95))
    check("تقدير ضعيف", plus.grade_label(20) == "ضعيف", plus.grade_label(20))

    # ٤) حد الاستخدام
    bot._hits.clear()
    real_max = bot.RATE_MAX
    bot.RATE_MAX = 30
    allowed = sum(1 for _ in range(35) if bot.rate_ok(123))
    check("الحد بيوقف الزيادة", allowed == 30, allowed)
    bot.RATE_MAX = real_max

    # ٥) أمان
    src = open(HERE / "bot.py", encoding="utf-8").read()
    check("مفيش eval/exec", not any(tok in src for tok in ("\neval(", " eval(", "\nexec(", " exec(", "os.system(")))
    check("التوكن من البيئة", "os.environ.get(\"YOSEF_BOT_TOKEN\")" in src)
    check("التوكن مش مكتوب في الكود", "123456:TESTTOKEN" not in src)
    SENT.clear()
    bot.handle_message({"from": {"id": 999, "username": "x"}, "chat": {"id": 999}, "text": "/stats"})
    check("غير المالك مرفوض", SENT and "خاص" in SENT[-1][1], SENT[-1][1] if SENT else "")
    SENT.clear()
    bot.handle_message({"from": {"id": bot.OWNER_ID}, "chat": {"id": bot.OWNER_ID},
                        "text": "ا" * (bot.MAX_TEXT + 50)})
    check("رسالة طويلة مرفوضة", SENT and "طويلة" in SENT[-1][1], SENT[-1][1][:40] if SENT else "")

    # ٦) تزامن: ٣٠٠ تحديث في نفس الوقت
    SENT.clear()
    t0 = time.time()
    keys = ["p:today", "p:stats", "p:grades", "p:plan", "p:weekstats"]

    def hit(i):
        try:
            bot.handle_callback({"id": str(i), "from": {"id": bot.OWNER_ID},
                                 "message": {"chat": {"id": bot.OWNER_ID}, "message_id": i},
                                 "data": keys[i % len(keys)]})
            return None
        except Exception as exc:  # noqa: BLE001
            return exc

    with ThreadPoolExecutor(max_workers=16) as pool:
        errs = [e for e in pool.map(hit, range(300)) if e]
    elapsed = time.time() - t0
    check("مفيش استثناءات تحت التزامن", not errs, errs[:2])
    check("كل الطلبات اتجاوبت", len(SENT) >= 290, len(SENT))
    print("     (٣٠٠ تحديث متزامن: %.1f ثانية)" % elapsed)
    with open(plus.STATE_PATH, encoding="utf-8") as fh:
        state = json.load(fh)
    check("ملف الحالة سليم بعد التزامن", isinstance(state, dict) and "items" in state, list(state)[:5])
    check("الحالة فيها الدرجات", bool(state.get("grades")), state.get("grades"))

    # ٦ب) مسار الملف نفسه: تبعت JSON فيرجّع الحالة
    payload = plus.backup_bytes()
    bot.api = lambda *a, **k: {"ok": True, "result": {"file_path": "x.json"}}
    def fake_download(remote, target):
        with open(target, "wb") as fh:
            fh.write(payload)
    bot.download_file = fake_download
    SENT.clear()
    bot.handle_document({"chat": {"id": bot.OWNER_ID},
                         "document": {"file_id": "f1", "file_name": "yosef-backup.json",
                                      "file_size": len(payload)}})
    check("ملف JSON بيرجّع النسخة", SENT and "رجّعت" in SENT[-1][1], SENT[-1][1][:50] if SENT else "")
    SENT.clear()
    bot.handle_document({"chat": {"id": bot.OWNER_ID},
                         "document": {"file_id": "f2", "file_name": "huge.json",
                                      "file_size": 9 * 1024 * 1024}})
    check("ملف كبير مرفوض من البوت", SENT and "كبير" in SENT[-1][1], SENT[-1][1][:40] if SENT else "")

    # ٧) أوامر جديدة مربوطة
    plus.update_sections([
        {"k": "fiqh", "t": "الفقه", "items": [{"t": "درس ١"}, {"t": "درس ٢"}]},
        {"k": "alg", "t": "الجبر", "items": [{"t": "درس ١"}]},
    ])
    res = plus.handle_command("/grades")
    check("أمر /grades", res is not None and "درجاتي" in res[0], res[0][:40] if res else None)
    res = plus.handle_command("/grade fiqh 19/20")
    check("أمر /grade", res is not None and "اتسجلت" in res[0], res[0][:40] if res else None)
    res = plus.handle_callback("p:backup")
    check("زر النسخة الاحتياطية", res is not None and res[2] == "backup", res[2] if res else None)
    res = plus.handle_callback("p:grades")
    check("زر درجاتي", res is not None and "درجاتي" in res[0], res[0][:40] if res else None)


def extra_cycle11():
    """تذكيرات مخصصة + المطلوب في الفاينل."""
    plus.update_sections([{"k": "fiqh", "t": "الفقه", "items": [{"t": "درس ١"}]}])
    ok, msg = plus.add_reminder("فقه", "18:30")
    check("إضافة تذكير", ok and "18:30" in msg, msg)
    ok, msg = plus.add_reminder("مثلثات", "7:5")
    check("وقت غلط مرفوض", not ok, msg)
    ok, msg = plus.add_reminder("", "18:30")
    check("تذكير فاضي مرفوض", not ok, msg)
    txt = plus.reminders_text()
    check("قائمة التذكيرات", "تذكيراتي" in txt and "فقه" in txt, txt[:50])

    now = plus.now_local()
    due = plus.due_reminders(now.replace(hour=19, minute=0, second=0, microsecond=0))
    check("التذكير بيطلع في معاده", bool(due) and "فقه" in due[0], due)
    due2 = plus.due_reminders(now.replace(hour=19, minute=1, second=0, microsecond=0))
    check("التذكير مش بيتكرر نفس اليوم", due2 == [], due2)
    ok, msg = plus.del_reminder("1")
    check("مسح تذكير", ok and not plus.load().get("reminders"), msg)

    ok, msg = plus.set_target("fiqh", "90")
    check("تحديد هدف", ok, msg)
    st = plus.load()
    st["grades"]["fiqh"] = [{"s": 17, "m": 20, "w": 40, "t": "أعمال", "d": "2026-12-23"}]
    plus.save(st)
    res = plus.target_needed("fiqh")
    check("حساب المطلوب", bool(res) and abs(res["needed"] - 93.33) < 0.5, res)
    txt = plus.target_text("fiqh")
    check("نص الهدف", "90%" in txt and "محتاج" in txt, txt[:60])
    ok, msg = plus.set_target("fiqh", "300")
    check("هدف أكبر من ١٠٠ مرفوض", not ok, msg)
    print("\n%d فشل" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
    extra_cycle11()
