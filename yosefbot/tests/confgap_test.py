#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confgap + تنبيه الدرجة + /subjectlogcsv في البوت الخاص."""
import csv
import io as _io
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cg-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
        {"k": "eng", "n": "الإنجليزي", "items": [{"t": "Unit 1"}]},
    ])

    # 1) من غير بيانات
    txt = plus.conf_gap_text(plus.load())
    check("من غير ثقة بيقول", "مفيش فرق" in txt, txt[:160])

    # ثقة واطية + درجات حلوة
    st = plus.load()
    st.setdefault("conf", {})["fiqh"] = 2
    plus.save(st)
    plus.add_grade("fiqh", "19/20", name="اختبار")
    # ثقة عالية + درجات واطية
    st = plus.load()
    st.setdefault("conf", {})["alg"] = 5
    plus.save(st)
    plus.add_grade("alg", "8/20", name="اختبار")

    rows = plus.conf_gap_rows(plus.load())
    kinds = {r["sid"]: r["kind"] for r in rows}
    check("الفقه تحت الثقة", kinds.get("fiqh") == "under", kinds)
    check("الجبر فوق الثقة", kinds.get("alg") == "over", kinds)
    txt = plus.conf_gap_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:300])
    check("النص فيه تحذير الثقة العالية", "ثقتك عالية" in txt, txt[:400])
    check("النص فيه نصيحة مراجعة", "/missplan alg" in txt, txt[:400])

    # مادة متطابقة مش بتظهر
    st = plus.load()
    st.setdefault("conf", {})["eng"] = 3
    plus.save(st)
    plus.add_grade("eng", "15/20", name="اختبار")
    sids = [r["sid"] for r in plus.conf_gap_rows(plus.load())]
    check("المتطابق مش ظاهر", "eng" not in sids, sids)

    # 2) تنبيه الدرجة النازلة
    st = plus.load()
    st.setdefault("targets", {})["fiqh"] = 95
    plus.save(st)
    ok, msg = plus.add_grade("fiqh", "10/20", name="واجب")
    check("اتسجلت", ok, msg)
    check("فيها تنبيه الهدف", "أقل من هدفك" in msg, msg)
    check("فيها مراجعة الغلطات", "/miss fiqh" in msg, msg)

    ok2, msg2 = plus.add_grade("eng", "16/20", name="واجب")
    check("الدرجة العادية من غير تنبيه", ok2 and "أقل من هدفك" not in msg2, msg2)

    # 3) ملف سجل المواد
    blob = plus.subject_log_csv(plus.load())
    check("الملف مش فاضي", len(blob) > 40, len(blob))
    text = blob.decode("utf-8-sig")
    rows_csv = list(csv.reader(_io.StringIO(text)))
    check("فيه هيدر", rows_csv[0][0] == "subject", rows_csv[0])
    check("فيه صفوف", len(rows_csv) >= 3, len(rows_csv))
    check("فيه الفقه", any(r[0] == "الفقه" for r in rows_csv[1:]), rows_csv[1:])
    f = [r for r in rows_csv[1:] if r[0] == "الفقه"][0]
    check("الفقه فيه هدف", f[-1] in ("95", "95.0"), f)

    res = plus.handle_command("/confgap")
    check("أمر confgap شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/subjectlogcsv")
    check("أمر الملف شغال", bool(res2 and res2[2] == "subjectlog"), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الثقة والدرجة النازلة وسجل المواد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
