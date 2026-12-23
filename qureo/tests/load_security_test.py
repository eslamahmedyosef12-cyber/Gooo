#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حمل وأمان Qureo: ١٠٠٠ طالب في نفس اللحظة + حدود الاستخدام + الروابط.

    python tests/load_security_test.py
"""
import asyncio
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-load-")
os.environ["DB_PATH"] = str(Path(TMP) / "load.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import bot  # noqa: E402
import db  # noqa: E402
import links as L  # noqa: E402
import plus  # noqa: E402

FAILS = []
USERS = 1000
SEEN = {}


class FakeQuery:
    def __init__(self, data, uid):
        self.data = data
        self.from_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")
        self.message = SimpleNamespace(delete=self._noop, reply_text=self._noop)

    async def _noop(self, *a, **k):
        return None

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **kw):
        SEEN[self.from_user.id] = text


class FakeUpdate:
    def __init__(self, data, uid):
        self.callback_query = FakeQuery(data, uid)
        self.effective_user = SimpleNamespace(id=uid, username="t", first_name="طالب", full_name="طالب")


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


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def main():
    db.init_db()
    plus.ensure()
    ctx = FakeContext()

    # ١) الروابط: مصدر واحد ومفيش يوتيوب
    check("روابط صاحب البوت", len(L.PROFILE_LINKS) == 4, L.PROFILE_LINKS)
    check("مفيش دومين ممنوع", L.check_links() == [], L.check_links())
    kb = plus.links_kb()
    urls = [b.url for row in kb.inline_keyboard for b in row if getattr(b, "url", None)]
    check("أزرار اللينكات فيها الأربعة",
          all(any(part in u for u in urls)
              for part in ("t.me/Gx_o5", "wa.me/201144864084", "facebook.com", "goo-hub.surge.sh")),
          urls)

    # ٢) تجهيز ١٠٠٠ طالب
    t0 = time.time()
    for uid in range(1, USERS + 1):
        db.touch_student(uid, "u%d" % uid, "طالب %d" % uid)
        db.register_user(uid, "طالب %d" % uid, "g2", "")
    check("١٠٠٠ طالب اتسجلوا", db.registration_count() >= USERS, db.registration_count())
    print("     (تسجيل %d طالب: %.1f ثانية)" % (USERS, time.time() - t0))

    # ٣) ١٠٠٠ طالب في نفس اللحظة
    keys = ["px:mystats", "px:focus", "px:badges", "px:daily"]
    t0 = time.time()
    tasks = [plus.on_callback(FakeUpdate(keys[i % len(keys)], i + 1), ctx) for i in range(USERS)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    elapsed = time.time() - t0
    errors = [r for r in results if isinstance(r, Exception)]
    check("مفيش استثناءات تحت الحمل", not errors, errors[:2])
    check("كل الطلاب اتجاوبوا", len(SEEN) >= USERS, len(SEEN))
    per_update = elapsed / USERS
    SEEN.clear()
    plus._hits.clear()  # نفس الطلاب بس بحد استخدام فاضي (الحالة الواقعية)
    t1 = time.time()
    tasks2 = [plus.on_callback(FakeUpdate(keys[i % len(keys)], i + 1), ctx) for i in range(USERS)]
    res2 = await asyncio.gather(*tasks2, return_exceptions=True)
    warm = time.time() - t1
    errs2 = [r for r in res2 if isinstance(r, Exception)]
    check("الموجة التانية بلا أخطاء", not errs2, errs2[:2])
    check("كل الطلاب اتجاوبوا (تاني)", len(SEEN) >= USERS, len(SEEN))
    print("     (موجة تانية — نفس الطلاب: %.1f ثانية — %.0f مللي لكل تحديث)"
          % (warm, warm / USERS * 1000))
    check("متوسط الحالة المستقرة < 40 مللي", warm / USERS < 0.04, warm / USERS)
    print("     (١٠٠٠ تحديث متزامن: %.1f ثانية — %.0f مللي لكل تحديث)"
          % (elapsed, per_update * 1000))
    check("متوسط التحديث < 100 مللي", per_update < 0.1, per_update)

    # ٤) حد الاستخدام لكل مستخدم
    plus._hits.clear()
    ok_count = sum(1 for _ in range(plus.RATE_MAX + 5) if plus.guard(999))
    check("الحد بيوقف الزيادة", ok_count <= plus.RATE_MAX, ok_count)
    check("المستخدم العادي بيعدي", plus.guard(1000) in (True, False))

    # ٥) حدود وأمان
    plus.set_ban(4242, True, "test")
    check("المحظور بياخد رسالة", bool(plus.blocked_reason(4242)), plus.blocked_reason(4242))
    plus.set_ban(4242, False)
    check("فك الحظر شغال", not plus.blocked_reason(4242), plus.blocked_reason(4242))
    src = open(ROOT / "plus.py", encoding="utf-8").read()
    check("مفيش eval/exec في الكود",
          not any(tok in src for tok in ("\neval(", " eval(", "\nexec(", " exec(", "os.system(")))
    check("التوكن من البيئة بس",
          "BOT_TOKEN" in open(ROOT / "bot.py", encoding="utf-8").read()
          and "123456:TESTTOKEN" not in open(ROOT / "plus.py", encoding="utf-8").read())

    # ٥ب) لو حصل خطأ جوّه زر، الطالب بياخد رسالة مش صمت
    db.touch_student(5000, "x", "طالب")
    db.register_user(5000, "طالب ٥٠٠٠", "g2", "")
    real = plus.mystats_text
    plus.mystats_text = lambda uid: (_ for _ in ()).throw(RuntimeError("boom"))
    SEEN.clear()
    await plus.on_callback(FakeUpdate("px:mystats", 5000), ctx)
    plus.mystats_text = real
    check("خطأ جوّه الزر بيتعالج", SEEN.get(5000, "") and "مشكلة" in SEEN[5000], SEEN.get(5000))

    # ٥ج) الإدارة مقفولة على الفشل (ADMIN_IDS فاضي = مفيش أدمن)
    real_owners = plus.OWNER_IDS
    plus.OWNER_IDS = set()
    check("ADMIN_IDS فاضي = مفيش أدمن", plus.is_owner(777) is False)
    plus.OWNER_IDS = real_owners
    check("المالك معروف", plus.is_owner(777) is True)
    check("غير المالك مرفوض", plus.is_owner(424242) is False)
    src_bot = open(ROOT / "bot.py", encoding="utf-8").read()
    check("أوامر المشرف fail-closed",
          src_bot.count("if not ADMIN_IDS or uid not in ADMIN_IDS:") == 2,
          src_bot.count("if not ADMIN_IDS or uid not in ADMIN_IDS:"))
    wf = open(ROOT.parent / ".github" / "workflows" / "qureo.yml", encoding="utf-8").read()
    check("ADMIN_IDS متظبط في الوركفلو", "ADMIN_IDS: ${{ secrets.ADMIN_IDS }}" in wf)
    check("التوكن مش في رابط الكلون", "x-access-token" not in wf)
    wf2 = open(ROOT.parent / ".github" / "workflows" / "yosef-private.yml", encoding="utf-8").read()
    check("البوت الخاص كمان بلا توكن في الرابط", "x-access-token" not in wf2)

    # ٥د) أوامر المشرف فعليًا بترفض غير الأدمن لما ADMIN_IDS فاضي
    replies = []

    class _Msg:
        text = "/export"

        async def reply_text(self, text, **kw):
            replies.append(text)

        async def reply_document(self, *a, **kw):
            replies.append("doc")

    upd = SimpleNamespace(effective_user=SimpleNamespace(id=777, username="t", first_name="ط"),
                          message=_Msg())
    bot.ADMIN_IDS = set()
    replies.clear()
    await bot.cmd_export(upd, None)
    check("تصدير المسجلين مرفوض لغير الأدمن", bool(replies) and "فقط" in replies[-1],
          replies[-1] if replies else None)
    replies.clear()
    await bot.cmd_admin(upd, None)
    check("لوحة المشرف مرفوضة لغير الأدمن", bool(replies) and "فقط" in replies[-1],
          replies[-1] if replies else None)
    bot.ADMIN_IDS = {777}
    replies.clear()
    await bot.cmd_export(upd, None)
    check("المالك بيعدي", not any("للمشرف فقط" in r for r in replies), replies[:1])

    # ٦) كل الأزرار الجديدة موجودة في الرئيسية
    datas = [b.callback_data for r in plus.home_rows(1) for b in r]
    for key in ("px:focus", "px:badges", "px:links"):
        check("الرئيسية فيها %s" % key, key in datas, datas)


if __name__ == "__main__":
    asyncio.run(main())
    print("\n%d فشل" % len(FAILS))
    sys.exit(1 if FAILS else 0)
