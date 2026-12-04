#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_content.py — يحوّل نص المذكرة المستخرج (content/source_notes.txt)
إلى محتوى منظم للبوت: content/index.json + content/levels/NN.json

- ينظّف آثار الاستخراج من PDF: محارف الاتجاه الخفية، تنوين/شدّة/حركات في غير موضعها،
  مسافات قبل علامات الترقيم، ومسافات داخل الكلمات.
- يعيد ترتيب أسطر الكود المقلوبة (RTL) إلى صيغتها الصحيحة.
- يستخرج: المستويات، الدروس وأهدافها، فقرات الشرح (حوار كودي/الطالب)، أمثلة الكود،
  التمارين مع تلميحاتها وحلولها، الأسئلة التفاعلية، واختبار كل مستوى بإجاباته وتعليله.

التشغيل:  python tools/build_content.py
"""
import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "content" / "source_notes.txt"
OUT = ROOT / "content"

BIDI = re.compile("[\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069]")
AR = "\u0621-\u064a\u0671-\u06d3"

# كلمات شائعة انفصلت بسبب ضبط الصفحة: "مع ا" بدل "معًا"
# عناوين اتكسرت في الاستخراج (حروف متبادلة أو أقواس مقلوبة) — تصحيح يدوي مؤكَّد
TITLE_FIX = {
    "الإعالنات والإسنادات": "الإعلانات والإسنادات",
    "المتغيرّات": "المتغيرات",
    "تدريب على المتغيرّات": "تدريب على المتغيرات",
    "المعامالت المنطقية": "المعاملات المنطقية",
    "تدريب على )for (1": "تدريب على for (1)",
    "تدريب على )else if (1": "تدريب على else if (1)",
    "تدريب على )else if (2": "تدريب على else if (2)",
    "الزيادة ()Increment": "الزيادة (Increment)",
}


def fix_title(t: str) -> str:
    t = (t or "").strip()
    return TITLE_FIX.get(t, t)


JOIN_WORDS = [
    "مع", "حسن", "جدا", "أيضا", "شيئ", "أول", "كثير", "قليل", "مثلا", "فعلا",
    "عدد", "هائل", "سهل", "جيد", "بارع", "حق", "مزيج", "حاسوب", "أحرف", "برنامج",
    "شكر", "دائما", "أبدا", "تقريب", "تدريج", "خاص", "بالتأكيد", "تمام", "ممتاز",
    "صعب", "واضح", "مباشر", "أخير", "أساس", "شخص", "نفس", "سريع", "بطيء", "أكيد",
]


AR_FIX = {
    "عليأّن": "عليّ أن",
    "كنتُأعلم": "كنت أعلم",
    "أنشأتهُللتو": "أنشأته للتو",
    "علياّستخدام": "عليّ استخدام",
    "الدوالتُسمى": "الدوال تُسمى",
    "رجاًء": "رجاءً",
}

def clean_text(s: str) -> str:
    s = BIDI.sub("", s)
    s = s.replace("\x0c", " ")
    # حركة انفصلت عن حرفها: "تلميحاتُ :" -> "تلميحاتُ:"، "استخدمُ —" -> "استخدمُ —"
    s = re.sub(r"\s+([\u064b-\u0652])", r"\1", s)
    # شدّة انفصلت: "المتغيّ ر" -> "المتغيّر"
    s = re.sub(rf"\u0651\s+(?=[{AR}])", "\u0651", s)
    s = re.sub(r"[ \t\u00a0]+", " ", s)
    # حركات في غير موضعها: "مًع ا" -> "معًا"، "مرحًبا" -> "مرحبًا"
    s = re.sub(rf"([{AR}])ً([{AR}]) ا(?![{AR}])", r"\1\2ًا", s)
    s = re.sub(rf"([{AR}])ً([{AR}])ا(?![{AR}])", r"\1\2ًا", s)
    s = re.sub(rf"([{AR}])ّ([{AR}])", r"\1\2ّ", s)
    s = re.sub(rf"ُ([{AR}]) ([{AR}])", r"\1ُ\2", s)
    s = re.sub(rf"ِ([{AR}]) ([{AR}])", r"\1ِ\2", s)
    # كلمات انفصلت عن آخرها
    for w in JOIN_WORDS:
        s = re.sub(rf"\b{w} ا(?![{AR}])", w + "ًا", s)
        s = re.sub(rf"\b{w} ا\b", w + "ًا", s)
    # علامة ترقيم في أول السطر بسبب الاتجاه
    if s[:1] in (".", "،", ":"):
        rest = s[1:].lstrip()
        if re.search(rf"[{AR}]", rest):
            s = rest + ("." if s[0] == "." else "")
    s = re.sub(r'^\.\s*"\s*', "", s)
    s = re.sub(r"^\)\s*(\d+)\s*", r"\1. ", s)
    s = re.sub(r"\(\s*\)(\d+)", r"(\1)", s)
    s = re.sub(r"\)(\w+)\(", r"(\1)", s)
    s = re.sub(rf":(?=[{AR}])", ": ", s)
    # علامات الترقيم والأقواس المقلوبة
    s = re.sub(r"^\.(\d+)", r"\1.", s)
    s = re.sub(r"^\( \)(\d+)", r"\1)", s)
    s = re.sub(rf"^(كودي|الطالب)\( :(.*)\)$", r"\1: (\2)", s)
    s = re.sub(rf"^([{AR}]+)\( :", r"\1: (", s)
    # كلمة انقسمت بعد الشدّة: "المتغيّ ر" -> "المتغير"
    STOP = {"أن", "أو", "إن", "لا", "ما", "من", "في", "هو", "هي", "كل", "قد", "ثم",
            "بل", "يوم", "شيء", "عام", "مرة", "شخص", "حق", "وقت", "نوع", "سطر"}
    s = re.sub(rf"ّ ([{AR}]{{1,4}})(?=\s|$)",
               lambda m: m.group(0) if m.group(1) in STOP else "ّ" + m.group(1), s)
    # حركة انتقلت قبل النقطتين
    s = re.sub(rf"([{AR}])ُ:([{AR}]) ([{AR}])", r"\1: \2ُ\3", s)
    # مسافة بين العربي واللاتيني/الأرقام
    s = re.sub(r"([A-Za-z0-9)\"'\]])([\u0621-\u064a])", r"\1 \2", s)
    s = re.sub(r"([\u0621-\u064a])([A-Za-z0-9(\"'])", r"\1 \2", s)
    # رمز ملتصق في آخر الجملة: "هو./" -> "هو /."
    s = re.sub(r"([\u0621-\u064a])\.([*/+\-÷×])$", r"\1 \2.", s)
    s = re.sub(r"([\u0621-\u064a])([*/+÷×])\.$", r"\1 \2.", s)
    # الشدّة في غير موضعها من الـPDF: بنشيل الشدّة والسكون من النص المعروض
    # (العربي من غير شدّة مقروء عادي، وأفضل بكتير من شدّة على الحرف الغلط)
    for _a, _b in AR_FIX.items():
        s = s.replace(_a, _b)
    s = s.replace("\u0651", "").replace("\u0652", "")
    # علامة تعجب اتقدمت قبل الكلمة أو بعد قوس: "باستخدام!console" / ");!:"
    s = re.sub(r"!([A-Za-z])", r" \1", s)
    s = re.sub(r"""([A-Za-z0-9\);"'])\s*!:""", r"\1", s)
    s = re.sub(r"!+\s*:", "!", s)
    # مسافات قبل علامات الترقيم
    s = re.sub(r"\s+([،؛:.!؟])", r"\1", s)
    s = re.sub(r"([،؛])(?=\S)", r"\1 ", s)
    s = re.sub(r"\s{2,}", " ", s)
    # نقطة/فاصلة ملتصقة بنص إنجليزي: "console.log(" -> نتركها كما هي
    return s.strip()


TAIL_CHARS = set(';)}"]')


KNOWN_OBJ = ("Math", "console", "JSON", "Object", "Array", "String", "Number", "Date")


def fix_code_line(line: str) -> str:
    """تصحيح كود اتقلب بسبب الاتجاه: round.Math -> Math.round، و"!" زايدة."""
    line = line.strip()
    m = re.match(r"^(\w+)\.(Math|console|JSON|Object|Array|String|Number|Date)\.(\w+)\(", line)
    if m:
        line = line[: m.start()] + f"{m.group(2)}.{m.group(1)}(" + line[m.end():]
    m = re.match(r"^(\w+)\.(Math|console)\.(\w+)", line)
    if m:
        line = f"{m.group(2)}.{m.group(1)}" + line[m.end():]
    line = re.sub(r'^!"\s*', "", line)
    line = re.sub(r"^!+(?=\s*[A-Za-z/])", "", line)
    line = re.sub(r"\(!(?=[A-Za-z])", "(", line)
    return line.strip()


def fix_code(line: str) -> str:
    """يعيد ترتيب سطر كود مقلوب من الـPDF."""
    s = line.strip()
    m = re.match(r"^([;)\]}\"' ]+)(\S.*)$", s)
    if not m:
        return s
    pre, body = m.group(1), m.group(2)
    if not re.search(r"[A-Za-z(]", body):
        return s
    if body.endswith(";"):
        return s
    if not re.search(r'["\)]', pre):
        return s
    suf = pre.strip()[::-1].replace(")(", "()")
    out = body + suf
    out = re.sub(r"\s+", " ", out).strip()
    return out

CODE_HINT = re.compile(
    r"(console\.log|function\s|for\s*\(|if\s*\(|else\s*\{|let\s|typeof\s|Math\.|return\s|^\s*//|;\s*\)|^\)|^\}|\{\))"
)


def is_code_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if re.match(r'^[;)\]}"\'(]', s) and re.search(r"[A-Za-z]", s):
        return True
    if CODE_HINT.search(s) and re.search(r"[A-Za-z]", s):
        # نص عربي طويل مع كود داخله يُعد شرحاً لا كوداً
        arabic = len(re.findall(f"[{AR}]", s))
        if arabic > 12:
            return False
        return True
    return False


def parse_levels(lines):
    starts = [i for i, l in enumerate(lines) if re.match(r"^المستوى\s*\d+\s*من\s*17$", l)]
    levels = []
    for k, st in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        n = int(re.search(r"المستوى\s*(\d+)", lines[st]).group(1))
        block = lines[st + 1:end]
        levels.append(parse_level(n, block))
    return levels


def parse_level(n, block):
    title = ""
    desc_lines = []
    body_start = 0
    for i, l in enumerate(block):
        if l.strip():
            title = clean_text(l)
            body_start = i + 1
            break
    for i in range(body_start, len(block)):
        l = block[i].strip()
        if not l:
            if desc_lines:
                break
            continue
        if re.match(r"^الدرس\s*—", l) or re.match(r"^اختبار المستوى", l):
            body_start = i
            break
        desc_lines.append(clean_text(l))
        body_start = i + 1
    body = block[body_start:]
    lessons, quiz = [], []
    # حدود الدروس والاختبار
    qidx = next((i for i, l in enumerate(body) if re.match(r"^اختبار المستوى", l.strip())), None)
    lesson_region = body if qidx is None else body[:qidx]
    quiz_region = [] if qidx is None else body[qidx:]

    marks = [i for i, l in enumerate(lesson_region) if re.match(r"^الدرس\s*—", l.strip())]
    for j, mi in enumerate(marks):
        end = marks[j + 1] if j + 1 < len(marks) else len(lesson_region)
        lessons.append(parse_lesson(lesson_region[mi:end]))
    quiz = parse_quiz(quiz_region)
    return {
        "n": n,
        "title": title,
        "intro": " ".join(desc_lines),
        "lessons": lessons,
        "quiz": quiz,
    }


LESSON_RE = re.compile(r"^الدرس\s*—\s*(\d+)\s*(.*)$")


# ---------------------------------------------------------------- خلاصة الدرس
# الطالب عايز الخلاصة على طول، مش حوار كودي والطالب. بنستخرج النقط اللي فيها
# معلومة فعلية (كود أو تعريف) ونسيب الكلام الفاضي (مبروك/رائع/إزيك...).
FILLER_START = (
    "مبروك", "رائع", "حسنًا", "حسنا", "هممم", "هيهيهي", "أهلًا", "اهلا", "بالتأكيد",
    "طبعًا", "طبعا", "تمام", "أوه", "واو", "شكرًا", "شكرا", "ماذا", "كيف كانت",
    "لا بأس", "بالطبع", "أفهم", "فهمت", "ممم", "أها", "حلو",
)
CODE_HINT = re.compile(r"[A-Za-z]{2,}|console\.log|\d+")
DEF_HINT = re.compile(
    r"يعني|معناها|بمعنى|هي |هو |تستخدم|نستخدم|لازم|بنكتب|نكتب|الجملة|المتغير|الدالة|"
    r"الشرط|الحلقة|المصفوفة|القيمة|النوع|الأمر|بنعرف|نعرّف|نعلن|بيتغير|بتتغير|بيتحقق|"
    r"بترجع|نرجّع|بنادي|ننادي|أساس|قاعدة|مثال|ملاحظة"
)


def _strip_speaker(t: str) -> str:
    t = re.sub(r'^(الطالب|كودي|ريكي)[\u064b-\u0652]*\s*"?\s*:?\s*', "", t)
    t = re.sub(r'^(الطالب|كودي|ريكي)[\u064b-\u0652]*\s*"?\s*:', "", t)
    return t.strip(' \"“”')


# كلام القصة مش شرح — بنسيبه بره الخلاصة
STORY = re.compile(r"سمك|أسماك|صيد|ريكي|مبروك|أمي|أبي|هدية|مصروف|امتحان|العلوم|درجات|"
                   r"يا بطل|هيا بنا|لنبدأ|تخيل|هل تعلم|هل تحاول|أليس كذلك|ما رأيك")


def distill(blocks):
    """الخلاصة: جُمل فيها كود فعلي أو تعريف تقني، من غير حوار القصة."""
    pts, seen = [], set()
    for b in blocks:
        if b.get("t") != "say":
            continue
        raw = _strip_speaker(b.get("text", ""))
        for chunk in re.split(r"(?<=[.!؟])\s+", raw):
            chunk = chunk.strip(' \"“”')
            if len(chunk) < 18 or STORY.search(chunk):
                continue
            has_code = bool(re.search(r"[A-Za-z]{3,}", chunk))
            tech = re.search(
                r"المتغير|المصفوفة|الدالة|الشرط|الحلقة|النوع|القيمة|الجملة|console|let |for |if |"
                r"function|عدد|نص|صحيح|خطأ|يعني|معناها|بمعنى|تستخدم|بنكتب|نكتب|بترجع|يرجع",
                chunk,
            )
            if not (has_code or tech):
                continue
            if chunk.startswith(FILLER_START):
                continue
            key = chunk[:35]
            if key in seen:
                continue
            seen.add(key)
            pts.append(chunk[:190])
            if len(pts) >= 5:
                return pts
    return pts


def parse_lesson(chunk):
    m = LESSON_RE.match(chunk[0].strip())
    n = int(m.group(1)) if m else 0
    title = clean_text(m.group(2)) if m else ""
    lines = [clean_text(l) for l in chunk[1:]]
    learn = []
    blocks = []
    i = 0
    cur_ex = None
    cur_ask = None
    while i < len(lines):
        raw = chunk[i + 1].strip()
        l = lines[i]
        i += 1
        if not l:
            continue
        if l.startswith("هتتعلم"):
            txt = l.split(":", 1)[-1] if ":" in l else l[len("هتتعلم"):]
            learn += [x.strip(" .") for x in re.split(r"[·•]", txt) if x.strip(" .")]
            continue
        if re.match(r"^تمرين\s*\d+$", l):
            cur_ex = {
                "t": "ex",
                "n": int(re.search(r"\d+", l).group()),
                "prompt": [],
                "hint": "",
                "solution": [],
            }
            blocks.append(cur_ex)
            cur_ask = None
            continue
        if l in ("الحل", "الإجابة") and cur_ex is not None:
            # الحل: أسطر الكود التالية
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            while j < len(lines):
                nxt = chunk[j + 1].strip()
                if not nxt:
                    if cur_ex["solution"]:
                        break
                    j += 1
                    continue
                if not is_code_line(nxt):
                    break
                cur_ex["solution"].append(fix_code(clean_text(nxt)))
                j += 1
            i = j
            continue
        if l.startswith("تلميحات") or l.startswith("تلميحاتُ") or l.startswith("تلميحات :"):
            hint = l.split(":", 1)[-1].strip()
            if cur_ex is not None:
                cur_ex["hint"] = (cur_ex["hint"] + " " + hint).strip()
            continue
        if l.startswith("نسخ النص") or l.startswith("النص المنسوخ"):
            continue
        if l.startswith("صورة/فيديو في الكورس"):
            blocks.append({"t": "media", "label": clean_text(l.replace("صورة/فيديو في الكورس", "").strip())})
            cur_ask = None
            continue
        if l.startswith("استطلاع"):
            blocks.append({"t": "poll", "text": clean_text(l.replace("استطلاع", "").strip())})
            cur_ask = None
            continue
        if l == "سؤال تفاعلي في الدرس" or l.startswith("سؤال تفاعلي"):
            cur_ask = {"t": "ask", "q": "", "options": [], "answer": -1}
            blocks.append(cur_ask)
            continue
        # إجابة سؤال تفاعلي
        if cur_ask is not None and re.search(r"الإجابة الصحيحة هي", l):
            if not cur_ask["q"]:
                pass
            cur_ask["why"] = clean_text(l)
            continue
        if is_code_line(raw) or is_code_line(l):
            code = [fix_code_line(fix_code(clean_text(raw)))]
            while i < len(lines):
                nxt_raw = chunk[i + 1].strip()
                if not nxt_raw or not is_code_line(nxt_raw):
                    break
                code.append(fix_code_line(fix_code(clean_text(nxt_raw))))
                i += 1
            blocks.append({"t": "code", "lines": code})
            continue
        # حوار
        sm = re.match(r"^(كودي|الطالب)\s*:\s*(.*)$", l)
        if sm:
            blocks.append({"t": "say", "who": sm.group(1), "text": sm.group(2).strip()})
        else:
            if blocks and blocks[-1]["t"] == "say":
                blocks[-1]["text"] = (blocks[-1]["text"] + " " + l).strip()
            elif blocks and blocks[-1]["t"] == "ex" and not cur_ex["solution"]:
                blocks[-1]["prompt"].append(l)
            elif cur_ask is not None and not cur_ask["q"]:
                cur_ask["q"] = l
            elif cur_ask is not None:
                cur_ask["options"].append(l)
            else:
                blocks.append({"t": "say", "who": "", "text": l})
    # إجابة السؤال التفاعلي: من خيار أو من نص "الإجابة الصحيحة"
    for b in blocks:
        if b["t"] == "ask":
            ans = b.get("why", "")
            opts = [o.strip() for o in b["options"] if o.strip()]
            b["options"] = opts
            b["answer"] = -1
            if ans:
                core = re.sub(r"^.*?الإجابة الصحيحة هي", "", ans)
                core = re.sub(r"^[\s.…:]*", "", core).strip(" .!؟\"")
                core_tokens = set(re.findall(r"\S+", core))
                best, score = -1, 0.0
                for idx, o in enumerate(opts):
                    oo = o.strip(" .!؟\"")
                    if not oo:
                        continue
                    if oo in core:
                        best, score = idx, 1.0
                        break
                    toks = [t for t in re.findall(r"\S+", oo) if len(t) > 1 or t.isdigit()]
                    if not toks:
                        continue
                    hit = sum((2 if t.isdigit() else 1) for t in toks if t in core_tokens)
                    total = sum((2 if t.isdigit() else 1) for t in toks)
                    r = hit / total if total else 0.0
                    r = max(r, difflib.SequenceMatcher(None, oo, core).ratio() * 0.8)
                    if r > score:
                        best, score = idx, r
                if score >= 0.6:
                    b["answer"] = best
            if b["answer"] < 0:
                b.pop("why", None)
                b["options"] = opts
    blocks = [b for b in blocks if not (b["t"] == "say" and not b["text"])]
    for b in blocks:
        if b["t"] == "ex":
            b["prompt"] = [p for p in b["prompt"] if p]
    return {"n": n, "title": fix_title(title), "learn": learn, "summary": distill(blocks), "blocks": blocks}


def parse_quiz(region):
    if not region:
        return []
    out = []
    qs = [i for i, l in enumerate(region) if re.match(r"^(سؤال\s*\d+|\d+\s*سؤال)$", l.strip())]
    for j, qi in enumerate(qs):
        end = qs[j + 1] if j + 1 < len(qs) else len(region)
        chunk = [clean_text(x) for x in region[qi + 1:end]]
        rawchunk = region[qi + 1:end]
        out.append(parse_question(chunk, rawchunk))
    return [q for q in out if q]


def _blocks(head, rawhead):
    """يقسّم رأس السؤال إلى كتل تفصلها أسطر فارغة. كل كتلة = خيار محتمل."""
    blocks, cur = [], []
    hint = ""
    for i, l in enumerate(head):
        raw = rawhead[i] if i < len(rawhead) else l
        if not l:
            if cur:
                blocks.append(cur)
                cur = []
            continue
        if l.startswith("تلميحات"):
            hint = (hint + " " + l.split(":", 1)[-1]).strip()
            if cur:
                blocks.append(cur)
                cur = []
            continue
        if l.startswith("نسخ النص") or l.startswith("النص المنسوخ") or l.startswith("الكود المعطى"):
            if cur:
                blocks.append(cur)
                cur = []
            continue
        cur.append((l, raw))
    if cur:
        blocks.append(cur)
    return blocks, hint


def _is_code_block(b):
    if not b:
        return False
    ncode = sum(1 for _, raw in b if is_code_line(raw))
    ar = sum(len(re.findall(rf"[{AR}]", t)) for t, _ in b)
    return ncode >= max(1, len(b) // 2) and ar < 20


def _block_text(b):
    return " ".join(t for t, _ in b).strip()


def parse_question(chunk, rawchunk):
    ans_at = None
    for i, l in enumerate(chunk):
        if re.match(r"^الإجابة(\s+الصحيحة)?\s*$", l) or l.strip() in ("الحل",):
            ans_at = i
            break
    head = chunk[:ans_at] if ans_at is not None else chunk
    rawhead = rawchunk[:ans_at] if ans_at is not None else rawchunk
    tail = chunk[ans_at + 1:] if ans_at is not None else []

    blocks, hint = _blocks(head, rawhead)
    if not blocks:
        return None

    # السؤال = الكتل الأولى النصية
    si = 0
    while si < len(blocks):
        b = blocks[si]
        txt = _block_text(b)
        prose = (not _is_code_block(b)) and re.search(rf"[{AR}]", txt) and (
            len(txt) > 30 or txt.rstrip().endswith(("؟", ":", "."))
        )
        if prose:
            si += 1
        else:
            break
    stem_blocks = blocks[:si]
    rest = blocks[si:]
    if not stem_blocks:
        stem_blocks, rest = blocks[:1], blocks[1:]

    short_blocks = [b for b in rest if not _is_code_block(b) and len(_block_text(b)) <= 30]
    code_blocks = [b for b in rest if _is_code_block(b)]
    has_check = any("✓" in t for b in rest for t, _ in b)

    q = " ".join(_block_text(b) for b in stem_blocks).strip()

    if has_check and len(short_blocks) >= 2:
        opts_blocks = [b for b in rest if not _is_code_block(b)]
        given = code_blocks
    elif has_check:
        opts_blocks = code_blocks or rest
        given = []
    else:
        opts_blocks = []
        given = code_blocks

    if opts_blocks:
        clean, correct = [], -1
        for i, b in enumerate(opts_blocks):
            check = any("✓" in t for t, _ in b)
            txt = " ".join(t.replace("✓", "").strip() for t, _ in b).strip()
            if not _is_code_block(b) and len(b) > 1 and all(len(t) <= 25 for t, _ in b):
                for t, _ in b[:-1]:
                    clean.append(t.replace("✓", "").strip())
                txt = b[-1][0].replace("✓", "").strip()
            if _is_code_block(b):
                groups = []
                for t, raw in b:
                    piece = fix_code(clean_text(t.replace("✓", "")))
                    prev_done = bool(groups) and re.search(r"[;})]$", groups[-1][-1])
                    starts_new = prev_done and not re.match(r"^[})\]]", piece) and not piece.startswith("else")
                    if groups and starts_new:
                        groups.append([piece])
                    elif groups:
                        groups[-1].append(piece)
                    else:
                        groups.append([piece])
                if len(groups) > 1:
                    for g in groups[:-1]:
                        clean.append("\n".join(g))
                    txt = "\n".join(groups[-1])
                else:
                    txt = "\n".join(groups[0])
            if check and correct < 0:
                correct = i
            clean.append(txt)
        clean = [c for c in clean if c]
        answer_text = next((l for l in tail if l and not l.startswith("ليه")), "")
        if correct < 0 and answer_text:
            for i, o in enumerate(clean):
                if o.strip(" .") and o.strip(" .") in answer_text:
                    correct = i
                    break
        why = ""
        for l in tail:
            if l.startswith("ليه"):
                why = re.sub(r"^ليه\s*:?\s*", "", l).strip()
        if correct >= 0 and len(clean) >= 2:
            return {"t": "mcq", "q": q, "options": clean, "answer": correct, "why": why}
        if correct >= 0 and len(clean) == 1:
            return None

    # سؤال كتابة كود
    prompt = [t for b in stem_blocks for t, _ in b]
    given_lines = []
    for b in given:
        for t, raw in b:
            given_lines.append(fix_code(clean_text(t)))
    given_lines = [g for g in given_lines if len(g) > 8 and not re.match(r"^\(?console\.log\)?;?$", g)]
    why = ""
    sol = []
    for l in tail:
        if l.startswith("ليه"):
            why = re.sub(r"^ليه\s*:?\s*", "", l).strip()
            continue
        if is_code_line(l):
            sol.append(fix_code(clean_text(l)))
    if not sol:
        short = [x for x in tail if x and not x.startswith("ليه")]
        if short:
            sol = [short[0].strip()]
    if not sol:
        return None
    return {"t": "code", "q": " ".join(prompt).strip(), "answer": sol,
            "given": given_lines, "why": why, "hint": hint}


def parse_cheatsheet(lines):
    """آخر صفحات المذكرة: مراجعة سريعة قبل توفاس."""
    start = None
    for i, l in enumerate(lines):
        if "مراجعة سريعة" in l and i > len(lines) - 400:
            start = i
            break
    if start is None:
        start = max(0, len(lines) - 260)
    out = []
    for raw in lines[start:]:
        l = clean_text(raw)
        if not l:
            continue
        if is_code_line(raw):
            out.append({"t": "code", "lines": [fix_code_line(fix_code(clean_text(raw)))]})
        elif re.match(rf"^\)?\d+[{AR}]", l) and len(l) < 60:
            out.append({"t": "h", "text": l.lstrip(") ")})
        else:
            out.append({"t": "p", "text": l})
    return out


def main():
    if not SRC.exists():
        sys.exit(f"مفيش ملف المصدر: {SRC}")
    text = SRC.read_text(encoding="utf-8")
    raw_lines = text.split("\n")
    lines = [clean_text(l) for l in raw_lines]
    levels = parse_levels(lines)
    if not levels:
        sys.exit("فشل استخراج المستويات")

    # ملفات لكل مستوى + فهرس
    lv_dir = OUT / "levels"
    lv_dir.mkdir(parents=True, exist_ok=True)
    index = {"title": "QUREO JavaScript — المستويات 1 إلى 17", "levels": []}
    stats = {"lessons": 0, "exercises": 0, "mcq": 0, "code_q": 0, "asks": 0, "code_examples": 0}
    for lv in levels:
        for ls in lv["lessons"]:
            stats["lessons"] += 1
            for b in ls["blocks"]:
                if b["t"] == "ex":
                    stats["exercises"] += 1
                elif b["t"] == "ask":
                    stats["asks"] += 1
                elif b["t"] == "code":
                    stats["code_examples"] += 1
        for q in lv["quiz"]:
            stats["mcq" if q["t"] == "mcq" else "code_q"] += 1
        payload = {
            "n": lv["n"],
            "title": lv["title"],
            "intro": lv["intro"],
            "lessons": lv["lessons"],
            "quiz": lv["quiz"],
        }
        (lv_dir / f"{lv['n']:02d}.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
        index["levels"].append(
            {
                "n": lv["n"],
                "title": lv["title"],
                "intro": lv["intro"],
                "lessons": [{"n": ls["n"], "title": ls["title"], "learn": ls["learn"]} for ls in lv["lessons"]],
                "quiz_count": len(lv["quiz"]),
            }
        )
    quick = parse_cheatsheet(raw_lines)
    index["quick_review"] = quick
    index["stats"] = stats
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("levels:", len(levels))
    for lv in levels:
        print(f"  L{lv['n']:>2} {lv['title'][:24]:<26} lessons={len(lv['lessons'])} quiz={len(lv['quiz'])}")


if __name__ == "__main__":
    main()
