#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مشاريعك في المحرر /myprojects + تفاصيل مشروع /projectinfo (كوريو).

    python tests/projects_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pr-")
os.environ["DB_PATH"] = str(Path(TMP) / "pr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 332001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "ليلى٢٢", "أولى ثانوي", "معهد", "01000000011")
    db.touch_student(A, "ليلى٢٢", "ليلى٢٢")

    # ---------- فاضي
    check("مفيش مشاريع", "لسه مفيش مشاريع" in plus.my_projects_text(A),
          plus.my_projects_text(A)[:150])
    check("مفيش رابط", plus.editor_url() == "", plus.editor_url())
    check("معلومات من غير اسم", "اكتب اسم المشروع" in plus.project_info_text(A, ""),
          plus.project_info_text(A, "")[:120])

    # ---------- نزرع مشاريع
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "لعبتي", "javascript", "console.log('hi');\\nconsole.log('bye');",
                "2026-12-01 10:00:00", "2026-12-10 10:00:00"))
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "حاسبة", "python", "print(1+1)", "2026-12-02 10:00:00",
                "2026-12-20 10:00:00"))

    rows = plus.my_projects(A)
    check("مشروعين", len(rows) == 2, rows)
    check("الأحدث الأول", rows[0]["name"] == "حاسبة", rows[0])
    check("فيه اللغة", rows[0]["lang"] == "python", rows[0])
    check("فيه الحجم", rows[1]["chars"] > 10, rows[1])

    txt = plus.my_projects_text(A)
    check("عنوان المشاريع", "مشاريعك في المحرر" in txt, txt[:200])
    check("فيه العدد", "عندك <b>2</b> مشروع" in txt, txt[:300])
    check("فيه الأسماء", "لعبتي" in txt and "حاسبة" in txt, txt[:400])
    check("فيه التلميح", "/projectinfo" in txt, txt[:600])

    # ---------- تفاصيل
    info = plus.project_info_text(A, "لعبتي")
    check("عنوان المشروع", "لعبتي" in info, info[:200])
    check("فيه اللغة", "javascript" in info, info[:300])
    check("فيه السطور", "2" in info and "سطر" in info, info[:400])

    part = plus.project_info_text(A, "حاسب")
    check("بحث جزئي", "حاسبة" in part, part[:200])

    miss = plus.project_info_text(A, "مش موجود")
    check("مش موجود", "مفيش مشروع بالاسم" in miss, miss[:200])

    # ---------- رابط المحرر لما يبقى متظبط
    os.environ["WEBAPP_URL"] = "https://editor.example.test"
    check("الرابط اتقرا", plus.editor_url() == "https://editor.example.test", plus.editor_url())
    check("الرابط في التفاصيل", "https://editor.example.test" in plus.project_info_text(A, "لعبتي"),
          plus.project_info_text(A, "لعبتي")[:500])
    os.environ["WEBAPP_URL"] = "http://insecure.test"
    check("رابط مش https مرفوض", plus.editor_url() == "", plus.editor_url())
    os.environ.pop("WEBAPP_URL", None)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المشاريع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
