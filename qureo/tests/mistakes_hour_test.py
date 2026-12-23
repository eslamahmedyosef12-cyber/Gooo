#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار كراسة الأخطاء وأحسن وقت مذاكرة (كوريو).

    python tests/mistakes_hour_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mh-")
os.environ["DB_PATH"] = str(Path(TMP) / "mh.db")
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

    async def send_photo(self, *a, **k):
        return SimpleNamespace(message_id=2)

    async def send_document(self, chat_id, document, filename=None, caption=None, **kw):
        try:
            data = document.read()
        except Exception:  # noqa: BLE001
            data = b""
        DOCS.append((filename, data, caption))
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


def kb_keys(kb):
    out = []
    for row in (getattr(kb, "inline_keyboard", None) or []):
        for b in row:
            out.append(getattr(b, "callback_data", ""))
    return out


async def run():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "")
    ctx = FakeContext()

    q = plus.q_of(1, 0)
    check("في سؤال في المستوى 1", bool(q), q)
    right = int(q.get("answer", 0)) if q else 0

    # ---------------- كراسة الأخطاء
    check("الكراسة فاضية في الأول", plus.mistakes_count(UID) == 0, plus.mistakes_count(UID))

    db.record_answer(UID, 1, 0, False, q.get("q", ""))
    check("غلطة اتسجلت", plus.mistakes_count(UID) == 1, plus.mistakes_count(UID))
    row = plus.mistake_rows(UID)[0]
    check("الغلطة على السؤال الصح", int(row["qidx"]) == 0 and int(row["level"]) == 1, row)
    check("مرة واحدة", int(row["hits"]) == 1, row)

    db.record_answer(UID, 1, 0, False, q.get("q", ""))
    row = plus.mistake_rows(UID)[0]
    check("التكرار بيزيد", int(row["hits"]) == 2, row)

    txt, kb = plus.mistakes_text(UID)
    check("الكراسة فيها السؤال", "كراسة أخطائي" in txt and "1)" in txt, txt[:200])
    check("زرار تفاصيل السؤال", any(k.startswith("px:mis:1:0") for k in kb_keys(kb)), kb_keys(kb))
    check("زرار CSV", "px:miscsv" in kb_keys(kb), kb_keys(kb))

    detail, dkb = plus.mistake_detail_text(UID, 1, 0)
    check("التفاصيل فيها الصح", "✅" in detail, detail[:200])
    check("التفاصيل فيها عدد الغلطات", "مرتين" in detail or "2 مرة" in detail or "مرة" in detail,
          detail[-200:])
    check("زرار قفل السؤال", any(k.startswith("px:misok:1:0") for k in kb_keys(dkb)), kb_keys(dkb))

    # الإجابة الصح بعد الغلط بتقفل السؤال أوتوماتيك
    db.record_answer(UID, 1, 0, True, q.get("q", ""))
    check("الصح بيقفل السؤال", plus.mistakes_count(UID) == 0, plus.mistakes_count(UID))
    check("الإجمالي لسه فاكر", plus.mistakes_total(UID) == 1, plus.mistakes_total(UID))

    # غلطة تانية بترجّعه مفتوح
    db.record_answer(UID, 1, 1, False, "سؤال تاني")
    check("غلطة جديدة فتحت سؤال تاني", plus.mistakes_count(UID) == 1, plus.mistakes_count(UID))

    csv_bytes = plus.mistakes_csv(UID)
    check("CSV فيه هيدر", csv_bytes.decode("utf-8-sig").splitlines()[0].startswith("level,question"), csv_bytes[:60])
    check("CSV فيه صفين", len(csv_bytes.decode("utf-8-sig").strip().splitlines()) == 3,
          csv_bytes.decode("utf-8-sig"))

    check("القفل اليدوي شغال", plus.master_mistake(UID, 1, 1) and plus.mistakes_count(UID) == 0,
          plus.mistakes_count(UID))

    # الكول باكس
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:mistakes"), ctx)
    check("زر الكراسة شغال", bool(SEEN) and "كراسة" in SEEN[-1][1], SEEN[-1][1][:60] if SEEN else "")
    DOCS.clear()
    await plus.on_callback(FakeUpdate(data="px:miscsv"), ctx)
    check("زر CSV بيبعت ملف", bool(DOCS) and DOCS[-1][0] == "qureo-mistakes.csv", DOCS[:1])

    # ---------------- أحسن وقت مذاكرة
    HUID = 555
    hour, hits, total = plus.best_hour(HUID)
    check("مفيش داتا يعني None", hour is None, (hour, hits, total))

    tz = plus.now().tzinfo or dt.timezone.utc
    # ٥ أنشطة الساعة ٧ مساءً بالتوقيت المحلي + ٢ الساعة ٩ صباحاً
    def utc_ts(local_hour):
        local = dt.datetime.now(tz).replace(hour=local_hour, minute=5, second=0, microsecond=0)
        return local.astimezone(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    for _ in range(5):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (HUID, "xp", "quiz:10", utc_ts(19)))
    for _ in range(2):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (HUID, "xp", "quiz:10", utc_ts(9)))

    hour, hits, total = plus.best_hour(HUID)
    check("أحسن ساعة 19", hour == 19, (hour, hits, total))
    check("عدد الأنشطة 7", total == 7, total)
    check("أنشطة الساعة 5", hits == 5, hits)

    txt, kb = plus.best_hour_text(HUID)
    check("النص فيه الساعة", "19:00" in txt, txt[:200])
    check("زرار ظبط التذكير", "px:sethour:19" in kb_keys(kb), kb_keys(kb))

    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:sethour:19"), ctx)
    check("ظبط التذكير فعلاً", plus.reminder_at(UID) == "19:00", plus.reminder_at(UID))
    check("إحصائية الساعة للساعة الصح", plus.hour_histogram(HUID)[19] == 5, plus.hour_histogram(HUID))
    check("رسالة تأكيد", bool(SEEN) and "19:00" in SEEN[-1][1], SEEN[-1][1][:80] if SEEN else "")

    up = FakeUpdate()
    await plus.cmd_besthour(up, ctx)
    check("أمر /besthour شغال", bool(up.message.replies) and "أحسن وقت" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")
    up = FakeUpdate()
    await plus.cmd_mistakes(up, ctx)
    check("أمر /mistakes شغال", bool(up.message.replies) and "كراسة" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")

    # زرار الكراسة في الرئيسية
    flat = []
    for row in plus.home_rows(UID):
        if isinstance(row, dict):
            flat.append(row.get("callback_data", ""))
        elif isinstance(row, (list, tuple)):
            for b in row:
                flat.append(getattr(b, "callback_data", ""))
        else:
            flat.append(getattr(row, "callback_data", ""))
    check("زرار الكراسة في الرئيسية", "px:mistakes" in flat, flat[-8:])
    check("زرار أحسن وقت في الرئيسية", "px:besthour" in flat, flat[-8:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات كراسة الأخطاء وأحسن وقت مذاكرة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
