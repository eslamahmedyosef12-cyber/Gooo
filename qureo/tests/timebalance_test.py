#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ميزان الوقت /timebalance + ملف السجل /offlinesheet (كوريو).

    python tests/timebalance_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-tb-")
os.environ["DB_PATH"] = str(Path(TMP) / "tb.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 400301
B = 400302


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_focus(uid, minutes, day=None):
    """جلسة تركيز منتهية في يوم."""
    day = day or plus.today()
    plus._exec("INSERT INTO px_focus(user_id, minutes, started, ends, state) "
               "VALUES(?,?,?,?,?)",
               (int(uid), int(minutes), "%s 10:00:00" % day, "%s 10:30:00" % day, "done"))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "عادل٥١", "أولى ثانوي", "معهد", "01000000071")
    db.touch_student(A, "عادل٥١", "عادل٥١")
    db.register_user(B, "سمير٥١", "أولى ثانوي", "معهد", "01000000072")

    # فاضي
    t = plus.time_balance_text(A)
    check("ميزان فاضي", "مسجلتش وقت مذاكرة" in t, t[:150])
    path, info = plus.offline_sheet_file(A)
    check("ملف فاضي", path is None and "مفيش تسجيلات" in info, info)

    # جوه بس
    add_focus(A, 60)
    add_focus(A, 30)
    b = plus.time_balance(A)
    check("جوه ٩٠", b["inside"] == 90, b)
    check("برّه صفر", b["outside"] == 0, b)
    check("جلسات جوه ٢", b["inside_n"] == 2, b)
    t = plus.time_balance_text(A)
    check("كله جوه", "أكتر وقتك جوه البوت" in t, t[:400])

    # برّه كتير
    plus.offline_add(A, 3, 120)
    plus.offline_add(A, 4, 90)
    b = plus.time_balance(A)
    check("برّه ٢١٠", b["outside"] == 210, b)
    t = plus.time_balance_text(A)
    check("أكتره برّه", "أكتر وقتك برّه البوت" in t, t[:500])
    check("فيه النسبة", "%" in t, t[:500])

    # توازن
    plus.offline_add(A, 2, 0) if False else None
    b = plus.time_balance(A)
    check("الإجمالي صح", b["inside"] + b["outside"] == 300, b)

    # ملف السجل
    path, info = plus.offline_sheet_file(A)
    check("الملف اتجهز", bool(path) and info == "offline_log.txt", (path, info))
    body = Path(path).read_text(encoding="utf-8")
    check("فيه الإجمالي", "الإجمالي: 210" in body, body[:300])
    check("فيه مستوى ٣", "مستوى 3" in body, body[:400])
    check("فيه سطر لكل جلسة", body.count("مستوى") >= 2, body[:400])

    # عزل
    check("حد تاني فاضي", plus.time_balance(B)["outside"] == 0, plus.time_balance(B))
    p2, i2 = plus.offline_sheet_file(B)
    check("ملف حد تاني فاضي", p2 is None, i2)

    # النافذة الزمنية للجلسات
    import datetime as dt
    old_day = (plus.today() - dt.timedelta(days=30)).isoformat()
    add_focus(A, 45, old_day)
    check("٣٠ يوم مش فيه القديم", plus.time_balance(A, 7)["inside"] == 90,
          plus.time_balance(A, 7))
    check("٦٠ يوم فيه القديم", plus.time_balance(A, 60)["inside"] == 135,
          plus.time_balance(A, 60))

    h = plus.help_lines()
    check("الدليل فيه timebalance", "/timebalance" in h)
    check("الدليل فيه offlinesheet", "/offlinesheet" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات ميزان-الوقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
