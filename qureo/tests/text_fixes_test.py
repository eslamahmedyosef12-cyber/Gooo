# -*- coding: utf-8 -*-
"""( )word / (.)word لازم يبقوا (word) — تكسير ترتيب الـPDF في النصوص العربية."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import content  # noqa: E402
import textfix  # noqa: E402

BAD_PAREN = re.compile(r"\(\s*\.?\s*\)\s*[A-Za-z]")
LEAD_LATIN = re.compile(r"^[A-Za-z]")


def texts_of(level_no):
    """كل النصوص اللي الطالب بيشوفها في مستوى."""
    out = [("intro", content.level_brief(level_no).get("intro") or "")]
    data = content.level(level_no)
    for lesson in data["lessons"]:
        for i, item in enumerate(lesson.get("learn") or []):
            out.append((f"learn {lesson['n']}.{i}", item))
        for i, b in enumerate(lesson.get("blocks") or []):
            for k in ("text", "q", "hint", "label"):
                if b.get(k):
                    out.append((f"L{lesson['n']} blk{i} {b.get('t')}.{k}", b[k]))
            for k in ("options", "lines", "prompt", "solution"):
                for j, s in enumerate(b.get(k) or []):
                    out.append((f"L{lesson['n']} blk{i} {b.get('t')}.{k}[{j}]", s))
    for qi, q in enumerate(data.get("quiz") or []):
        for k in ("q", "why"):
            if q.get(k):
                out.append((f"quiz{qi}.{k}", q[k]))
        for j, s in enumerate(q.get("options") or []):
            out.append((f"quiz{qi}.opt[{j}]", s))
    return out


def test_no_broken_parens():
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if BAD_PAREN.search(s):
                bad.append((n, where, s[:120]))
    assert not bad, f"نص مكسور: {bad[:5]}"


def test_learn_not_leading_latin():
    bad = []
    for n in range(1, content.levels_count() + 1):
        for lesson in content.level(n)["lessons"]:
            for item in lesson.get("learn") or []:
                if LEAD_LATIN.match(item.strip()):
                    bad.append((n, lesson["n"], item))
    assert not bad, f"عناصر هتفهم مكسورة: {bad}"


def test_level9_intro():
    intro = content.level_brief(9)["intro"]
    assert "(and)" in intro and "(or)" in intro, intro


def test_fixed_quiz_questions():
    # (مستوى, ترتيب السؤال) — الخيارات متكررة أو مش مفهومة كانت بتخلي السؤال مش بيتحل
    for lv, qi in ((5, 1), (6, 0), (10, 2), (12, 0), (14, 5)):
        q = content.level(lv)["quiz"][qi]
        opts = q["options"]
        assert len(opts) == len(set(opts)), f"{lv}:{qi} خيارات مكررة {opts}"
        assert isinstance(q["answer"], int) and 0 <= q["answer"] < len(opts), f"{lv}:{qi} إجابة غلط"
        assert not opts[q["answer"]].lstrip().startswith("}"), f"{lv}:{qi} الإجابة الصح مقلوبة"


def test_no_scrambled_options_left():
    bad = []
    for n in range(1, content.levels_count() + 1):
        for qi, q in enumerate(content.level(n)["quiz"]):
            for o in q.get("options") or []:
                if o.lstrip().startswith("}"):
                    bad.append((n, qi, o[:60]))
    assert not bad, f"خيارات مقلوبة: {bad}"


def test_given_code_not_reversed():
    # سطور الكود اللي بتتعرض للطالب كانت بتطلع مقلوبة من الـPDF (;let number / ;]let num = [...)
    bad = []
    for n in range(1, content.levels_count() + 1):
        for qi, q in enumerate(content.level(n)["quiz"]):
            for line in q.get("given") or []:
                t = line.lstrip()
                if t[:1] in (";", "]", "{"):
                    bad.append((n, qi, line[:60]))
    assert not bad, f"سطور كود مقلوبة: {bad}"


def test_no_glued_words():
    # كلمات التصقت من استخراج الـPDF (استدعالدالة / دالةتخبرك) لازم تتصلح
    import textfix
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            for k in textfix.WORDS:
                if k in s:
                    bad.append((n, where, k))
    assert not bad, f"كلمات ملزوقة: {bad[:5]}"


BAD_PAIRS = [
    (re.compile(r"[\u0600-\u06FF]\.\s+[A-Za-z]"), "نقطة قبل كلمة إنجليزية"),
    (re.compile(r"[A-Za-z][\u0621-\u064A]"), "إنجليزي ملزوق بعربي"),
    (re.compile(r"[\u0621-\u064A][A-Za-z]"), "عربي ملزوق بإنجليزي"),
    (re.compile(r"[\u0621-\u064A]\d"), "عربي ملزوق برقم"),
]


def test_no_glued_scripts():
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            for pat, label in BAD_PAIRS:
                m = pat.search(s)
                if m:
                    bad.append((n, where, label, s[max(0, m.start() - 30):m.end() + 20]))
    assert not bad, f"نص ملزوق: {bad[:5]}"


def test_no_junk_say_pages():
    """مفيش صفحة شرح فيها قوس قافل لوحده (} / } }) — كانت بتطلع من تكسير الـPDF."""
    junk = re.compile(r"^[\s}{)(\[\];,.]*$")
    bad = []
    for n in range(1, content.levels_count() + 1):
        for lesson in content.level(n)["lessons"]:
            for i, b in enumerate(lesson.get("blocks") or []):
                if b.get("t") == "say" and junk.match(b.get("text") or ""):
                    bad.append((n, lesson["n"], i, b.get("text")))
    assert not bad, f"صفحات فاضية: {bad[:5]}"


def test_every_exercise_has_solution():
    """كل تمرين لازم يكون له حل مرجعي، وإلا "شوف الحل" بيطلع فاضي."""
    bad = []
    for n in range(1, content.levels_count() + 1):
        for lesson in content.level(n)["lessons"]:
            for i, b in enumerate(lesson.get("blocks") or []):
                if b.get("t") == "ex" and not (b.get("solution") or b.get("lines")):
                    bad.append((n, lesson["n"], i))
    assert not bad, f"تمارين من غير حل: {bad[:6]}"


def test_exercise_code_after_exercise_used():
    """تمرين كوده جاي بعده (زي مستوى 2 درس 3) لازم ياخد الكود ده كحل."""
    lesson = [x for x in content.level(2)["lessons"] if x["n"] == 3][0]
    ex = [b for b in lesson["blocks"] if b.get("t") == "ex"][0]
    sol = ex.get("solution") or []
    assert len(sol) >= 3, sol
    assert "Drink menu" in " ".join(sol), sol


def test_second_batch_glued_words():
    import textfix

    for raw, want in {
        "جملة عادية ولمتكتب بطريقة": "جملة عادية ولم تكتب بطريقة",
        "في الواقع ريكيمحق": "في الواقع ريكي محق",
        "التيترجعها!": "التي ترجعها!",
        "ضمن نطاقمعرف.": "ضمن نطاق معرف.",
        "لقد قمتبإسناد عدد": "لقد قمت بإسناد عدد",
    }.items():
        got = textfix.clean_text(raw)
        assert got == want, f"{raw!r} -> {got!r} مش {want!r}"


def test_forward_solution_keeps_extra_prompt_lines():
    """لما بنجيب حل التمرين من الكود اللي بعده، لازم سطور الشرح الزيادة تفضل."""
    lesson = [x for x in content.level(2)["lessons"] if x["n"] == 3][0]
    ex = [b for b in lesson["blocks"] if b.get("t") == "ex"][0]
    prompt = ex.get("prompt") or []
    assert len(prompt) >= 2, prompt
    assert "codycoins" in " ".join(prompt), prompt
    assert '"codycoins."' in " ".join(prompt), prompt


def test_glued_punct_and_quiz_hints():
    """تعجب/نقطة ملزوقة، مسافة قبل النقطة، وهينتس الاختبار."""
    import textfix
    cases = {
        "أحسنت!يستخدم البرنامج": "أحسنت! يستخدم البرنامج",
        "الشرط الأول و الشرط الثاني .": "الشرط الأول و الشرط الثاني.",
        "فسيقوم بتقريبه ويعيد .5": "فسيقوم بتقريبه ويعيد 5.",
        "ضع القيم: 150 ,100": "ضع القيم: 150,100",
    }
    for raw, want in cases.items():
        got = textfix.clean_text(raw)
        assert got == want, f"{raw!r} -> {got!r} مش {want!r}"
    # مفيش هينت فيه مسافة زيادة أو علامة ترقيم سايبة مسافة قبلها
    for n in range(1, content.levels_count() + 1):
        for qi, q in enumerate(content.level(n).get("quiz") or []):
            h = q.get("hint") or ""
            assert "  " not in h, (n, qi, h)
            assert not re.search(r"\s[.,!?؟،]", h), (n, qi, h)


def test_no_unbalanced_quotes():
    """نص الطالب لازم يكون فيه تنصيص متوازن (عدا سطور الكود)."""
    skip = {"lines", "code", "answer", "solution", "given"}
    bad = []

    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in skip:
                    continue
                if isinstance(v, str):
                    # الرمز المتنصص جوه «» كلام عن الرمز نفسه، مش علامة تنصيص
                    if QUOTED_SPAN.sub("", v).count('"') % 2:
                        bad.append((path + "/" + k, v))
                elif isinstance(v, (dict, list)):
                    walk(v, path + "/" + k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, str):
                    if QUOTED_SPAN.sub("", v).count('"') % 2:
                        bad.append((path + f"[{i}]", v))
                elif isinstance(v, (dict, list)):
                    walk(v, path + f"[{i}]")

    for n in range(1, content.levels_count() + 1):
        walk(content.level(n), f"L{n}")
    assert not bad, bad[:3]


def test_bang_before_number_and_colon():
    """تعجب قبل رقم مايقسمش الرقم (13 كانت تطلع 1!3)، ومفيش مسافة قبل النقطتين."""
    import textfix
    cases = {
        "الرقم!13 ر بدأت": "الرقم 13! ر بدأت",
        "الرقم!10 هذا": "الرقم 10! هذا",
        "سأستلم!1,500 codycoins": "سأستلم 1,500! codycoins",
        "على!3": "على 3!",
        "هي : إذا": "هي: إذا",
        "كودي : الدوال": "كودي: الدوال",
    }
    for raw, want in cases.items():
        got = textfix.clean_text(raw)
        assert got == want, f"{raw!r} -> {got!r} مش {want!r}"
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if re.search(r"\d!\d", s) or re.search(r"[\u0600-\u06FF]\s+:\s", s):
                bad.append((n, where, s[:90]))
    assert not bad, f"رقم متقسم/مسافة قبل نقطتين: {bad[:5]}"


def test_no_displaced_period_artifacts():
    """نقطة/شرطة اتزحزحوا من آخر الجملة: "—." و"تساوي."100" و"داخل.console"."""
    import textfix
    cases = {
        "استخدم console.log للعرض —. ما تريد عرضه": "استخدم console.log للعرض. ما تريد عرضه",
        "اكتب —.let variable = value;": "اكتب let variable = value;",
        "أضف إليها —.1 إضافة قيمة": "أضف إليها 1 إضافة قيمة",
        "الشرط هو \" قيمة المتغير num أكبر من.\"30": "الشرط هو \" قيمة المتغير num أكبر من 30.\"",
        "عشوائية \" أكبر من أو تساوي.\"0": "عشوائية \" أكبر من أو تساوي 0.\"",
    }
    for raw, want in cases.items():
        got = textfix.clean(raw)
        assert got == want, f"{raw!r} -> {got!r} مش {want!r}"
    bad = []
    pats = (re.compile(r"—\s*\."), re.compile(r"[\u0621-\u064A]\.(?=[A-Za-z0-9°])"), re.compile(r'\."\d'))
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            for pat in pats:
                if pat.search(s):
                    bad.append((n, where, s[:90]))
                    break
    assert not bad, f"نقطة/شرطة متزحزحة: {bad[:5]}"


def test_no_reversed_brackets():
    """القوس القافل لازم يبقى آخر الكلمة ("tempList[i]") مش أولها ("] tempList[i")."""
    import textfix
    cases = {
        "من ] tempList[0 إلى": "من tempList[0] إلى",
        "قيمة ]temp[i": "قيمة temp[i]",
        "إذن]tempList[2": "إذن tempList[2]",
        "استخدم — console.log للعرض": "استخدم console.log للعرض",
        "يجب أن يكون اسم المتغير — i.": "يجب أن يكون اسم المتغير i.",
    }
    for raw, want in cases.items():
        got = textfix.clean_text(raw)
        assert got == want, f"{raw!r} -> {got!r} مش {want!r}"
    bad = []
    # علامة التكسير: قوس قافل بعدين اسم متغير بيفتح قوس تاني ("] tempList[0")
    pat = re.compile(r"\]\s*[A-Za-z_][A-Za-z0-9_]*\[")
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if "code.lines" in where:
                continue
            if pat.search(s):
                bad.append((n, where, s[:90]))
    assert not bad, f"قوس في أول الكلمة: {bad[:5]}"


CODE_PAIRS = {"}": "{", ")": "(", "]": "["}
CODE_BAD = (
    (re.compile(r"\}\s*if\s*\("), "قوس قافل بعدين if"),
    (re.compile(r"\}\s*\{"), "قوسين متلاصقين }{"),
    (re.compile(r"\]\s*[A-Za-z_][A-Za-z0-9_]*\["), "قوس مصفوفة مقلوب"),
)


def code_programs(level_no):
    """كل برنامج كود الطالب بيشوفه: (مكانه, سطوره) — الحل والكود المعطى."""
    out = []
    data = content.level(level_no)
    for lesson in data["lessons"]:
        for i, b in enumerate(lesson.get("blocks") or []):
            if b.get("t") in ("code", "ex"):
                for k in ("lines", "solution"):
                    v = b.get(k)
                    if isinstance(v, list) and v:
                        out.append((f"L{lesson['n']} blk{i} {b.get('t')}.{k}", [str(x) for x in v]))
    for qi, q in enumerate(data.get("quiz") or []):
        if q.get("t") == "code":
            for k in ("answer", "given"):
                v = q.get(k)
                if isinstance(v, list) and v:
                    out.append((f"quiz{qi}.{k}", [str(x) for x in v]))
    return out


def test_code_programs_balanced():
    """الأقواس في برنامج الحل لازم تتفتح وتتقفل بترتيب صح، مهما كان عدد سطوره."""
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, lines in code_programs(n):
            # الكود المعطى في التمرين ممكن يكون ناقص بالقصد (الطالب بيكمله)،
            # فبنفحص التوازن على الحل الكامل بس.
            if where.endswith(".given"):
                continue
            stack = []
            for ch in "\n".join(lines):
                if ch in "{([":
                    stack.append(ch)
                elif ch in CODE_PAIRS:
                    if not stack or stack[-1] != CODE_PAIRS[ch]:
                        bad.append((n, where, "قوس قافل من غير فاتح"))
                        break
                    stack.pop()
            else:
                if stack:
                    bad.append((n, where, "قوس فاتح من غير قافل " + "".join(stack)))
    assert not bad, f"كود مش متوازن: {bad[:5]}"


def test_code_lines_not_reversed():
    """سطور الكود (الحل/المعطى/إجابة الاختبار) مش مقلوبة زي ما طلعت من الـPDF."""
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, lines in code_programs(n):
            for line in lines:
                if line.lstrip()[:1] in (";", "]", "{"):
                    bad.append((n, where, "علامة في أول السطر", line[:50]))
                    continue
                for pat, label in CODE_BAD:
                    if pat.search(line):
                        bad.append((n, where, label, line[:60]))
    assert not bad, f"كود مقلوب: {bad[:5]}"


REVERSED_ELSE = re.compile(r"\}\s*\.?\s*else\s*\{?\s*processing|else\{processing")


def test_no_reversed_else_in_prose():
    """"} else {processing" في الشرح لازم تبقى "else {processing}" — الـPDF قلبها."""
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if ".lines" in where or ".solution" in where or ".options" in where:
                continue
            if REVERSED_ELSE.search(s):
                bad.append((n, where, s[:90]))
    assert not bad, f"else مقلوبة: {bad[:5]}"


QUOTED_SPAN = re.compile(r"«[^»]*»|\"[^\"]*\"|'[^']*'|`[^`]*`")
PROSE_PAIRS = {"}": "{", ")": "(", "]": "["}


def prefix_bad(text, require_balanced=True):
    """قوس قافل بيقفل قبل ما يتفتح = تكسير الـPDF ("(console)." طلعت "). (console.")."""
    stack = []
    for ch in QUOTED_SPAN.sub("", text):
        if ch in "{([":
            stack.append(ch)
        elif ch in PROSE_PAIRS:
            if not stack or stack[-1] != PROSE_PAIRS[ch]:
                return True
            stack.pop()
    return bool(stack) if require_balanced else False


def test_prose_brackets_open_before_close():
    """الشرح والأسئلة: الأقواس لازم تتفتح قبل ما تتقفل. الأقواس المتنصصة («}») مستثناة لأنها كلام عن الرمز."""
    bad = []
    for n in range(1, content.levels_count() + 1):
        data = content.level(n)
        for lesson in data["lessons"]:
            for i, b in enumerate(lesson.get("blocks") or []):
                t = b.get("t")
                where = f"L{n} {t} {lesson['n']}.{i}"
                if t == "say" and prefix_bad(b.get("text") or ""):
                    bad.append((where, (b.get("text") or "")[:80]))
                elif t == "ex":
                    for j, line in enumerate(b.get("prompt") or []):
                        if prefix_bad(line):
                            bad.append((f"{where} prompt[{j}]", line[:80]))
                    if b.get("hint") and prefix_bad(b["hint"]):
                        bad.append((f"{where} hint", b["hint"][:80]))
                elif t == "ask":
                    for j, opt in enumerate(b.get("options") or []):
                        if prefix_bad(opt, require_balanced=False):
                            bad.append((f"{where} opt[{j}]", opt[:80]))
        for qi, q in enumerate(data.get("quiz") or []):
            for k in ("q", "why", "hint"):
                if q.get(k) and prefix_bad(q[k]):
                    bad.append((f"L{n} quiz{qi}.{k}", q[k][:80]))
            for j, opt in enumerate(q.get("options") or []):
                if prefix_bad(opt, require_balanced=False):
                    bad.append((f"L{n} quiz{qi}.opt[{j}]", opt[:80]))
    assert not bad, f"قوس مقفول قبل ما يتفتح: {bad[:5]}"


def test_incomplete_marker_survives():
    """الجملة المقطوعة بتفضل معلمة [...] — التنظيف مابياكلهاش."""
    assert textfix.clean("أنشئ برنامجك كما يلي [...]") == "أنشئ برنامجك كما يلي [...]"
    assert textfix.clean_text("قيمة number [...]") == "قيمة number [...]"
    marked = {
        (4, 1, "q"), (4, 2, "q"), (4, 7, "q"), (5, 3, "q"), (9, 4, "hint"),
    }
    for n, qi, field in marked:
        got = content.level(n)["quiz"][qi].get(field) or ""
        assert "[...]" in got, f"L{n} quiz{qi}.{field} ناقص علامة القطع: {got!r}"


def test_quote_spacing_not_eaten():
    """المسافة حوالين علامات التنصيص الإنجليزي مابتتشالش."""
    keep = [
        'اضغط على "Answer".',
        'إذا ضغطت على "Run Code" فلن يكون هناك أي مخرجات.',
        'الأقواس "( )" هو "Math.min" لـ Minimum Boy',
    ]
    for s in keep:
        assert textfix.clean(s) == s, f"اتغيرت: {textfix.clean(s)!r}"
        assert textfix.clean_text(s) == s, f"اتغيرت (clean_text): {textfix.clean_text(s)!r}"
    # المسافة اللي جوّه التنصيص لسه بتتشال لما تكون هي التكسير
    assert textfix.clean('(" المصفوفة ")') == '("المصفوفة")'


def test_speaker_label_and_quote_trim():
    """«الطالب \": ...» بتتحول «الطالب: \"...»، ومسافات جوّه التنصيص بتتشال بأمان."""
    assert textfix.clean_text('الطالب ": أنا واثق ".') == 'الطالب: "أنا واثق ".'
    assert textfix.clean_text('كتابة " دليل تعليمات " هنا') == 'كتابة "دليل تعليمات" هنا'
    # تنصيص مش متوازن: الكلمة اللي قبل القوس مابتلزقش فيه
    assert 'الـ "1' in textfix.clean_text('بينما الـ "1 في السطر الثاني')
    # مسافة بين جملتين متنصصتين مابتتشالش
    assert textfix.clean_text('يعرض "a". وإلا "b".') == 'يعرض "a". وإلا "b".'


def test_hint_semicolon_and_dash():
    """«);،» و«;» الزيادة في آخر الهينت، والشرطة اللي في أول السطر."""
    hint = textfix.clean('للعرض في وحدة التحكم: console.log("النص");، النص بين علامتي اقتباس مزدوجة، '
                         'والسطر ينتهي بفاصلة منقوطة ;')
    assert hint == ('للعرض في وحدة التحكم: console.log("النص")؛ النص بين علامتي اقتباس مزدوجة، '
                    'والسطر ينتهي بفاصلة منقوطة.')
    assert textfix.clean("— التعبير الشرطي هو كذا") == "التعبير الشرطي هو كذا"
    assert textfix.clean("— تأكد من كتابة الحرف M") == "تأكد من كتابة الحرف M"


def test_no_bare_exercise_prompt():
    """مفيش تمرين نصه «أنشئ برنامجك كما يلي.» لوحده من غير خطوات ولا علامة [...]."""
    bare = {"أنشئ برنامجك كما يلي.", "أنشئ برنامجك كما يلي"}
    bad = []
    for n in range(1, content.levels_count() + 1):
        for les in content.level(n)["lessons"]:
            for bi, b in enumerate(les.get("blocks") or []):
                if b.get("t") != "ex":
                    continue
                pr = b.get("prompt") or []
                if len(pr) == 1 and pr[0].strip() in bare:
                    bad.append((n, les["n"], bi))
    assert not bad, f"تمارين من غير خطوات ولا علامة قطع: {bad[:5]}"


SPEAKER_PAREN = re.compile(r"(?:الطالب|كودي|ريكي)\s*\(\s*:")
COMMA_CODE = re.compile(
    r"(?<![\u0621-\u064A])(?:اسمه|اسمها|باسم|المتغير|استخدام|استخدم|في|إلى|الـ|و|يعرض|سيعرض|"
    r"تعرض|مثل|تكتب|كانت|كان|ستكون|النتيجة|البرنامج|صحيحا|خاطئا|له|أن|من|الشرطي|جملة|ليس|"
    r"إليه|تعني|الوسيط)\s*،\s*[A-Za-z]"
)
REVERSED_QUOTE_DOT = re.compile(r'"\s*\.\s*"\s*[A-Za-z]')


def test_speaker_label_paren_swap():
    """«كودي (: ...» / «الطالب (: ...» — النقطتين والقوس اتقلبوا في تسمية المتكلم."""
    assert textfix.clean_text("كودي (: يا إلهي!)") == "كودي: (يا إلهي!)"
    assert textfix.clean_text("الطالب (: أووو)...") == "الطالب: (أووو)..."
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if SPEAKER_PAREN.search(s):
                bad.append((n, where, s[:80]))
    assert not bad, f"تسمية متكلم مقلوبة: {bad[:5]}"


def test_comma_before_code_token():
    """«في، console.log» / «اسمه، fish» — فاصلة دخلت مكان المسافة قبل كود."""
    assert textfix.clean_text("في، console.log محتوى") == "في console.log محتوى"
    assert textfix.clean_text("متغيرا اسمه، fish لذا") == "متغيرا اسمه fish لذا"
    assert textfix.clean_text("الحساب و، codycoins") == "الحساب و codycoins"
    # الفاصلة الحقيقية قبل كلمة إنجليزية مابتتشالش
    assert textfix.clean_text("هممم، return") == "هممم، return"
    assert textfix.clean_text("إذن، JavaScript") == "إذن، JavaScript"
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if COMMA_CODE.search(s):
                bad.append((n, where, s[:90]))
    assert not bad, f"فاصلة قبل كود: {bad[:5]}"


def test_ask_fields_clean():
    """أسئلة ask: مفيش خيار حرف واحد، ولا نقطة وتنصيص مقلوبين، ولا فاصلة قبل نقطتين."""
    bad = []
    for n in range(1, content.levels_count() + 1):
        for les in content.level(n)["lessons"]:
            for bi, b in enumerate(les.get("blocks") or []):
                if b.get("t") not in ("ask", "ask_opts"):
                    continue
                where = f"L{n}.{les['n']}.{bi}"
                for j, o in enumerate(b.get("options") or []):
                    if len(o.strip()) < 2:
                        bad.append((where, f"opt{j}", "خيار حرف واحد", o))
                    if REVERSED_QUOTE_DOT.search(o):
                        bad.append((where, f"opt{j}", "نقطة وتنصيص مقلوبين", o))
                    if SPEAKER_PAREN.search(o):
                        bad.append((where, f"opt{j}", "تسمية متكلم مقلوبة", o))
                    if re.search(r"[,.،]\s*:", o):
                        bad.append((where, f"opt{j}", "فاصلة قبل نقطتين", o))
                if re.search(r"[,.،]\s*:", b.get("q") or ""):
                    bad.append((where, "q", "فاصلة قبل نقطتين", b.get("q")))
    assert not bad, f"سؤال فيه تكسير: {bad[:6]}"


def test_say_gaps_marked():
    """الجمل اللي اتقطعت في الـPDF ومش معروف آخرها بتفضل معلمة [...]."""
    def say(n, ln, bi):
        les = [l for l in content.level(n)["lessons"] if l["n"] == ln][0]
        return les["blocks"][bi].get("text") or ""

    for n, ln, bi in ((2, 2, 3), (7, 2, 21), (7, 3, 35), (12, 3, 12), (3, 2, 12), (1, 5, 9)):
        assert "[...]" in say(n, ln, bi), (n, ln, bi, say(n, ln, bi))
    assert "لأن [...] غير ضرورية" in say(3, 2, 12)
    # علامة القطع في آخر الجملة المقطوعة، ومفيش كلمة مخترعة بعدها
    for n, ln, bi in ((2, 2, 3), (7, 2, 21), (7, 3, 35), (12, 3, 12), (1, 5, 9)):
        assert say(n, ln, bi).rstrip().endswith("[...]"), (n, ln, bi)


def test_ask_quote_dot_fixed():
    """«الناتج "."Lucky today» لازم تبقى «الناتج "Lucky today."»."""
    les = [l for l in content.level(13)["lessons"] if l["n"] == 3][0]
    opts = les["blocks"][33]["options"]
    assert opts == ['ظهر عندي الناتج "Lucky today."', 'ظهر عندي الناتج "Unlucky today."'], opts


COMMA_NUM = re.compile(
    r"(?:على|قيمته|بمقدار|الفصل|الرقم|و|رقم|أضيفت|ثم)\s*،\s*(?=[\d\"'(])"
)
QUOTE_BEFORE_NUM = re.compile(r'[A-Za-z\u0621-\u064A]"\d')


def test_comma_before_number():
    """«على، 100» / «بمقدار، 1» — فاصلة دخلت مكان المسافة قبل رقم."""
    cases = {
        "إذا لم تحصل على، 100": "إذا لم تحصل على 100",
        "تزيد القيمة بمقدار، 1": "تزيد القيمة بمقدار 1",
        "في الفصل، 9 تعلمنا": "في الفصل 9 تعلمنا",
        "المدخلة هي 5 و، 10": "المدخلة هي 5 و 10",
        "قيمته، 30 لذا": "قيمته 30 لذا",
    }
    for raw, want in cases.items():
        got = textfix.clean_text(raw)
        assert got == want, f"{raw!r} -> {got!r} مش {want!r}"
    # الفاصلة الحقيقية (بعد «مهلا» أو في قائمة أرقام) مابتتشالش
    for keep in ('مهلا، "طول المصفوفة"', "لكنها، 2، 1، 0"):
        assert textfix.clean_text(keep) == keep, keep
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if COMMA_NUM.search(s):
                bad.append((n, where, s[:90]))
    assert not bad, f"فاصلة قبل رقم: {bad[:5]}"


def test_split_word_repaired():
    """«ك تب» / «سيحد د» / «كانيحد د» — مسافة دخلت جوّه الكلمة."""
    assert textfix.clean_text("فصاعدا، ك تب برنامج") == "فصاعدا، كتب برنامج"
    assert textfix.clean_text("الكلمة ك تب هنا") == "الكلمة كتب هنا"
    def say(n, ln, bi):
        les = [l for l in content.level(n)["lessons"] if l["n"] == ln][0]
        return les["blocks"][bi].get("text") or ""

    assert "سيحدد الحاسوب" in say(17, 1, 10)
    assert "كان يحدد إذا" in say(17, 1, 12)
    assert "أود أن أحدث برنامج" in say(16, 3, 3)
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if re.search(r"(?<![\u0621-\u064A])ك\s+تب(?![\u0621-\u064A])", s):
                bad.append((n, where, s[:80]))
    assert not bad, f"كلمة متقطعة: {bad[:5]}"


def test_quote_not_before_number():
    """قوس التنصيص القافل مكانه بعد الرقم: «تساوي"100» -> «تساوي 100"»."""
    def say(n, ln, bi):
        les = [l for l in content.level(n)["lessons"] if l["n"] == ln][0]
        return les["blocks"][bi].get("text") or ""

    assert '"الحصول على 100"' in say(5, 2, 11)
    assert '"إذا كانت قيمة المتغير science تساوي 100"' in say(5, 4, 7)
    assert '"إذا كان مجموع الفاتورة ≥ 3000"' in say(9, 2, 18)
    assert '"المتغير count أقل من 10"' in say(10, 2, 33)
    assert '"min رقم 2"' in say(12, 3, 13)
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if ".lines" in where or ".solution" in where or ".options" in where:
                continue
            if QUOTE_BEFORE_NUM.search(s):
                bad.append((n, where, s[:90]))
    assert not bad, f"تنصيص قبل رقم: {bad[:5]}"


def test_no_empty_quote_placeholder():
    """«على سبيل المثال "":» — تنصيص فاضي قبل النقطتين بيتشال."""
    def say(n, ln, bi):
        les = [l for l in content.level(n)["lessons"] if l["n"] == ln][0]
        return les["blocks"][bi].get("text") or ""

    assert '""' not in say(11, 1, 3)
    assert "على سبيل المثال: إذا كان" in say(11, 1, 3)


BAD_SPLITS = ("المحر ر", "المخر ج", "لنجر بخطوة", "أننص")


def test_split_words_repaired():
    """كلمة اتقسمت بمسافة جوّاها: «المحر ر» / «المخر ج» / «أننص» / «لنجر بخطوة»."""
    cases = {
        "في المحر ر متماثلان": "في المحرر متماثلان",
        "ما المخر ج؟": "ما المخرج؟",
        "لنجر بخطوة بخطوة!": "لنجرب خطوة بخطوة!",
        "تأكد من أننص المسألة": "تأكد من أن نص المسألة",
    }
    for raw, want in cases.items():
        got = textfix.clean_text(raw)
        assert got == want, f"{raw!r} -> {got!r} مش {want!r}"
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            for frag in BAD_SPLITS:
                if frag in s:
                    bad.append((n, where, frag))
    assert not bad, f"كلمات متقطعة: {bad[:5]}"


def test_speaker_label_before_number():
    """«الطالب 9.6: غ» — الرقم والغ اتعكسوا مع تسمية المتكلم."""
    les = [l for l in content.level(12)["lessons"] if l["n"] == 1][0]
    t = les["blocks"][9]["text"]
    assert "الطالب: 9.6 غ" in t and "الطالب: 10.3 غ" in t, t
    bad = []
    for n in range(1, content.levels_count() + 1):
        for where, s in texts_of(n):
            if re.search(r"(?:الطالب|كودي)\s+\d", s):
                bad.append((n, where, s[:80]))
    assert not bad, f"تسمية متكلم بعد رقم: {bad[:5]}"


if __name__ == "__main__":
    test_no_broken_parens()
    test_learn_not_leading_latin()
    test_level9_intro()
    test_fixed_quiz_questions()
    test_no_scrambled_options_left()
    test_given_code_not_reversed()
    test_no_glued_words()
    test_no_glued_scripts()
    test_glued_punct_and_quiz_hints()
    test_no_unbalanced_quotes()
    test_bang_before_number_and_colon()
    test_no_displaced_period_artifacts()
    test_no_reversed_brackets()
    test_code_programs_balanced()
    test_code_lines_not_reversed()
    test_no_reversed_else_in_prose()
    test_prose_brackets_open_before_close()
    test_incomplete_marker_survives()
    test_quote_spacing_not_eaten()
    test_speaker_label_and_quote_trim()
    test_hint_semicolon_and_dash()
    test_no_bare_exercise_prompt()
    test_speaker_label_paren_swap()
    test_comma_before_code_token()
    test_ask_fields_clean()
    test_say_gaps_marked()
    test_ask_quote_dot_fixed()
    test_comma_before_number()
    test_split_word_repaired()
    test_quote_not_before_number()
    test_no_empty_quote_placeholder()
    test_split_words_repaired()
    test_speaker_label_before_number()
    print("✅ تصحيحات النص شغالة")
