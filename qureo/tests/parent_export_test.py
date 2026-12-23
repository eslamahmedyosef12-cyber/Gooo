#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تقرير ولي الأمر وتصدير تقدم الطالب (كوريو).

    python tests/parent_export_test.py
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-exp-")
os.environ["DB_PATH"] = str(Path(TMP) / "exp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
SEEN = []
DOCS = []
UID = 777


class FakeQuery:
    def __init__(self, data, uid=UID):
        self.data = data
        self.from_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.message = SimpleNamespace(delete=self._noop, reply_text=self._noop)

    async def _noop(self, *a, **k):
        return None

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **kw):
        SEEN.append((self.data, text, reply_markup))


class FakeUpdate:
    def __init__(self, data):
        self.callback_query = FakeQuery(data)
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")


class FakeBot:
    async def send_message(self, *a, **k):
        return SimpleNamespace(message_id=1)

    async def send_document(self, chat_id, document, filename=None, caption=None, **kw):
        payload = document.read()
        DOCS.append((filename, payload))
        return SimpleNamespace(message_id=2)


class FakeContext:
    def __init__(self):
        self.bot = FakeBot()


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "الأزهر")
    plus.set_pref(UID, "global", "quiet", "off")
    ctx = FakeContext()

    # التقرير
    text = plus.parent_report_text(UID)
    check("تقرير فيه اسم الطالب", "يوسف تجربة" in text, text[:80])
    check("تقرير فيه المستوى", "المستوى" in text, text[:120])
    check("تقرير فيه آخر ٧ أيام", "آخر ٧ أيام" in text, text[:200])
    check("تقرير فيه توصية", "الخطة" in text, text[-120:])
    kb = plus.parent_report_kb(UID)
    urls = [b.url for r in kb.inline_keyboard for b in r if getattr(b, "url", None)]
    check("زر مشاركة التقرير", urls and "t.me/share" in urls[0], urls)

    # التصدير
    raw = plus.student_export_bytes(UID)
    data = json.loads(raw.decode("utf-8"))
    for key in ("xp", "level", "streak", "lessons_total", "week", "focus", "badges"):
        check("التصدير فيه %s" % key, key in data, list(data)[:6])
    check("اسم الطالب في التصدير", data.get("name") == "يوسف تجربة", data.get("name"))
    check("التصدير مش فيه توكن", b"123456" not in raw and b"TOKEN" not in raw)

    SEEN.clear()
    await plus.on_callback(FakeUpdate("px:parent"), ctx)
    check("زر تقرير ولي الأمر", bool(SEEN) and "ولي الأمر" in SEEN[-1][1], SEEN[-1][1][:40] if SEEN else "")
    DOCS.clear()
    await plus.on_callback(FakeUpdate("px:export"), ctx)
    check("زر التصدير بيبعت ملف", bool(DOCS) and DOCS[-1][0].endswith(".json"), DOCS[-1][0] if DOCS else None)
    if DOCS:
        payload = json.loads(DOCS[-1][1].decode("utf-8"))
        check("الملف اللي اتبعت سليم", "xp" in payload and "week" in payload, list(payload)[:5])

    datas = [b.callback_data for r in plus.home_rows(UID) for b in r]
    check("الرئيسية فيها تقرير ولي الأمر", "px:parent" in datas, datas)
    check("الرئيسية فيها التصدير", "px:export" in datas, datas)
    check("الشرح فيه /parent", "/parent" in plus.help_lines())
    check("الشرح فيه /myexport", "/myexport" in plus.help_lines())


def main():
    asyncio.run(run())
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
