#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicnote (ملاحظة على موضوع) + /hardclearall (فك الصعب كله) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tpn-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
    ])

    # ---------- ١) الملاحظة قبل ما فيه مواضيع
    ok, msg = plus.topic_note_add("fiqh::الوضوء", "محتاج أراجع الشروط", plus.load())
    check("مفيش مواضيع مرفوض", ok is False, msg)
    check("الرسالة بتوجه لـ /topics", "/topics" in msg, msg)

    ok, msg = plus.topic_note_add("الوضوء", "محتاج أراجع الشروط", plus.load())
    check("من غير :: مرفوض", ok is False, msg)
    check("الرسالة بتوضح الشكل", "fiqh::" in msg, msg)

    # ---------- ٢) مواضيع مسجلة
    plus.add_topic("fiqh", "الوضوء", 2, st=plus.load())
    plus.add_topic("fiqh", "الصلاة", 4, st=plus.load())

    ok, msg = plus.topic_note_add("xxx::الوضوء", "ملاحظة", plus.load())
    check("مادة غلط مرفوضة", ok is False, msg)
    check("الرسالة فيها مش موجودة", "مش موجودة" in msg, msg)

    ok, msg = plus.topic_note_add("fiqh::الحج", "ملاحظة على الحج", plus.load())
    check("موضوع مش موجود مرفوض", ok is False, msg)
    check("الرسالة فيها اسم الموضوع", "الحج" in msg, msg)

    ok, msg = plus.topic_note_add("fiqh::الوضو", "محتاج أراجع الشروط", plus.load())
    check("اسم ناقص اتطابق", ok is True, msg)
    st = plus.load()
    check("الملاحظة اتسجلت على الوضوء",
          (st.get("topic_notes") or {}).get(plus.key("fiqh", "الوضوء")) == "محتاج أراجع الشروط",
          st.get("topic_notes"))
    check("الرسالة فيها الموضوع", "الوضوء" in msg, msg)

    ok, msg = plus.topic_note_add("fiqh::الوضوء", "  ", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)

    ok, msg = plus.topic_note_add("fiqh::الصلاة", "الخشوع في الفجر", plus.load())
    check("ملاحظة تانية نجحت", ok is True, msg)
    ok, msg = plus.topic_note_add("fiqh::الصلاة", "الخشوع في الفجر", plus.load())
    check("نفس الملاحظة بتتحدث مش بتتكرر", ok is True, msg)
    st = plus.load()
    check("عدد الملاحظات ٢", len(st.get("topic_notes") or {}) == 2, st.get("topic_notes"))

    # ---------- ٣) عرض الملاحظات
    body = plus.topic_notes_text(None, plus.load())
    check("فيه العنوان", "ملاحظات مواضيعك" in body, body[:200])
    check("فيه ملاحظة الوضوء", "محتاج أراجع الشروط" in body, body[:600])
    check("فيه ملاحظة الصلاة", "الخشوع في الفجر" in body, body[:600])

    body = plus.topic_notes_text("fiqh", plus.load())
    check("فلتر المادة فيه الفقه", "الفقه" in body, body[:200])
    check("فلتر المادة فيه الاتنين", "محتاج أراجع الشروط" in body
          and "الخشوع في الفجر" in body, body[:600])

    body = plus.topic_notes_text("nahw", plus.load())
    check("مادة مفيهاش ملاحظات فاضية", "مفيش ملاحظات" in body, body[:400])

    # ---------- ٤) فك الصعب كله
    ok, msg = plus.hard_clear_all(plus.load())
    check("مفيش صعب مرفوض", ok is False, msg)

    st = plus.load()
    plus.toggle_hard("fiqh", "الوضوء", st)
    plus.toggle_hard("fiqh", "الصلاة", st)
    st = plus.load()
    hard = [k for k, v in (st.get("items") or {}).items()
            if isinstance(v, dict) and v.get("hard")]
    check("٢ ملفات متعلّمين صعب", len(hard) == 2, st.get("items"))

    ok, msg = plus.hard_clear_all(plus.load())
    check("فك الصعب نجح", ok is True, msg)
    check("الرسالة فيها ٢", "<b>2</b>" in msg, msg)
    st = plus.load()
    hard = [k for k, v in (st.get("items") or {}).items()
            if isinstance(v, dict) and v.get("hard")]
    check("مفيش صعب فاضل", hard == [], hard)
    check("الملفات نفسها لسه موجودة", len(st.get("items") or {}) >= 2, st.get("items"))

    ok, msg = plus.hard_clear_all(plus.load())
    check("تاني مرة مرفوض", ok is False, msg)

    # ---------- ٥) الأوامر متسجلة
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/topicnote في القائمة", "/topicnote" in names, names[-6:])
    check("/hardclearall في القائمة", "/hardclearall" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
