#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار صورة دقتي لكل مستوى وورقة الأهل (كوريو).

    python tests/levels_family_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lf-")
os.environ["DB_PATH"] = str(Path(TMP) / "lf.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
SEEN = []
PHOTOS = []
UID = 777


class FakeQuery:
    def __init__(self, data):
        self.data = data
        self.from_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")
        self.message = SimpleNamespace(delete=self._noop, reply_text=self._noop)

    async def _noop(self, *a, **k):
        return None

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **kw):
        SEEN.append((self.data, text, reply_markup))


class FakeMessage:
    def __init__(self, text=""):
        self.text = text
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append((text, reply_markup))

    async def reply_photo(self, photo=None, caption=None, **kw):
        try:
            data = photo.read()
        except Exception:  # noqa: BLE001
            data = b""
        PHOTOS.append((caption, len(data)))
        self.replies.append((caption or "", None))

    async def delete(self):
        return None


class FakeUpdate:
    def __init__(self, data=None, text=None):
        self.callback_query = FakeQuery(data) if data is not None else None
        self.message = FakeMessage(text or "")
        self.effective_user = SimpleNamespace(id=UID, username="t", first_name="طالب", full_name="طالب")
        self.effective_message = self.message


class FakeBot:
    async def send_message(self, *a, **k):
        return SimpleNamespace(message_id=1)

    async def send_photo(self, chat_id, photo=None, caption=None, **kw):
        try:
            data = photo.read()
        except Exception:  # noqa: BLE001
            data = b""
        PHOTOS.append((caption or "", len(data)))
        return SimpleNamespace(message_id=2)

    async def send_document(self, *a, **k):
        return SimpleNamespace(message_id=3)


class FakeContext:
    def __init__(self):
        self.bot = FakeBot()
        self.args = []
        self.user_data = {}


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
    db.register_user(UID, "يوسف تجربة", "g2", "")
    ctx = FakeContext()

    # ---------------- صورة دقتي لكل مستوى
    txt = plus.levels_chart_text(UID)
    check("مفيش داتا بتقول ابدأ", "لسه مجاوبتش" in txt, txt[:120])

    path = str(Path(TMP) / "levels.png")
    check("مفيش صورة من غير داتا", plus.levels_png(UID, path) is False)

    db.record_answer(UID, 1, 0, True, "س1")
    db.record_answer(UID, 1, 1, False, "س2")
    db.record_answer(UID, 2, 0, True, "س3")
    db.record_answer(UID, 2, 1, True, "س4")
    db.record_answer(UID, 3, 0, False, "س5")

    rows = plus.level_report_rows(UID)
    check("3 مستويات في التقرير", len(rows) == 3, rows)
    check("دقة مستوى 2 100%", [r["acc"] for r in rows if r["level"] == 2][0] == 100, rows)

    check("الصورة اتعملت", plus.levels_png(UID, path) is True)
    check("ملف الصورة موجود", Path(path).exists() and Path(path).stat().st_size > 5000,
          Path(path).stat().st_size if Path(path).exists() else 0)

    txt = plus.levels_chart_text(UID)
    check("النص فيه المستويات", "م1" in txt and "م2" in txt, txt[:200])
    check("النص فيه أضعف مستوى", "ابدأ بتحسين" in txt, txt[:300])

    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:lvlchart"), ctx)
    check("زر الصورة بيبعت صورة", bool(PHOTOS) and PHOTOS[-1][1] > 5000, PHOTOS[-1:])
    up = FakeUpdate()
    await plus.cmd_lvlchart(up, ctx)
    check("أمر /lvlchart بيبعت صورة", bool(PHOTOS) and PHOTOS[-1][1] > 5000, PHOTOS[-1:])

    # زرار الصورة جوه كشف نقاطي
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:report"), ctx)
    keys = []
    kb = SEEN[-1][2]
    for row in (getattr(kb, "inline_keyboard", None) or []):
        for b in row:
            keys.append(getattr(b, "callback_data", ""))
    check("زرار الصورة في كشف نقاطي", "px:lvlchart" in keys, keys)

    # ---------------- ورقة الأهل
    p2 = str(Path(TMP) / "parent.png")
    check("ورقة الأهل اتعملت", plus.parent_card_png(UID, p2) is True)
    check("ملف الورقة موجود", Path(p2).exists() and Path(p2).stat().st_size > 5000,
          Path(p2).stat().st_size if Path(p2).exists() else 0)

    plus.set_exam_date(UID, (plus.today() + __import__("datetime").timedelta(days=12)).isoformat())
    check("الورقة اتعملت مع امتحان", plus.parent_card_png(UID, p2) is True)

    PHOTOS.clear()
    await plus.on_callback(FakeUpdate(data="px:family"), ctx)
    check("زر ورقة الأهل بيبعت صورة", bool(PHOTOS) and PHOTOS[-1][1] > 5000, PHOTOS[-1:])
    up = FakeUpdate()
    await plus.cmd_family(up, ctx)
    check("أمر /family بيبعت صورة", bool(PHOTOS) and PHOTOS[-1][1] > 5000, PHOTOS[-1:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الصورتين ناجحة ✅")
    print("LEVELS_PNG=%s" % path)
    print("PARENT_PNG=%s" % p2)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
