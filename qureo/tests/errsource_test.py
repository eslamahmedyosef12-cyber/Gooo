#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /errsource (مصادر أخطائك) + /settings (لوحة الإعدادات)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-err-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8817010


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب مصادر", "الثالث الثانوي", "الأزهر", "01000000008")
    db.touch_student(UID, "طالب مصادر", "طالب مصادر")
    ds = plus.today().isoformat()

    # ---------- ١) مفيش بيانات
    d = plus.err_sources(UID)
    check("مفيش مصادر", d["rows"] == [], d)
    txt = plus.err_sources_text(UID)
    check("نص فاضي", "/daily" in txt, txt[:200])

    # ---------- ٢) أحداث غلط وصح
    for kind, data in [("daily_answer", "ok"), ("daily_answer", "wrong"),
                       ("srs_answer", "wrong"), ("srs_answer", "wrong"),
                       ("srs_answer", "ok"), ("qotd", "wrong"), ("drill_answer", "1"),
                       ("drill_answer", "0")]:
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (UID, kind, data, ds + " 10:00:00"))
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (UID, "[]", "{}", ds + " 11:00:00", ds + " 11:10:00", "done", 6, 10))

    d = plus.err_sources(UID)
    by = {r["kind"]: r for r in d["rows"]}
    check("تحدي اليوم ١ غلط", by["daily_answer"]["wrong"] == 1, by.get("daily_answer"))
    check("بطاقات ٢ غلط", by["srs_answer"]["wrong"] == 2, by.get("srs_answer"))
    check("بطاقات ٦٧٪", by["srs_answer"]["rate"] == 67, by.get("srs_answer"))
    check("سؤال اليوم ١ غلط", by["qotd"]["wrong"] == 1, by.get("qotd"))
    check("تمارين ١ غلط", by["drill_answer"]["wrong"] == 1, by.get("drill_answer"))
    check("محاكاة ٤ غلط", by["mock"]["wrong"] == 4, by.get("mock"))
    check("الترتيب بالأكتر غلط", d["rows"][0]["kind"] == "mock", d["rows"])
    check("مجموع الغلط ٩", d["wrong"] == 9, d["wrong"])

    txt = plus.err_sources_text(UID)
    check("النص فيه المحاكاة", "المحاكاة" in txt, txt[:400])
    check("النص فيه العدد", "<b>9</b>" in txt, txt[:300])

    # ---------- ٣) الإعدادات: عرض
    v = plus.settings_view(UID)
    check("تذكير فاضي", v["remind"] == "", v)
    check("تقرير الأهل مقفول", v["family"] is False, v)
    txt = plus.settings_text(UID)
    check("النص فيه مقفول", "مقفول" in txt, txt[:400])
    check("النص فيه الأمثلة", "/settings remind" in txt, txt[:600])

    # ---------- ٤) التعديل
    ok, msg = plus.settings_set(UID, "remind", "20:30")
    check("التذكير اتظبط", ok, msg)
    check("القيمة محفوظة", plus.pref(UID, "global", "remind_at") == "20:30",
          plus.pref(UID, "global", "remind_at"))
    bad, _ = plus.settings_set(UID, "remind", "25:99")
    check("وقت غلط مرفوض", not bad)

    ok2, _ = plus.settings_set(UID, "family", "on")
    check("تقرير الأهل اتشغل", ok2 and plus.family_weekly_on(UID))
    ok3, _ = plus.settings_set(UID, "quiet", "23:00-08:00")
    check("الوضع الهادي", ok3 and plus.pref(UID, "global", "quiet") == "23:00-08:00")
    ok4, _ = plus.settings_set(UID, "daily", "45")
    check("الهدف اليومي", ok4 and plus.pref(UID, "global", "daily_goal") == "45")
    bad2, _ = plus.settings_set(UID, "daily", "999")
    check("هدف كبير مرفوض", not bad2)
    ok5, _ = plus.settings_set(UID, "week", "5")
    check("هدف الأسبوع", ok5 and plus.pref(UID, "global", "week_goal") == "5")

    v = plus.settings_view(UID)
    check("العرض اتحدث", v["remind"] == "20:30" and v["family"] is True, v)

    ok6, _ = plus.settings_set(UID, "remind", "off")
    check("إقفال التذكير", ok6 and plus.pref(UID, "global", "remind_at") == "off")

    # ---------- ٥) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر errsource مسجل", "errsource" in names)
    check("أمر settings مسجل", "settings" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات مصادر الأخطاء والإعدادات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
