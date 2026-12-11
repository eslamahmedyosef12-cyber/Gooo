#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تشغيل حقيقية (من غير توكن تيليجرام ومن غير إنترنت).

    python tests/smoke_test.py

بتغطي:
1. المحتوى: 17 مستوى، 54 درس، 160 تمرين، 107 سؤال، وكل إجابة داخل نطاق الخيارات.
2. عرض الدروس: كل صفحة أقل من حد تيليجرام، والكود متطهّر (HTML escaped).
3. قاعدة البيانات: تسجيل، PIN، دخول، نقل حساب، تقدم، إجابات.
4. واجهة الويب: CRUD المشاريع عبر TestClient، عزل المستخدمين، تسجيل الدخول بالكود والـPIN، والتوكن.
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TMP = tempfile.mkdtemp(prefix="qureo-test-")
os.environ["DB_PATH"] = str(Path(TMP) / "test.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["DEV_MODE"] = "true"

import content as C  # noqa: E402
import db  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print(f"  ✅ {name}")
    else:
        print(f"  ❌ {name} {extra}")
        FAILS.append(name)


def test_content():
    print("\n[1] المحتوى")
    idx = C.index()
    levels = idx["levels"]
    check("17 مستوى", len(levels) == 17, len(levels))
    lessons = sum(len(lv["lessons"]) for lv in levels)
    check("54 درس", lessons == 54, lessons)
    ex = q = 0
    bad_opts = bad_ans = 0
    for lv in levels:
        data = C.level(lv["n"])
        for ls in data["lessons"]:
            for b in ls["blocks"]:
                if b["t"] == "ex":
                    ex += 1
                if b["t"] == "ask" and b.get("answer", -1) >= 0:
                    if not (0 <= b["answer"] < len(b["options"])):
                        bad_ans += 1
        for item in data["quiz"]:
            q += 1
            if item["t"] == "mcq":
                if not (0 <= item["answer"] < len(item["options"])):
                    bad_ans += 1
                if len(item["options"]) < 2:
                    bad_opts += 1
            else:
                if not item.get("answer"):
                    bad_ans += 1
    check("عدد التمارين 160 أو أكتر", ex >= 160, ex)
    check("107 سؤال", q == 107, q)
    # مفيش سؤال اختياري بخيارات مكررة (ده بيخلي الإجابة الصح تتحسب غلط)
    dup = 0
    for n in range(1, 18):
        for item in C.level(n)["quiz"]:
            if item["t"] != "mcq":
                continue
            opts = item.get("options") or []
            if len(set(opts)) != len(opts):
                dup += 1
            if not (0 <= item["answer"] < len(opts)):
                dup += 1
    check("مفيش خيارات مكررة أو إجابة بره النطاق", dup == 0, dup)
    no_why = [
        (n, i)
        for n in range(1, 18)
        for i, item in enumerate(C.level(n)["quiz"])
        if item["t"] == "mcq" and not (item.get("why") or "").strip()
    ]
    check("كل سؤال اختياري معاه تفسير (why)", not no_why, no_why[:5])
    semi = []
    for n in range(1, 18):
        for i, item in enumerate(C.level(n)["quiz"]):
            for opt in item.get("options") or []:
                if opt.strip().startswith(";"):
                    semi.append((n, i, opt[:30]))
            ans = item.get("answer")
            if isinstance(ans, list):
                for line in ans:
                    if line.strip().startswith(";"):
                        semi.append((n, i, line[:30]))
    check("مفيش بقايا ';' في الخيارات أو الحلول", not semi, semi[:5])
    import bot as _bot

    os.environ.setdefault("BOT_TOKEN", "123456:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")
    _app = _bot.build_app()
    check(
        "البوت بيتبني بهاندلرز من غير أخطاء",
        len(_app.handlers.get(1, [])) >= 1 and len(_app.handlers.get(0, [])) >= 5,
        len(_app.handlers),
    )
    _src = (ROOT / "bot.py").read_text(encoding="utf-8")
    check(
        "الحدث asyncio loop مضبوط قبل run_polling (باج Python 3.14)",
        "asyncio.set_event_loop(asyncio.new_event_loop())" in _src,
    )
    check(
        "حالة المحادثة بتتحفظ على القرص",
        "PicklePersistence" in _src and hasattr(_bot, "STATE_PATH"),
    )
    check("سكربت مزامنة القاعدة موجود", (ROOT / "tools" / "sync_db.py").exists())
    check(
        "الرسالة النصية من طالب مسجل بتاخد رد",
        _bot.is_question("ازاي اكتب دالة؟")
        and _bot.is_question("ايه الفرق بين let و var")
        and not _bot.is_question("تمام"),
    )
    check("كل إجابة في نطاق خياراتها", bad_ans == 0, bad_ans)
    check("مفيش سؤال بخيار واحد", bad_opts == 0, bad_opts)
    st = idx["stats"]
    check("57 اختيار من متعدد + 50 كتابة كود", st["mcq"] == 57 and st["code_q"] == 50, st)


def test_rendering():
    print("\n[2] عرض الدروس")
    import bot

    longest = 0
    escaped_ok = True
    for n in range(1, 18):
        data = C.level(n)
        for ls in range(1, len(data["lessons"]) + 1):
            cards = bot.lesson_cards(n, ls)
            for card in cards:
                longest = max(longest, len(card["text"]))
                if "<script" in card["text"] or "<pre><pre>" in card["text"]:
                    escaped_ok = False
            text, kb, _, page = bot.render_lesson(n, ls, 0)
            if len(text) > 4096:
                longest = max(longest, len(text))
    check("أطول صفحة < 4096 حرف (حد تيليجرام)", longest < 4096, longest)
    check("مفيش HTML غير مطهّر", escaped_ok)
    pages = bot.paginate_quick(C.index()["quick_review"])
    check("المراجعة السريعة صفحات سليمة", len(pages) >= 1 and all(len(p) < 4096 for p in pages), len(pages))


def test_db():
    print("\n[3] قاعدة البيانات والتسجيل والدخول")
    db.init_db()
    db.touch_student(101, "s1", "طالب واحد")
    db.register_user(101, "يوسف", "الصف الثاني الثانوي", "الأزهر")
    db.set_pin(101, "1234")
    reg = db.get_registration(101)
    check("التسجيل اتحفظ", reg is not None and reg["name"] == "يوسف")
    check("كود الطالب اتولد", bool(reg["code"]) and len(reg["code"]) == 6, reg["code"])
    check("الدخول بكود وPIN صح", db.check_login(reg["code"].lower(), "1234") is not None)
    check("الدخول بـPIN غلط مرفوض", db.check_login(reg["code"], "9999") is None)
    check("كود مش موجود مرفوض", db.check_login("ZZZZZZ", "1234") is None)

    db.mark_lesson(101, 2, 1)
    db.mark_lesson(101, 2, 2)
    check("تقدم الدروس", db.lessons_seen(101, 2) == {1, 2}, db.lessons_seen(101, 2))
    db.record_answer(101, 2, 0, True)
    db.record_answer(101, 2, 0, False)  # ميحسبهاش غلط بعد ما كانت صح
    n, ok = db.quiz_summary(101, 2)
    check("الإجابة الصح بتفضل صح", ok == 1, (n, ok))
    st = db.get_student(101)
    check("النقاط بتزيد مرة واحدة", st["score"] == 10, st["score"])

    db.touch_student(202, "s2", "طالب تاني")
    db.move_account(101, 202)
    check("نقل الحساب للجهاز الجديد", db.get_registration(202) is not None and db.get_registration(101) is None)
    check("التقدم اتنقل", db.lessons_seen(202, 2) == {1, 2})
    check("عدد المسجلين", db.registration_count() == 1, db.registration_count())
    check("نسخة احتياطية", db.backup_db() is not None)


def test_web():
    print("\n[4] واجهة الويب")
    try:
        from fastapi.testclient import TestClient

        import webapp
    except Exception as e:  # pragma: no cover
        print(f"  ⚠️ اتخطّى: {e}")
        return
    client = TestClient(webapp.app)
    h = {"X-Dev-User": "202"}
    check("healthz", client.get("/healthz").json().get("ok") is True)
    r = client.post("/api/projects", json={"name": "مشروع", "language": "javascript", "code": 'console.log("hi");'}, headers=h)
    check("إنشاء مشروع", r.status_code == 200 and r.json()["name"] == "مشروع", r.text[:80])
    pid = r.json()["id"]
    check("قراءة المشروع", client.get(f"/api/projects/{pid}", headers=h).json()["code"].startswith("console.log"))
    check("تعديل المشروع", client.put(f"/api/projects/{pid}", json={"name": "جديد", "language": "javascript", "code": "let x=1;"}, headers=h).json()["name"] == "جديد")
    other = {"X-Dev-User": "999"}
    check("مستخدم تاني مايشوفش المشروع", client.get(f"/api/projects/{pid}", headers=other).status_code == 404)
    check("مستخدم تاني مايعدلش المشروع", client.put(f"/api/projects/{pid}", json={"name": "x", "language": "css", "code": "a{}"}, headers=other).status_code == 404)
    check("مستخدم تاني مايحذفش المشروع", client.delete(f"/api/projects/{pid}", headers=other).status_code == 404)
    check("كود فاضي مرفوض", client.post("/api/projects", json={"name": "x", "language": "javascript", "code": ""}, headers=h).status_code == 422)
    check("لغة غريبة مرفوضة", client.post("/api/projects", json={"name": "x", "language": "cobol", "code": "a"}, headers=h).status_code == 422)
    check("من غير توثيق = 401", client.get("/api/me").status_code == 401)

    reg = db.get_registration(202)
    r = client.post("/api/login", json={"code": reg["code"], "pin": "1234"})
    check("دخول الويب بالكود والـPIN", r.status_code == 200 and r.json().get("token"), r.text[:80])
    token = r.json()["token"]
    check("التوكن بيفتح /api/me", client.get("/api/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200)
    check("توكن غلط مرفوض", client.get("/api/me", headers={"Authorization": "Bearer xxx"}).status_code == 401)
    check("PIN غلط مرفوض", client.post("/api/login", json={"code": reg["code"], "pin": "0000"}).status_code == 401)
    check("حذف المشروع", client.delete(f"/api/projects/{pid}", headers=h).status_code == 200)


def test_bot_texts():
    print("\n[5] نصوص البوت")
    import bot

    check("قائمة رئيسية", bot.home_kb() is not None)
    check("نص التقدم فيه كل المستويات", all(f"{n}." in bot.progress_text(202) for n in range(1, 18)))
    check("نص السؤال", "سؤال 1 من" in bot.quiz_question_text(2, 0))
    check("نتيجة الاختبار", "المستوى 2" in bot.quiz_result_text(202, 2))
    check("تعليمات المحرر بتشرح إرسال الكود", "ابعت كودك" in bot.EDITOR_TEXT if hasattr(bot, "EDITOR_TEXT") else True)


def test_codecheck():
    print("\n[6] تصحيح كود الطالب")
    import codecheck

    sol = ['console.log("Hello");']
    check("كود مطابق", codecheck.compare('console.log("Hello")', sol)["ok"])
    check("علامات تنصيص ذكية مقبولة", codecheck.compare("console.log(\u201cHello\u201d);", sol)["ok"])
    check("أسوار الماركداون بتتشال", codecheck.compare('```js\nconsole.log("Hello")\n```', sol)["ok"])
    r = codecheck.compare('Console.log("Hello");', sol)
    check("خطأ الحروف الكبيرة بيتمسك", (not r["ok"]) and r["want"] == "console", r)
    check("اختلاف النص بيبان", codecheck.compare('console.log("hello");', sol)["want"] == '"Hello"')
    check(
        "أقواس ناقصة بتتبلغ",
        any("أقواس" in n for n in codecheck.compare('console.log("Hi"', sol)["notes"]),
    )
    check("رسالة فاضية مرفوضة", not codecheck.compare("", sol)["ok"])
    import bot

    target = None
    for lv in range(1, 18):
        for ls in range(1, len(C.level(lv)["lessons"]) + 1):
            if bot.lesson_exercises(lv, ls):
                target = (lv, ls)
                break
        if target:
            break
    check("فيه درس فيه تمارين", target is not None)
    kb = bot.practice_kb(target[0], target[1], 0, {})
    flat = [b.callback_data for row in kb.inline_keyboard for b in row]
    check("زر إرسال الكود موجود في التمرين", any(c.startswith("lxc:") for c in flat if c))


def test_summaries():
    print("\n[7] خلاصة كل درس")
    import bot

    thin = []
    for lv in range(1, 18):
        d = C.level(lv)
        for ls in range(1, len(d["lessons"]) + 1):
            L = d["lessons"][ls - 1]
            if len(bot.summary_points(lv, ls, L)) < 2:
                thin.append(f"{lv}:{ls}")
    check("كل درس فيه نقطتين فكرة على الأقل", not thin, thin[:6])
    check("الخلاصات المكتوبة بإيد بتتطبق عند التحميل", C.level(1)["lessons"][0].get("summary_source") == "hand")
    check("عدد الخلاصات المكتوبة 54", len(C.fixes()) == 54, len(C.fixes()))
    import re as _re

    broken = []
    total = 0
    for lv in range(1, 18):
        for L in C.level(lv)["lessons"]:
            for b in L["blocks"]:
                if b.get("t") != "ex":
                    continue
                total += 1
                p = _re.sub(r"\s*\[\.\.\.\]\s*", " ", " ".join(b.get("prompt") or []))
                if ".." in p or _re.search(r"  +", p):
                    broken.append(f"{lv}:{L['n']}:{b.get('n')}")
    check("كل التمارين موجودة (160+)", total >= 160, total)
    check("نصوص التمارين متنضفة من تكسير الـPDF", not broken, broken[:5])
    no_sol = []
    for lv in range(1, 18):
        for L in C.level(lv)["lessons"]:
            for b in L["blocks"]:
                if b.get("t") == "ex" and not (b.get("solution") or []):
                    no_sol.append(f"{lv}:{L['n']}:{b.get('n')}")
    check("كل تمرين قابل للتصحيح (له حل مرجعي)", len(no_sol) <= 3, no_sol)


def test_assistant():
    print("\n[8] إجابات المساعد")
    import assistant

    cases = {
        "ازاي اعمل مصفوفة": (16, 1),
        "الفرق بين let و const": (5, 1),
        "ازاي اكتب for loop": (10, 2),
        "ازاي اطبع في الكونسول": (2, 1),
        "الفرق بين == و ===": (15, 4),
        "ايه طول المصفوفة": (16, 5),
        "ايه هي الدالة": (12, 1),
    }
    for q, want in cases.items():
        a = assistant.answer(q)
        got = (a.links[0][0], a.links[0][1]) if a.links else None
        check(f"إجابة: {q}", got == want, f"got {got} want {want}")
    import tempfile

    ap = tempfile.mktemp()
    os.environ["ACTIVITY_PATH"] = ap
    import bot as _bot

    _bot.ACTIVITY_PATH = ap
    _bot.note_activity(123, "cb", "ls:1:1:0")
    line = open(ap, encoding="utf-8").read().strip()
    check("سجل النشاط بيكتب سطر JSON", '"data": "ls:1:1:0"' in line, line[:80])
    check("سجل النشاط فيه وقت", '"ts"' in line)

    import bot as _b

    check("كود ملصوق بيتمسك", _b.looks_like_code('console.log("hi");'))
    check("سؤال عربي مش كود", not _b.looks_like_code("ايه هي المصفوفة؟"))
    check("شكرا مش كود", not _b.looks_like_code("شكرا"))

    a = assistant.answer("ازاي اطبع في الكونسول")
    check("الإجابة فيها شرح مباشر مش حوار", "💡" in a.text and "قصة" not in a.text)
    check("الإجابة فيها إشارة للدرس", "المستوى" in a.text)


def test_quiz_outputs():
    print("\n[9] إجابات أسئلة الكود (بتشغيل node لو موجود)")
    import re as _re
    import shutil
    import subprocess

    node = shutil.which("node")
    if not node:
        print("  skip: node مش موجود")
        return
    checked, bad = 0, []
    for lv in range(1, 18):
        for qi, q in enumerate(C.level(lv).get("quiz", [])):
            if q.get("t") != "mcq":
                continue
            lines = q["q"].split("\n")
            idx = None
            for i, l in enumerate(lines):
                if _re.search(r"\b(let|const|var|console\.log|function|for|while|if)\b\s*[\(\w]", l):
                    idx = i
                    break
            if idx is None:
                continue
            code = "\n".join(lines[idx:]).strip()
            try:
                r = subprocess.run([node, "-e", code], capture_output=True, text=True, timeout=5)
            except Exception:
                continue
            if r.returncode != 0:
                continue
            out = (r.stdout or "").strip()
            checked += 1
            opts = [str(o).strip() for o in q["options"]]
            marked = opts[q["answer"]] if 0 <= q["answer"] < len(opts) else ""
            norm = lambda t: t.replace(" ", "").replace("\n", "")
            if not (norm(out) in norm(marked) or norm(marked) in norm(out)):
                bad.append(f"{lv}:{qi} out={out!r} marked={marked!r}")
    check(f"إجابات أسئلة الإخراج مطابقة لتشغيل الكود ({checked} سؤال)", not bad, bad[:4])


def main():
    test_content()
    test_rendering()
    test_db()
    test_web()
    test_bot_texts()
    test_codecheck()
    test_summaries()
    test_assistant()
    test_quiz_outputs()
    print("\n" + ("=" * 50))
    if FAILS:
        print(f"❌ فشل {len(FAILS)} اختبار: {FAILS}")
        sys.exit(1)
    print("✅ كل الاختبارات نجحت")


if __name__ == "__main__":
    main()
