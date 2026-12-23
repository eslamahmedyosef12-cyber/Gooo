#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار تدريب على أخطائي وترتيبي في مستواي (كوريو).

    python tests/drill_rank_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-dr-")
os.environ["DB_PATH"] = str(Path(TMP) / "dr.db")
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



def find_questions(n=3):
    """أول n سؤال اختيار من متعدد في المنهج."""
    out = []
    for lv in range(1, 12):
        try:
            data = plus.C.level(lv)
        except Exception:  # noqa: BLE001
            continue
        for qi in range(len(data.get("quiz") or [])):
            if plus.q_of(lv, qi):
                out.append((lv, qi))
                if len(out) >= n:
                    return out
    return out

async def run():
    db.init_db()
    plus.ensure()
    db.touch_student(UID, "t", "طالب")
    db.register_user(UID, "يوسف تجربة", "g2", "")
    ctx = FakeContext()

    # ---------------- تدريب على أخطائي
    txt, kb = plus.drill_start(UID)
    check("مفيش تدريب من غير أخطاء", "مفيش أخطاء" in txt, txt[:120])

    # نسجّل ٣ أخطاء
    qs = find_questions(3)
    check("لقينا 3 أسئلة للاختبار", len(qs) == 3, qs)
    for lv, qi in qs:
        db.record_answer(UID, lv, qi, False, "س%d" % qi)
    check("٣ أخطاء اتسجلوا", plus.mistakes_count(UID) == 3, plus.mistakes_count(UID))

    txt, kb = plus.drill_start(UID)
    keys = kb_keys(kb)
    check("التدريب بدأ", "سؤال 1 من 3" in txt, txt[:120])
    check("التدريب فيه اختيارات", any(k.startswith("px:dr:") for k in keys), keys)
    check("فيه زرار وقف", "px:dr:stop" in keys, keys)

    data = plus.drill_state(UID)
    check("حالة التدريب محفوظة", bool(data) and len(data["q"]) == 3, data)

    # نجاوب صح على كل سؤال
    data = plus.drill_state(UID)
    order = [(int(a), int(b)) for a, b in data["q"]]
    first_lv, first_qi = order[0]
    q = plus.q_of(first_lv, first_qi)
    txt, kb = plus.drill_answer(UID, int(q.get("answer", 0)))
    check("رد على السؤال الأول", "صح" in txt or "سؤال 2" in txt, txt[:80])
    check("السؤال الأول اتقفل", plus.mistakes_count(UID) == 2, plus.mistakes_count(UID))

    for lv, qi in order[1:]:
        qq = plus.q_of(lv, qi)
        plus.drill_answer(UID, int(qq.get("answer", 0)))

    txt, kb = plus.drill_finish(UID)
    check("نتيجة التدريب", "خلصت التدريب" in txt, txt[:120])
    check("كل الأخطاء اتقفلت", plus.mistakes_count(UID) == 0, plus.mistakes_count(UID))
    check("التدريب خلص وحالته اتمسحت", plus.drill_state(UID) is None, plus.drill_state(UID))

    # غلط في التدريب بيفضل مفتوح
    extra = find_questions(4)[3]
    db.record_answer(UID, extra[0], extra[1], False, "س غلط")
    plus.drill_start(UID)
    q2 = plus.q_of(extra[0], extra[1])
    wrong = 0 if int(q2.get("answer", 0)) != 0 else 1
    txt, kb = plus.drill_answer(UID, wrong)
    check("الغلط بيسيب السؤال مفتوح", plus.mistakes_count(UID) >= 1, plus.mistakes_count(UID))

    # ---------------- ترتيبي في مستواي
    db.set_level(UID, 2) if hasattr(db, "set_level") else None
    db.register_user(801, "زميل أ", "g2", "")
    db.register_user(802, "زميل ب", "g2", "")
    plus._exec("UPDATE students SET last_level=2, xp=100 WHERE user_id=?", (UID,))
    plus._exec("UPDATE students SET last_level=2, xp=300 WHERE user_id=801")
    plus._exec("UPDATE students SET last_level=2, xp=50 WHERE user_id=802")
    plus._exec("UPDATE students SET last_level=3, xp=999 WHERE user_id=900")

    r = plus.level_rank(UID)
    check("مستواي 2", r["level"] == 2, r)
    check("ترتيبي #2", r["rank"] == 2, r)
    check("عدد طلاب المستوى 3", r["total"] == 3, r)
    check("فاضل 201 للأول", r["gap"] == 201, r)
    check("طلاب مستوى تاني مش محسوبين", r["top"] == 300, r)

    txt, kb = plus.level_rank_text(UID)
    check("النص فيه ترتيبي", "#2" in txt and "المستوى" in txt, txt[:200])
    check("النص فيه الفرق", "201" in txt, txt[:300])

    plus._exec("UPDATE students SET xp=400 WHERE user_id=?", (UID,))
    txt, kb = plus.level_rank_text(UID)
    check("لما أبقى الأول", "الأول" in txt or "#1" in txt, txt[:200])

    # ---------------- الواجهة
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:drill"), ctx)
    check("زر التدريب شغال", bool(SEEN) and ("تدريب" in SEEN[-1][1]), SEEN[-1][1][:60] if SEEN else "")
    SEEN.clear()
    await plus.on_callback(FakeUpdate(data="px:lvlrank"), ctx)
    check("زر ترتيبي شغال", bool(SEEN) and "ترتيبي" in SEEN[-1][1], SEEN[-1][1][:60] if SEEN else "")
    up = FakeUpdate()
    await plus.cmd_drill(up, ctx)
    check("أمر /drill شغال", bool(up.message.replies) and "تدريب" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")
    up = FakeUpdate()
    await plus.cmd_lvlrank(up, ctx)
    check("أمر /levelrank شغال", bool(up.message.replies) and "ترتيبي" in up.message.replies[-1][0],
          up.message.replies[-1][0][:60] if up.message.replies else "")

    # كراسة الأخطاء فيها الأزرار الجديدة
    db.record_answer(UID, extra[0], extra[1], False, "س")
    txt, kb = plus.mistakes_text(UID)
    keys = kb_keys(kb)
    check("زرار التدريب في الكراسة", "px:drill" in keys, keys)
    check("زرار الترتيب في الكراسة", "px:lvlrank" in keys, keys)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التدريب والترتيب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
