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


# ---------------------------------------------------------------- مواضيع جاهزة (شرح مباشر + الدرس)
# كل موضوع: كلمات مفتاحية، عنوان، شرح مختصر، ثم (مستوى، درس) اللي بيشرحه في الكورس.
TOPICS = [
    (("console.log", "console", "اطبع", "طباعه", "الكونسول", "وحده التحكم", "اخراج"),
     "الطباعة في وحدة التحكم",
     "<code>console.log()</code> بتطبع أي قيمة في وحدة التحكم. النص بين علامتي تنصيص، "
     "والأرقام والحسابات من غير تنصيص: <code>console.log(5*9)</code>.",
     2, 1),
    (("let", "const", "متغير", "متغيرات", "تصريح", "اسناد", "variable"),
     "المتغيرات",
     "المتغير صندوق بنحط فيه قيمة: <code>let score = 10;</code> — وبعدين تستخدمه بالاسم. "
     "<code>let</code> بيسمح بتغيير القيمة، و<code>const</code> بيمنع التغيير.",
     5, 1),
    (("else if", "else-if", "else لو"),
     "else if",
     "لما يكون عندك أكتر من حالة: <code>if</code> وبعدها <code>else if</code> لكل حالة إضافية، "
     "والشروط بتتقيّم بالترتيب وأول شرط يتحقق هو اللي بيتنفّذ.",
     7, 1),
    (("else", "والا"),
     "if-else",
     "<code>if (شرط) { ... } else { ... }</code> — لو الشرط صح ينفّذ اللي جوه الأول، "
     "ولو غلط ينفّذ اللي جوه <code>else</code>.",
     6, 1),
    (("if", "شرط", "شروط", "condition"),
     "جملة if",
     "<code>if (شرط) { ... }</code> بتنفّذ الكود جوه الأقواس لو الشرط صح بس. "
     "المقارنة بتكون جوه القوسين زي <code>if (math &gt;= 50)</code>.",
     5, 2),
    (("for", "حلقه", "تكرار", "loop", "loopات"),
     "التكرار بـ for",
     "<code>for (let i = 0; i &lt; 5; i++) { ... }</code> بيكرر نفس الكود عدد مرات: "
     "البداية، والشرط اللي بيكمّل، والزيادة بعد كل لفة.",
     10, 2),
    (("while",),
     "التكرار",
     "الكورس بيشرح التكرار بـ<code>for</code> (المستوى 10). <code>while</code> نفس الفكرة: "
     "بيكرر طالما الشرط صح، ولازم جوه الحلقة حاجة تغيّر الشرط عشان ما تدورش للأبد.",
     10, 2),
    (("function", "داله", "دوال", "return", "ارجاع"),
     "الدوال",
     "الدالة مجموعة خطوات ليها اسم، بتاخد مدخلات وبترجع نتيجة: "
     "<code>function add(a, b) { return a + b; }</code> وبعدين تناديها <code>add(2, 3)</code>.",
     12, 1),
    (("طول المصفوفه", "length"),
     "طول المصفوفة",
     "<code>array.length</code> بيرجّع عدد العناصر. مفيد مع <code>for</code>: "
     "<code>for (let i = 0; i &lt; arr.length; i++)</code>.",
     16, 5),
    (("مصفوفه", "مصفوفات", "array", "index", "عنصر"),
     "المصفوفة",
     "المصفوفة بتشيل أكتر من قيمة في متغير واحد: <code>let nums = [10, 20, 30];</code> — "
     "والعناصر بتبدأ من صفر، فـ<code>nums[0]</code> هي 10.",
     16, 1),
    (("typeof", "نوع البيانات", "انواع البيانات", "نوع", "string", "number", "boolean"),
     "أنواع البيانات",
     "كل قيمة في JavaScript ليها نوع: <code>number</code>، <code>string</code>، <code>boolean</code>. "
     "<code>typeof 5</code> بيرجّع <code>number</code> كنص.",
     15, 3),
    (("===", "==", "مقارنه", "مقارنة القيم", "يساوي"),
     "المقارنة بين القيم",
     "<code>==</code> بيقارن القيمة بعد التحويل، و<code>===</code> بيقارن القيمة والنوع مع بعض "
     "(وده الأدق والأفضل). <code>!=</code> و<code>!==</code> عكسهم.",
     15, 4),
    (("تحويل", "convert", "number(", "parseint", "parsefloat"),
     "التحويل بين الأنواع",
     "<code>Number(&quot;5&quot;)</code> بيحوّل النص لرقم، و<code>String(5)</code> بتحوّل الرقم لنص. "
     "لو حوّلت نص مش رقمي هتطلع <code>NaN</code>.",
     15, 5),
    (("منطقي", "&&", "||", "and", "or", "معاملات منطقيه"),
     "المعاملات المنطقية",
     "<code>&amp;&amp;</code> معناها «و» (لازم الاتنين صح)، <code>||</code> معناها «أو» (يكفي واحد)، "
     "<code>!</code> بتعكس القيمة.",
     9, 1),
    (("تعليق", "comment", "//"),
     "التعليق",
     "أي سطر بيبدأ بـ<code>//</code> الكمبيوتر بيتجاهله، فبنستخدمه لملاحظات الشرح أو لإيقاف سطر مؤقتًا.",
     1, 5),
    (("++", "increment", "زياده", "زيادة"),
     "<code>i++</code>",
     "<code>i++</code> بتزيد المتغير واحد، و<code>i--</code> بتنقصه واحد. بتتكتب في آخر حلقة "
     "<code>for</code> عشان تعدّي للّفة اللي بعدها.",
     10, 4),
    (("random", "عشوائي", "عشوائيه"),
     "الأعداد العشوائية",
     "<code>Math.random()</code> بيرجّع رقم عشوائي بين 0 و1. عشان تحصل على رقم صحيح في مدى معيّن: "
     "<code>Math.floor(Math.random() * 10)</code>.",
     13, 3),
    (("floor", "قطع الكسر", "تقريب", "round", "كسر"),
     "قطع الكسر",
     "<code>Math.floor(4.7)</code> بيرجّع 4 (بيقطع الكسر)، و<code>Math.round(4.7)</code> بيرجّع 5 (بيقرّب).",
     13, 2),
    (("كسر السطر", "سطر جديد", "\\\\n"),
     "كسر السطر",
     "<code>\\n</code> جوه النص بينزل سطر جديد: <code>console.log(&quot;Hello\\nWorld&quot;)</code>.",
     10, 1),
    (("تجميع", "ربط النصوص", "concatenation", "ربط"),
     "تجميع النصوص",
     "علامة <code>+</code> بتربط النصوص ببعض، وبتربط نص مع رقم: "
     "<code>console.log(&quot;Total &quot; + (250 * 2))</code>.",
     2, 3),
    (("ضرب", "قسمه", "طرح", "جمع", "حساب", "*", "/"),
     "العمليات الحسابية",
     "<code>+</code> جمع، <code>-</code> طرح، <code>*</code> ضرب، <code>/</code> قسمة. "
     "والأقواس بتحدد الترتيب زي الرياضيات.",
     2, 2),
    (("محرر", "editor", "محرر النصوص"),
     "المحرر",
     "بتكتب البرنامج في محرر، وبعدين تشغّله فيعرض النتيجة في وحدة التحكم. "
     "في البوت: صفحة الدرس فيها أمثلة الكود، وزر «✍️ ابعت كودك وأنا أصححه» بيقارن كودك بالحل.",
     1, 3),
    (("برمجه", "البرمجه", "programming"),
     "البرمجة",
     "البرمجة هي إنك تكتب تعليمات للكمبيوتر ينفّذها بالترتيب، بلغة يفهمها زي JavaScript.",
     1, 1),
    (("مراجعه", "مراجعة", "review"),
     "المراجعة",
     "كل مستوى فيه اختبار قصير في آخره، وفيه مستويات مراجعة بتجمع اللي قبله. "
     "ابدأ من «🧠 اختبر نفسك» واختار المستوى.",
     17, 1),
]


def topic_answer(query: str):
    """شرح جاهز مكتوب بإيد لأشهر مواضيع الكورس (أدق من البحث)."""
    q = norm(query)
    best = None
    for keys, title, body, lv, ls in TOPICS:
        for k in keys:
            nk = norm(k)
            if nk and nk in q:
                if best is None or len(nk) > best[0]:
                    best = (len(nk), title, body, lv, ls)
    if not best:
        return None
    _, title, body, lv, ls = best
    try:
        real_title = C.level(lv)["lessons"][ls - 1]["title"]
    except Exception:
        real_title = title
    text = (
        f"💡 <b>{html.escape(title)}</b>\n\n{body}\n\n"
        f"📖 <b>المستوى {lv} · درس {ls} — {html.escape(real_title)}</b>"
    )
    return Answer(text, "course", [(lv, ls, real_title)])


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
        top = topic_answer(query)
        if top is not None:
            return top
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
