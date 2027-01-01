#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classquesteta (متى نوصل الهدف) + /offlinetrend (مذاكرة برّه البوت أسبوع بأسبوع) — كوريو.

    python tests/classquesteta_offlinetrend_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ceo-")
os.environ["DB_PATH"] = str(Path(TMP) / "ceo.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 372001
U2 = 372002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (U2, "سارة")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "01000000001")
        db.touch_student(uid, name, name)
    t = plus.today()

    # ---------- ١) تحدي الفصل: مفيش هدف
    txt = plus.class_quest_eta_text()
    check("تحدي: فيه العنوان", "متى نوصل الهدف" in txt, txt[:200])
    check("تحدي: مفيش هدف", "مفيش هدف تحددي محدد" in txt or "مفيش هدف" in txt, txt[:300])
    check("تحدي: توجيه", "/classquest 500" in txt, txt[:300])

    # ---------- ٢) تحدي الفصل: هدف ومشاركات
    ok, msg = plus.set_class_quest(40)
    check("هدف التحدي اتحدد", ok is True, msg)
    for _ in range(3):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (U, "daily_answer", "1:ok", t.isoformat()))
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (U2, "daily_answer", "1:ok", t.isoformat()))
    d = plus.class_quest_eta()
    check("تحدي: الهدف ٤٠", d["goal"] == 40, d)
    check("تحدي: المجموع ٤", d["total"] == 4, d)
    check("تحدي: فيه متصدرين", len(d["top"]) == 2, d["top"])
    check("تحدي: الأول يوسف", d["top"][0]["name"] == "يوسف" and d["top"][0]["n"] == 3, d["top"])
    txt = plus.class_quest_eta_text()
    check("تحدي: فيه الهدف", "الهدف: <b>40</b>" in txt, txt[:400])
    check("تحدي: فيه وصلنا", "وصلنا <b>4</b>" in txt, txt[:400])
    check("تحدي: فيه المتصدرين", "المتصدرين" in txt, txt[:700])

    # ---------- ٣) تحدي الفصل: الهدف اتحقق
    ok, msg = plus.set_class_quest(4)
    check("هدف صغير اتحدد", ok is True, msg)
    txt = plus.class_quest_eta_text()
    check("تحدي: الفصل وصل", "الفصل وصل الهدف" in txt, txt[:500])

    # ---------- ٤) مذاكرة برّه البوت: مفيش بيانات
    txt = plus.offline_trend_text(U, 6)
    check("برّه: فيه العنوان", "مذاكرتك برّه البوت" in txt, txt[:200])
    check("برّه: مفيش بيانات", "مفيش مذاكرة مسجلة" in txt, txt[:300])
    check("برّه: توجيه", "/offline 3 45" in txt, txt[:300])

    # ---------- ٥) مذاكرة برّه البوت: بيانات
    plus._exec("INSERT INTO px_offline(user_id,level,minutes,src,day) VALUES(?,?,?,?,?)",
               (U, 3, 40, "الكتاب", t.isoformat()))
    plus._exec("INSERT INTO px_offline(user_id,level,minutes,src,day) VALUES(?,?,?,?,?)",
               (U, 3, 20, "الكتاب", (t - dt.timedelta(days=8)).isoformat()))
    rows = plus.offline_trend(U, 6)
    check("برّه: ٦ أسابيع", len(rows) == 6, len(rows))
    check("برّه: الأسبوع الحالي ٤٠", rows[-1]["minutes"] == 40, rows[-1])
    check("برّه: فيه أسبوع ٢٠", any(r["minutes"] == 20 for r in rows), rows)
    txt = plus.offline_trend_text(U, 6)
    check("برّه: فيه الإجمالي", "الإجمالي: <b>60</b> دقيقة" in txt, txt[-400:])
    check("برّه: فيه أحسن أسبوع", "أحسن أسبوع" in txt, txt[-300:])
    check("برّه: فيه أوامر", "/offlinestats" in txt, txt[-200:])

    # ---------- ٦) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر classquesteta متسجل", plus.cmd_classquesteta in cbs, "")
    check("أمر offlinetrend متسجل", plus.cmd_offlinetrend in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
