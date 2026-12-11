# -*- coding: utf-8 -*-
"""طبقة المحتوى: تحميل المستويات عند الطلب فقط (مش كل المذكرة في الذاكرة)."""
import json
import re
from functools import lru_cache
from pathlib import Path

import textfix

CONTENT_DIR = Path(__file__).resolve().parent / "content"


@lru_cache(maxsize=1)
def index() -> dict:
    """فهرس صغير: عناوين المستويات والدروس + مراجعة سريعة."""
    return json.loads((CONTENT_DIR / "index.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def fixes() -> dict:
    """الخلاصات المكتوبة بإيد (تتطبق فوق المحتوى المستخرج من الـPDF)."""
    p = CONTENT_DIR / "summary_fixes.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def level(n: int) -> dict:
    """مستوى واحد كامل (شرح + تمارين + اختبار)."""
    path = CONTENT_DIR / "levels" / f"{int(n):02d}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    fix = fixes()
    if fix:
        for lesson in data.get("lessons", []):
            pts = fix.get(f"{int(n)}:{lesson.get('n')}")
            if pts:
                lesson["summary"] = list(pts)
                lesson["summary_source"] = "hand"
    tf = text_fixes()
    for lesson in data.get("lessons", []):
        key = f"{int(n)}:{lesson.get('n')}"
        if tf.get("learn", {}).get(key):
            lesson["learn"] = list(tf["learn"][key])
        if lesson.get("learn"):
            lesson["learn"] = textfix.clean_text_list(lesson["learn"])
        if lesson.get("title"):
            lesson["title"] = textfix.clean_text(lesson["title"])
        for idx, b in enumerate(lesson.get("blocks", [])):
            fixed_say = tf.get("say", {}).get(f"{key}:{idx}")
            if fixed_say and b.get("t") == "say":
                b["text"] = fixed_say
            fixed_ask = tf.get("ask", {}).get(f"{key}:{idx}")
            if fixed_ask and b.get("t") == "ask":
                b["q"] = fixed_ask
            fixed_ask_opts = tf.get("ask_opts", {}).get(f"{key}:{idx}")
            if fixed_ask_opts and b.get("t") == "ask":
                b["options"] = list(fixed_ask_opts)
            fixed_prompt = tf.get("ex", {}).get(f"{key}:{idx}")
            if fixed_prompt and b.get("t") == "ex":
                b["prompt"] = list(fixed_prompt)
            fixed_ex_hint = tf.get("ex_hint", {}).get(f"{key}:{idx}")
            if fixed_ex_hint and b.get("t") == "ex":
                b["hint"] = fixed_ex_hint
            fixed_code = tf.get("code", {}).get(f"{key}:{idx}")
            if fixed_code and b.get("t") == "code":
                b["lines"] = list(fixed_code)
            fixed_sol = tf.get("ex_sol", {}).get(f"{key}:{idx}")
            if fixed_sol and b.get("t") == "ex":
                b["solution"] = list(fixed_sol)
    extra = extra_exercises()
    if extra:
        for lesson in data.get("lessons", []):
            for item in extra.get(f"{int(n)}:{lesson.get('n')}", []):
                lesson.setdefault("blocks", []).append(dict(item))
    for lesson in data.get("lessons", []):
        blocks = lesson.get("blocks", [])
        # تمارين "شغّل الكود زي ما هو" ملهاش حل في الأصل، ومفيش زر تشغيل في تيليجرام:
        # بنحوّلها لمهمة "اكتب الكود بإيدك" وحلّها آخر كود قبلها، فتبقى قابلة للتصحيح.
        for idx, b in enumerate(blocks):
            if b.get("t") != "ex" or (b.get("solution") or []):
                continue
            prev = None
            for j in range(idx - 1, -1, -1):
                if blocks[j].get("t") == "code" and blocks[j].get("lines"):
                    prev = blocks[j]
                    break
            after = False
            if not prev:
                # بعض التمارين كودها جاي بعدها مش قبلها (وممكن يكون أكتر من بلوك ورا بعض)
                for j in range(idx + 1, len(blocks)):
                    if blocks[j].get("t") == "code" and blocks[j].get("lines"):
                        prev = blocks[j]
                        after = True
                        lines = list(blocks[j]["lines"])
                        k = j + 1
                        while k < len(blocks) and blocks[k].get("t") == "code" and blocks[k].get("lines"):
                            lines.extend(blocks[k]["lines"])
                            k += 1
                        prev = {"lines": lines}
                        break
            if not prev:
                continue
            b["solution"] = list(prev["lines"])
            where = "اللي بعد التمرين" if after else "اللي فوق"
            # بنحافظ على أي سطر شرح زيادة كان في التمرين (بعد السطر الأول اللي بنستبدله)
            extra_lines = list(b.get("prompt") or [])[1:]
            b["prompt"] = [
                f"اكتب الكود {where} بإيدك في محررك (من غير نسخ ولصق)، وشغّله، "
                "وبعدين ابعته هنا — هقارنه بالكود الأصلي وأقولك لو فيه فرق."
            ] + extra_lines
            b["auto"] = True
        for b in blocks:
            if b.get("t") == "ex":
                if b.get("prompt"):
                    b["prompt"] = textfix.clean_list(b["prompt"])
                if b.get("hint"):
                    b["hint"] = textfix.clean(b["hint"])
            elif b.get("t") == "ask":
                if b.get("q"):
                    b["q"] = textfix.clean(b["q"])
                if b.get("options"):
                    b["options"] = textfix.clean_list(b["options"])
            elif b.get("t") in ("say", "poll"):
                if b.get("text"):
                    b["text"] = textfix.clean_text(b["text"])
            elif b.get("t") == "media":
                if b.get("label"):
                    b["label"] = textfix.clean_text(b["label"])
        # خطوات التمرين اللي الاستخراج سابها في كارت شرح بعده: بترجع للتمرين نفسه،
        # عشان الطالب ما يشوفش «أنشئ برنامجك كما يلي:» من غير الخطوات.
        for idx, b in enumerate(blocks):
            if b.get("t") != "ex":
                continue
            nxt = blocks[idx + 1] if idx + 1 < len(blocks) else None
            if not nxt or nxt.get("t") != "say":
                continue
            step = (nxt.get("text") or "").strip()
            if not step:
                continue
            if not " ".join(b.get("prompt") or []).strip():
                # تمرين من غير نص: تعليماته في سطر الشرح اللي بعده
                b["prompt"] = [step]
                continue
            if not (STEP_SAY.match(step) or EX_PHRASE.search(step)):
                continue
            after = blocks[idx + 2] if idx + 2 < len(blocks) else None
            if after and after.get("t") == "code" and after.get("lines"):
                continue  # السطر ده بيظهر أصلا كتعليق على كارت الكود
            prompt = list(b.get("prompt") or [])
            if any(part in prompt for part in STEP_LINE.split(step)):
                continue
            prompt.extend(STEP_LINE.split(step))
            b["prompt"] = prompt
        lesson["blocks"] = [
            b for b in blocks if not (b.get("t") == "say" and _JUNK_SAY.match(b.get("text") or ""))
        ]
    for qi, q in enumerate(data.get("quiz", [])):
        ov = tf.get("quiz", {}).get(f"{int(n)}:{qi}")
        if not ov:
            continue
        if ov.get("q"):
            q["q"] = ov["q"]
        if ov.get("options"):
            q["options"] = list(ov["options"])
        if "given" in ov:
            # قائمة فاضية معناها: مفيش كود معطى (بنمسح بقايا استخراج الـPDF)
            q["given"] = list(ov["given"] or [])
        if isinstance(ov.get("answer"), int):
            q["answer"] = ov["answer"]
        if ov.get("hint"):
            q["hint"] = ov["hint"]
        if ov.get("why"):
            q["why"] = ov["why"]
    ans = quiz_answer_fixes()
    if ans:
        for qi, q in enumerate(data.get("quiz", [])):
            fixed = ans.get(f"{int(n)}:{qi}")
            if isinstance(fixed, int) and 0 <= fixed < len(q.get("options") or []):
                q["answer"] = fixed
    for q in data.get("quiz", []):
        if q.get("q"):
            q["q"] = textfix.clean(q["q"])
        if q.get("why"):
            q["why"] = textfix.clean(q["why"])
        if q.get("hint"):
            q["hint"] = textfix.clean(q["hint"])
        if q.get("options"):
            q["options"] = textfix.clean_list(q["options"])
    return data


# بلوكات "say" اللي فيها قوس قافل لوحده (} أو } }) بقت من بقايا استخراج الـPDF:
# بتظهر للطالب كصفحة معناها صفر، فبنشيلها وهي بتتحمّل.
_JUNK_SAY = re.compile(r"^[\s}{)(\[\];,.]*$")

# خطوات تمرين اتسربت لكارت شرح بعده: سطر يبدأ برقم خطوة، أو جملة بتحيل لبرنامج التمرين.
STEP_SAY = re.compile(r"^\s*[2-9]\s+\S")
EX_PHRASE = re.compile(r"(?:أنشئ|أدخل|اكتب|عدّل|عدل)\s+برنامجك")
STEP_LINE = re.compile(r"(?<=\.)\s+(?=[2-9]\s)")


@lru_cache(maxsize=1)
def text_fixes() -> dict:
    """تصحيحات نصية مكتوبة بإيد للنص اللي اتلغبط من ترتيب الـPDF (مفتاح: 'مستوى:درس')."""
    p = CONTENT_DIR / "text_fixes.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def quiz_answer_fixes() -> dict:
    """تصحيحات إجابات اتأكدت بتشغيل الكود فعليًا (مفتاح: 'مستوى:ترتيب السؤال')."""
    p = CONTENT_DIR / "quiz_answer_fixes.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def extra_exercises() -> dict:
    """تمارين إضافية مكتوبة بإيد لدروس ناقصة (بتتضاف وقت التحميل)."""
    p = CONTENT_DIR / "extra_exercises.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def has_hand_summary(lv: int, ls: int) -> bool:
    return f"{int(lv)}:{int(ls)}" in fixes()


def levels_count() -> int:
    return len(index()["levels"])


def level_title(n: int) -> str:
    for lv in index()["levels"]:
        if lv["n"] == n:
            return lv["title"]
    return f"المستوى {n}"


def level_brief(n: int) -> dict:
    for lv in index()["levels"]:
        if lv["n"] == n:
            out = dict(lv)
            fixed = text_fixes().get("intro", {}).get(str(int(n)))
            out["intro"] = fixed or textfix.clean_text(lv.get("intro", ""))
            return out
    return {"n": n, "title": f"المستوى {n}", "lessons": [], "quiz_count": 0, "intro": ""}


def stats() -> dict:
    return index().get("stats", {})
