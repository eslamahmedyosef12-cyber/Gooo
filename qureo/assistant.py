# -*- coding: utf-8 -*-
"""مساعد JavaScript — وحدة قابلة للتوصيل (Pluggable).

النسخة الحالية تعمل بمزوّد <b>بحث</b> داخل محتوى الكورس (مجاني، بدون إنترنت، بدون مفاتيح).
مزوّد الذكاء الاصطناعي (Gemini / Google AI Studio) موجود كهيكل جاهز ومقفول افتراضيًا:
يتفعّل لما يتحط GEMINI_API_KEY و AI_ENABLED=true. لسه ما اتجربش ولا اتفعّل في النسخة دي.

لإضافة مزوّد جديد: اعمل كلاس فيه `name` و`available()` و`answer()` وارجعه من get_provider().
"""
from __future__ import annotations

import html
import os
import re
from dataclasses import dataclass, field
from functools import lru_cache

import content as C

_DIAC = dict.fromkeys(map(ord, "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0640"), None)


def norm(t: str) -> str:
    t = (t or "").translate(_DIAC).lower()
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return t


@dataclass
class Answer:
    text: str
    source: str = "course"           # course | ai | none
    links: list = field(default_factory=list)   # [(level, lesson, title)]


# ---------------------------------------------------------------- شرح أخطاء شائعة
ERROR_HELP = [
    (("is not defined", "not defined", "غير معر"),
     "«X is not defined» معناها إنك بتستخدم اسم مش متعرّف: يا إما نسيت <code>let</code> قبل المتغير، "
     "يا إما الاسم متكتب غلط (الحروف الكبيرة/الصغيرة بتفرق)، يا إما المتغير متعرّف جوه دالة ومش شايفه من بره."),
    (("syntaxerror", "unexpected token", "خطأ في الصياغة"),
     "<b>SyntaxError</b> معناها إن في حاجة في شكل الكود نفسه غلط: قوس مش مقفول، علامة اقتباس ناقصة، "
     "أو فاصلة زيادة. راجع الأقواس <code>()</code> و<code>{}</code> والاقتباسات."),
    (("nan",),
     "<b>NaN</b> = Not a Number. بتظهر لما تحوّل نص مش رقمي لرقم زي <code>Number(\"Hello\")</code>، "
     "أو لما تحسب على قيمة مش رقم. اتأكد إن القيم أرقام قبل الحساب."),
    (("already declared", "redeclaration", "معرف قبل كده"),
     "«Identifier has already been declared» معناها إنك عرّفت نفس الاسم مرتين بـ<code>let</code>. "
     "عرّفه مرة واحدة، وبعدها أسند من غير <code>let</code>."),
    (("cannot read", "null", "undefined is not"),
     "«Cannot read properties of undefined» معناها إنك بتحاول تقرأ حاجة من قيمة فاضية. "
     "اتأكد إن المتغير أو العنصر اللي بتقرأ منه موجود فعلًا."),
    (("maximum call stack", "infinite"),
     "«Maximum call stack size exceeded» معناها إن الدالة بتنادي نفسها من غير شرط توقف. "
     "لازم يكون فيه شرط بيوقف التكرار."),
]


# ---------------------------------------------------------------- مزوّد البحث (يعمل دلوقتي)
@lru_cache(maxsize=1)
def _index():
    """فهرس الدروس: عنوان + أهداف + بلوكات (نص/كود) مع نسخة مطبَّعة للبحث."""
    items = []
    for n in range(1, C.levels_count() + 1):
        data = C.level(n)
        for li, ls in enumerate(data["lessons"], start=1):
            blocks = []
            for b in ls["blocks"]:
                t = b["t"]
                if t == "say" and b.get("text"):
                    blocks.append(("say", b["text"], norm(b["text"])))
                elif t == "code":
                    code = "\n".join(b["lines"])
                    blocks.append(("code", code, norm(code)))
                elif t == "p" and b.get("text"):
                    blocks.append(("p", b["text"], norm(b["text"])))
            head = " ".join([ls["title"]] + list(ls.get("learn") or []))
            items.append(
                {
                    "lv": n,
                    "ls": li,
                    "title": ls["title"],
                    "head": norm(head),
                    "blocks": blocks,
                }
            )
    return items


def _snippet(item, tokens):
    """أحسن سطر يوضّح الكلمة المطلوبة: بلوك فيه الكلمة، وتفضيل الكود عند التعادل."""
    best, best_score = None, 0
    for kind, raw, nt in item["blocks"]:
        hits = sum(nt.count(t) for t in tokens)
        if not hits:
            continue
        score = hits * 2 + (1 if kind == "code" else 0) + (0.5 if kind == "p" else 0)
        if score > best_score:
            best, best_score = (kind, raw), score
    if best is None:
        for kind, raw, _ in item["blocks"]:
            if kind in ("p", "say") and len(raw) > 40:
                best = (kind, raw)
                break
    if best is None:
        return ""
    kind, raw = best
    raw = re.sub(r"\s+", " ", raw).strip()
    if kind == "code":
        return "<pre>" + html.escape(raw[:200]) + "</pre>"
    return html.escape(raw[:220])


# مرادفات إنجليزي/عربي — الطالب بيكتب "array" والدرس عنوانه "المصفوفة"
GLOSSARY = {
    "array": ["المصفوف", "مصفوف"],
    "arrays": ["المصفوف", "مصفوف"],
    "function": ["الدال", "دال"],
    "functions": ["الدال", "دال"],
    "variable": ["المتغير", "متغير"],
    "variables": ["المتغير", "متغير"],
    "loop": ["التكرار", "for", "حلقه"],
    "loops": ["التكرار", "for"],
    "string": ["النص", "نص", "النصوص"],
    "strings": ["النص", "النصوص"],
    "number": ["الرقم", "رقم", "الأعداد", "العدد"],
    "numbers": ["الرقم", "الأعداد"],
    "boolean": ["منطقي"],
    "object": ["الكائن", "كائن"],
    "return": ["الإرجاع", "return"],
    "condition": ["الشرط", "شرط", "if"],
    "increment": ["الزيادة"],
    "type": ["النوع", "الأنواع"],
    "typeof": ["النوع", "تحديد النوع"],
    "error": ["خطأ", "الأخطاء"],
    "console": ["وحدة التحكم", "console"],
    "print": ["العرض", "console"],
    "comment": ["التعليق", "تعليق"],
    "editor": ["المحرر"],
    "else": ["else if", "if-else"],
    "random": ["عشوائية"],
    "round": ["التقريب", "الكسر"],
}

def search_lessons(query: str, limit: int = 3):
    """يرجّع [(score, level, lesson, title)] لأقرب دروس للموضوع."""
    q = norm(query)
    tokens = [t for t in re.split(r"[^\w\u0600-\u06ff]+", q) if len(t) > 1]
    extra = []
    for t in tokens:
        extra.extend(norm(x) for x in GLOSSARY.get(t, ()))
    search = tokens + [x for x in extra if x not in tokens]
    if not search:
        return []
    scored = []
    for it in _index():
        score = 0
        for t in search:
            if t in it["head"]:
                score += 6
            elif any(t in nt for _, _, nt in it["blocks"]):
                score += 2
        if score:
            scored.append((score, it["lv"], it["ls"], it["title"]))
    scored.sort(key=lambda x: -x[0])
    return scored[:limit]


class RetrievalProvider:
    """بحث في محتوى الكورس: مضمون، مجاني، وشغال أوفلاين."""

    name = "course-search"

    def available(self) -> bool:
        return True

    def answer(self, query: str) -> Answer:
        q = norm(query)
        for keys, text in ERROR_HELP:
            if any(norm(k) in q for k in keys):
                return Answer("🩺 <b>رسالة خطأ شائعة</b>\n\n" + text, "course")
        tokens = [t for t in re.split(r"[^\w\u0600-\u06ff]+", q) if len(t) > 1]
        extra = []
        for t in tokens:
            extra.extend(norm(x) for x in GLOSSARY.get(t, ()))
        search = tokens + [x for x in extra if x not in tokens]
        if not tokens:
            return Answer("اكتب كلمة أو سؤال أقصر، زي <code>for</code> أو <code>typeof</code>.", "none")
        scored = []
        for it in _index():
            score = 0
            for t in search:
                if t in it["head"]:
                    score += 6
                elif any(t in nt for _, _, nt in it["blocks"]):
                    score += 2
            if score:
                scored.append((score, it))
        scored.sort(key=lambda x: -x[0])
        hits = scored[:3]
        if not hits:
            return Answer(
                "الموضوع ده مش موجود في منهج الكورس (المستويات 1–17).\n\n"
                "<b>اللي الكورس بيغطيه:</b> المتغيرات · if و else if · for · الدوال · "
                "الأنواع (number/string) · المصفوفة · المقارنة (== و ===) · console.log.\n\n"
                "جرّب كلمة منهم، أو افتح «📚 المستويات» وشوف العناوين.",
                "none",
            )
        out = ["🤖 <b>أقرب حاجة في الكورس</b>"]
        links = []
        for score, it in hits:
            snip = _snippet(it, search)
            out.append(
                f"\n📖 <b>المستوى {it['lv']} · درس {it['ls']} — {html.escape(it['title'])}</b>"
                + (f"\n{snip}" if snip else "")
            )
            links.append((it["lv"], it["ls"], it["title"]))
        return Answer("\n".join(out), "course", links)


# ---------------------------------------------------------------- مزوّد الذكاء الاصطناعي (هيكل جاهز، مقفول)
class GeminiProvider:
    """Google AI Studio (Gemini API) — جاهز للتوصيل، مقفول افتراضيًا.

    التفعيل: GEMINI_API_KEY في .env + AI_ENABLED=true.
    ملاحظة صريحة: الكود ده ما اتجربش في النسخة الحالية (مفيش مفتاح)، وأي تفعيل محتاج
    التحقق من حدود الطبقة المجانية وشروط استخدام البيانات من المصادر الرسمية وقت التفعيل.
    """

    name = "gemini"

    def __init__(self):
        self.key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
        self.enabled = os.getenv("AI_ENABLED", "false").lower() == "true" and bool(self.key)

    def available(self) -> bool:
        return self.enabled

    def answer(self, query: str) -> Answer:  # pragma: no cover - غير مفعّل
        raise NotImplementedError("مزوّد Gemini غير مفعّل في هذه النسخة")


def get_provider():
    ai = GeminiProvider()
    if ai.available():
        return ai
    return RetrievalProvider()


def answer(query: str) -> Answer:
    """نقطة الدخول الوحيدة للبوت."""
    try:
        return get_provider().answer(query)
    except Exception:
        return RetrievalProvider().answer(query)
