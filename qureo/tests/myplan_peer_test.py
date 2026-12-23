#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار خطة أسبوعية شخصية ودقتي مقابل مستواي (كوريو).

    python tests/myplan_peer_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-mp-")
os.environ["DB_PATH"] = str(Path(TMP) / "mp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
SEEN = []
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

    # ---------------- خطة أسبوعية شخصية
    plan = plus.personal_plan(UID)
    check("الخطة 7 أيام", len(plan) == 7, len(plan))
    check("كل يوم له مهمة", all(p[1] for p in plan), plan[:2])
    check("التواريخ متتالية", (plan[1][0] - plan[0][0]).days == 1, plan[:2])

    txt, kb = plus.personal_plan_text(UID)
    keys = kb_keys(kb)
    check("عنوان الخطة", "خطتي الأسبوع" in txt, txt[:60])
    check("فيها النهارده", "النهارده" in txt, txt[:200])
    check("فيها بكرة", "بكرة" in txt, txt[:300])
    check("زرار ابدأ", any(k.startswith("px:") or k.startswith("lv:") for k in keys), keys)
    check("زرار هبدأ بإيه", "px:next" in keys, keys)

    # الخطة بتتغير مع الداتا
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,due) VALUES(?,?,?,?)",
               (UID, 1, 0, plus.today().isoformat()))
    plan2 = plus.personal_plan(UID)
    check("المراجعة بقت أول مهمة", "بطاقة" in plan2[0][1] or "راجع" in plan2[0][1], plan2[0])

    # ---------------- دقتي مقابل مستواي
    txt, kb = plus.peer_accuracy_text(UID)
    check("مفيش داتا بتقول جاوب", "لسه ما جاوبتش" in txt, txt[:120])

    for i in range(4):
        db.record_answer(UID, 1, i, True, "س%d" % i)
    db.record_answer(UID, 1, 4, False, "س5")
    plus._exec("UPDATE students SET last_level=1 WHERE user_id=?", (UID,))

    # زملاء في نفس المستوى
    db.register_user(801, "زميل أ", "g2", "")
    db.register_user(802, "زميل ب", "g2", "")
    plus._exec("UPDATE students SET last_level=1 WHERE user_id IN (801,802)")
    for uid, ok_n, bad_n in ((801, 2, 2), (802, 1, 3)):
        for i in range(ok_n):
            db.record_answer(uid, 1, 10 + i, True, "ز")
        for i in range(bad_n):
            db.record_answer(uid, 1, 20 + i, False, "ز")

    d = plus.peer_accuracy(UID)
    check("دقتي 80%", d["mine"]["acc"] == 80, d)
    check("متوسط الزمايل 38%", d["avg"] == 38, d)
    check("2 زمايل", d["peers"] == 2, d)
    check("فوق المتوسط", d["gap"] > 0, d)

    txt, kb = plus.peer_accuracy_text(UID)
    check("النص فيه دقتي", "80%" in txt, txt[:200])
    check("النص فيه المتوسط", "38%" in txt, txt[:300])
    check("النص بيقول أعلى", "أعلى من متوسط" in txt, txt[:400])

    # زميل أعلى مني
    db.touch_student(803, "t", "زميل ج")
    db.register_user(803, "زميل ج", "g2", "")
    db.record_answer(803, 1, 0, True, "ز")
    plus._exec("UPDATE students SET last_level=1 WHERE user_id=803")
    for i in range(1, 8):
        db.record_answer(803, 1, i, True, "ز")
    d = plus.peer_accuracy(UID)
    check("فيه زميل أعلى", d["better"] >= 1, d)

    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:myplan"), ctx)
    check("زر الخطة شغال", bool(SEEN) and "خطتي" in SEEN[-1][1], SEEN[-1][1][:60] if SEEN else "")
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:peeracc"), ctx)
    check("زر المقارنة شغال", bool(SEEN) and "مستواي" in SEEN[-1][1], SEEN[-1][1][:60] if SEEN else "")
    up = FakeUpdate()
    await plus.cmd_myplan(up, ctx)
    check("أمر /myplan شغال", bool(up.message.replies) and "خطتي" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")
    up = FakeUpdate()
    await plus.cmd_peeracc(up, ctx)
    check("أمر /peeracc شغال", bool(up.message.replies) and "مستواي" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")

    flat = []
    for row in plus.home_rows(UID):
        if isinstance(row, dict):
            flat.append(row.get("callback_data", ""))
        elif isinstance(row, (list, tuple)):
            for b in row:
                flat.append(getattr(b, "callback_data", ""))
        else:
            flat.append(getattr(row, "callback_data", ""))
    check("زر الخطة في الرئيسية", "px:myplan" in flat, flat[-10:])
    check("زر المقارنة في الرئيسية", "px:peeracc" in flat, flat[-10:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الخطة الشخصية والمقارنة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
