# -*- coding: utf-8 -*-
"""GOO toolbox: pure offline text/dev/calc tools (stdlib only). Each tool: fn(text, params) -> str; raises ValueError with an Arabic message on bad input."""
import base64
import colorsys
import csv
import datetime
import difflib
import hashlib
import html
import io
import json
import math
import re
import secrets
import statistics
import unicodedata
import urllib.parse
import uuid

_AR_DIG = dict(zip('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789'))


def num(s):
    s = ''.join(_AR_DIG.get(c, c) for c in str(s)).strip().replace(',', '').replace('٫', '.').replace('٬', '')
    try:
        return float(s)
    except Exception:
        raise ValueError('اكتب رقم صحيح')


def nums(text):
    t = ''.join(_AR_DIG.get(c, c) for c in text).replace('٫', '.')
    r = re.findall(r'-?\d+(?:\.\d+)?', t)
    if not r:
        raise ValueError('اكتب أرقام مفصولة بمسافة أو فاصلة')
    return [float(x) for x in r]


def g(x):
    if isinstance(x, float) and x == int(x) and abs(x) < 1e15:
        return str(int(x))
    return ('%.6f' % x).rstrip('0').rstrip('.') if isinstance(x, float) else str(x)


# ---------------- text
def words(t, p):
    return str(len(t.split()))


def chars(t, p):
    return 'بالمسافات: %d\nبدون مسافات: %d' % (len(t), len(''.join(t.split())))


def sentences(t, p):
    return str(len([x for x in re.split(r'[.!?؟…\n]+', t) if x.strip()]))


def paragraphs(t, p):
    return str(len([x for x in re.split(r'\n\s*\n', t) if x.strip()]))


def reading_time(t, p):
    w = len(t.split())
    m = w / 200.0
    return '%d كلمة\nوقت القراءة تقريبا: %s دقيقة' % (w, g(round(m, 1)))


def case_conv(t, p):
    m = p['mode']
    if m == 'كبير':
        return t.upper()
    if m == 'صغير':
        return t.lower()
    if m == 'عناوين':
        return t.title()
    return '. '.join(s.strip().capitalize() for s in t.split('.'))


def clean_text(t, p):
    ls = [re.sub(r'[ \t]+', ' ', l).strip() for l in t.split('\n')]
    return '\n'.join(l for l in ls if l)


def dedupe(t, p):
    seen, out = set(), []
    for l in t.split('\n'):
        if l.strip() not in seen:
            seen.add(l.strip())
            out.append(l)
    return '\n'.join(out)


def sort_lines(t, p):
    ls = [l for l in t.split('\n') if l.strip()]
    return '\n'.join(sorted(ls, reverse=(p['mode'] == 'تنازلي')))


def reverse_lines(t, p):
    return '\n'.join(reversed(t.split('\n')))


def reverse_text(t, p):
    return t[::-1]


def b64(t, p):
    if p['mode'] == 'ترميز':
        return base64.b64encode(t.encode('utf-8')).decode()
    try:
        return base64.b64decode(t.strip().encode(), validate=True).decode('utf-8')
    except Exception:
        raise ValueError('النص ده مش Base64 صالح')


def urlenc(t, p):
    return urllib.parse.quote(t, safe='') if p['mode'] == 'ترميز' else urllib.parse.unquote(t)


def htmlent(t, p):
    return html.escape(t) if p['mode'] == 'ترميز' else html.unescape(t)


def ar_norm(t, p):
    t = ''.join(c for c in t if not (0x064B <= ord(c) <= 0x065F or ord(c) in (0x0670, 0x0640)))
    for a in 'إأآٱ':
        t = t.replace(a, 'ا')
    return t.replace('ى', 'ي').replace('ة', 'ه') if p['mode'] == 'كامل' else t.replace('ى', 'ي')


def tashkeel(t, p):
    return ''.join(c for c in t if not (0x064B <= ord(c) <= 0x065F or ord(c) in (0x0670, 0x0640)))


def unicode_inspect(t, p):
    out = []
    for c in t[:300]:
        try:
            n = unicodedata.name(c)
        except ValueError:
            n = '?'
        out.append('%s  U+%04X  %s' % (c if c.strip() else '·', ord(c), n))
    return '\n'.join(out)


def text_diff(t, p):
    if '\n===\n' not in t:
        raise ValueError('اكتب النص الأول، وبعده سطر فيه === لوحده، وبعده النص التاني')
    a, b = t.split('\n===\n', 1)
    d = list(difflib.unified_diff(a.split('\n'), b.split('\n'), 'قبل', 'بعد', lineterm='', n=1))
    return '\n'.join(d) if d else 'النصين متطابقين'


def lorem(t, p):
    n = max(1, min(20, int(num(p['n']))))
    if p['lang'] == 'عربي':
        base = 'هذا نص تجريبي يستخدم لملء المساحة في التصميم وهو لا يحمل معنى محددا ويمكن استبداله بالنص الحقيقي لاحقا'
    else:
        base = 'Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua'
    return '\n\n'.join(base + '.' for _ in range(n))


# ---------------- dev
def json_fmt(t, p):
    try:
        o = json.loads(t)
    except Exception as e:
        raise ValueError('JSON غير صالح: %s' % e)
    if p['mode'] == 'ضغط':
        return json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    return json.dumps(o, ensure_ascii=False, indent=2)


def regex_test(t, p):
    if '\n===\n' not in t:
        raise ValueError('اكتب النمط في أول سطر، وبعده سطر === ، وبعده النص')
    pat, txt = t.split('\n===\n', 1)
    try:
        r = re.compile(pat.strip())
    except re.error as e:
        raise ValueError('نمط غير صالح: %s' % e)
    ms = list(r.finditer(txt))
    if not ms:
        return 'مفيش تطابق'
    out = ['%d تطابق' % len(ms)]
    for m in ms[:200]:
        out.append('[%d-%d] %s %s' % (m.start(), m.end(), m.group(0), list(m.groups()) if m.groups() else ''))
    return '\n'.join(out)


def uuids(t, p):
    return '\n'.join(str(uuid.uuid4()) for _ in range(max(1, min(50, int(num(p['n']))))))


def text_hash(t, p):
    b = t.encode('utf-8')
    return '\n'.join('%s: %s' % (a.upper(), hashlib.new(a, b).hexdigest()) for a in ('md5', 'sha1', 'sha256', 'sha512'))


def unix_time(t, p):
    t = t.strip()
    if re.match(r'^-?\d+(\.\d+)?$', ''.join(_AR_DIG.get(c, c) for c in t)):
        v = num(t)
        if v > 1e11:
            v /= 1000.0
        try:
            d = datetime.datetime.utcfromtimestamp(v)
        except Exception:
            raise ValueError('رقم كبير أوي')
        return 'UTC: %s' % d.strftime('%Y-%m-%d %H:%M:%S')
    try:
        d = datetime.datetime.strptime(t, '%Y-%m-%d %H:%M:%S')
    except Exception:
        try:
            d = datetime.datetime.strptime(t, '%Y-%m-%d')
        except Exception:
            raise ValueError('اكتب رقم يونكس، أو تاريخ بصيغة 2026-11-28 14:30:00 (UTC)')
    return str(int((d - datetime.datetime(1970, 1, 1)).total_seconds()))


def color_conv(t, p):
    s = t.strip().lower()
    m = re.match(r'^#?([0-9a-f]{6})$', s)
    if m:
        h = m.group(1)
        r, gg, b = int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16)
    else:
        v = re.findall(r'\d+', s)
        if len(v) != 3 or any(int(x) > 255 for x in v):
            raise ValueError('اكتب HEX زي #7c4dff أو RGB زي 124,77,255')
        r, gg, b = [int(x) for x in v]
    hh, l, ss = colorsys.rgb_to_hls(r / 255.0, gg / 255.0, b / 255.0)
    return 'HEX: #%02x%02x%02x\nRGB: %d, %d, %d\nHSL: %d, %d%%, %d%%' % (r, gg, b, r, gg, b, round(hh * 360), round(ss * 100), round(l * 100))


def json_csv(t, p):
    if p['mode'] == 'JSON إلى CSV':
        try:
            o = json.loads(t)
        except Exception as e:
            raise ValueError('JSON غير صالح: %s' % e)
        if isinstance(o, dict):
            o = [o]
        if not isinstance(o, list) or not o or not all(isinstance(x, dict) for x in o):
            raise ValueError('محتاج قائمة كائنات JSON')
        keys = []
        for x in o:
            for k in x:
                if k not in keys:
                    keys.append(k)
        f = io.StringIO()
        w = csv.writer(f, lineterminator='\n')
        w.writerow(keys)
        for x in o:
            w.writerow([x.get(k, '') for k in keys])
        return f.getvalue()
    rows = list(csv.reader(io.StringIO(t)))
    if len(rows) < 1:
        raise ValueError('CSV فاضي')
    h = rows[0]
    return json.dumps([dict(zip(h, r)) for r in rows[1:]], ensure_ascii=False, indent=2)


def jwt_view(t, p):
    parts = t.strip().split('.')
    if len(parts) < 2:
        raise ValueError('ده مش JWT صالح')
    out = []
    for nm, x in zip(('Header', 'Payload'), parts[:2]):
        try:
            d = base64.urlsafe_b64decode(x + '=' * (-len(x) % 4)).decode('utf-8')
            out.append('%s:\n%s' % (nm, json.dumps(json.loads(d), ensure_ascii=False, indent=2)))
        except Exception:
            raise ValueError('JWT تالف')
    out.append('(العرض فقط. التوقيع مش بيتم التحقق منه)')
    return '\n\n'.join(out)


def base_conv(t, p):
    fb, tb = int(p['from']), int(p['to'])
    s = t.strip().lower().replace(' ', '')
    try:
        v = int(s, fb)
    except Exception:
        raise ValueError('الرقم ده مش صالح في النظام %d' % fb)
    digs = '0123456789abcdefghijklmnopqrstuvwxyz'
    if v == 0:
        return '0'
    n, out = abs(v), ''
    while n:
        out = digs[n % tb] + out
        n //= tb
    return ('-' if v < 0 else '') + out


# ---------------- calculators
def percent(t, p):
    a, b = (nums(t) + [0, 0])[:2]
    m = p['mode']
    if m == 'نسبة من رقم':
        return '%s%% من %s = %s' % (g(a), g(b), g(a * b / 100.0))
    if m == 'كام نسبة':
        if b == 0:
            raise ValueError('الرقم التاني لازم يكون مش صفر')
        return '%s هو %s%% من %s' % (g(a), g(round(a / b * 100, 4)), g(b))
    if a == 0:
        raise ValueError('الرقم الأول لازم يكون مش صفر')
    return 'نسبة التغير من %s إلى %s = %s%%' % (g(a), g(b), g(round((b - a) / abs(a) * 100, 4)))


def discount(t, p):
    a, b = (nums(t) + [0, 0])[:2]
    if not 0 <= b <= 100:
        raise ValueError('الخصم من 0 إلى 100')
    d = a * b / 100.0
    return 'قيمة الخصم: %s\nالسعر بعد الخصم: %s' % (g(round(d, 2)), g(round(a - d, 2)))


def tax(t, p):
    a, b = (nums(t) + [0, 0])[:2]
    if p['mode'] == 'إضافة':
        x = a * b / 100.0
        return 'الضريبة: %s\nالإجمالي: %s' % (g(round(x, 2)), g(round(a + x, 2)))
    base = a / (1 + b / 100.0)
    return 'السعر قبل الضريبة: %s\nالضريبة: %s' % (g(round(base, 2)), g(round(a - base, 2)))


def age(t, p):
    from datetime import date
    s = ''.join(_AR_DIG.get(c, c) for c in t).strip().replace('/', '-')
    x = [int(v) for v in re.findall(r'\d+', s)]
    if len(x) != 3:
        raise ValueError('اكتب تاريخ الميلاد زي 2007-07-07 أو 7/7/2007')
    d = date(x[0], x[1], x[2]) if x[0] > 31 else date(x[2], x[1], x[0])
    n = date.today()
    if d > n:
        raise ValueError('التاريخ في المستقبل')
    y = n.year - d.year
    m = n.month - d.month
    dd = n.day - d.day
    if dd < 0:
        m -= 1
        pm = n.month - 1 or 12
        py = n.year if n.month > 1 else n.year - 1
        dd += (date(py + (pm == 12), pm % 12 + 1, 1) - date(py, pm, 1)).days
    if m < 0:
        y -= 1
        m += 12
    nb = date(n.year, d.month, min(d.day, 28)) if (d.month, d.day) != (2, 29) else date(n.year, 2, 28)
    if nb < n:
        nb = date(n.year + 1, nb.month, nb.day)
    return 'عمرك: %d سنة و %d شهر و %d يوم\nأيام العيش: %d يوم\nعيد ميلادك الجاي بعد %d يوم' % (y, m, dd, (n - d).days, (nb - n).days)


def stats(t, p):
    v = nums(t)
    s = sorted(v)
    out = ['العدد: %d' % len(v), 'المجموع: %s' % g(round(sum(v), 6)), 'المتوسط: %s' % g(round(statistics.mean(v), 6)),
           'الوسيط: %s' % g(statistics.median(v)), 'الأصغر: %s' % g(s[0]), 'الأكبر: %s' % g(s[-1]), 'المدى: %s' % g(s[-1] - s[0])]
    try:
        out.append('المنوال: %s' % g(statistics.mode(v)))
    except Exception:
        out.append('المنوال: مفيش')
    if len(v) > 1:
        out.append('الانحراف المعياري (عينة): %s' % g(round(statistics.stdev(v), 6)))
    out.append('الانحراف المعياري (مجتمع): %s' % g(round(statistics.pstdev(v), 6)))
    return '\n'.join(out)


def geometry(t, p):
    v = nums(t)
    s = p['shape']
    pi = math.pi

    def need(n):
        if len(v) < n or any(x <= 0 for x in v[:n]):
            raise ValueError('اكتب %d قيمة موجبة' % n)
    if s == 'دائرة (نق)':
        need(1)
        r = v[0]
        return 'المساحة: %s\nالمحيط: %s' % (g(round(pi * r * r, 4)), g(round(2 * pi * r, 4)))
    if s == 'مستطيل (طول عرض)':
        need(2)
        return 'المساحة: %s\nالمحيط: %s' % (g(v[0] * v[1]), g(2 * (v[0] + v[1])))
    if s == 'مثلث (قاعدة ارتفاع)':
        need(2)
        return 'المساحة: %s' % g(v[0] * v[1] / 2.0)
    if s == 'مثلث (3 أضلاع)':
        need(3)
        a, b, c = v[:3]
        if a + b <= c or a + c <= b or b + c <= a:
            raise ValueError('الأضلاع دي مش بتكون مثلث')
        h = (a + b + c) / 2.0
        return 'المساحة: %s\nالمحيط: %s' % (g(round(math.sqrt(h * (h - a) * (h - b) * (h - c)), 4)), g(a + b + c))
    if s == 'كرة (نق)':
        need(1)
        r = v[0]
        return 'الحجم: %s\nالمساحة السطحية: %s' % (g(round(4 / 3.0 * pi * r ** 3, 4)), g(round(4 * pi * r * r, 4)))
    if s == 'أسطوانة (نق ارتفاع)':
        need(2)
        return 'الحجم: %s' % g(round(pi * v[0] ** 2 * v[1], 4))
    need(3)
    return 'الحجم: %s\nالمساحة الكلية: %s' % (g(v[0] * v[1] * v[2]), g(2 * (v[0] * v[1] + v[1] * v[2] + v[0] * v[2])))


def pass_strength(t, p):
    if not t:
        raise ValueError('اكتب كلمة السر')
    pool = 0
    if re.search(r'[a-z]', t): pool += 26
    if re.search(r'[A-Z]', t): pool += 26
    if re.search(r'\d', t): pool += 10
    if re.search(r'[^A-Za-z0-9]', t): pool += 32
    bits = len(t) * math.log(max(pool, 1), 2)
    common = t.lower() in ('123456', 'password', '12345678', 'qwerty', '111111', '123456789', 'admin', '0000')
    if common:
        bits = min(bits, 10)
    lv = 'ضعيفة جدا' if bits < 28 else 'ضعيفة' if bits < 40 else 'متوسطة' if bits < 60 else 'قوية' if bits < 80 else 'قوية جدا'
    return 'القوة: %s\nتقدير الإنتروبيا: %d بت\nالطول: %d' % (lv, bits, len(t)) + ('\nكلمة سر شائعة جدا' if common else '') + '\n(التقدير تقريبي ومبني على الطول وتنوع الحروف)'


WORDS = ('نجم بحر جبل نهر سحاب قمر شمس ريح رمل نخل زهرة صقر نسر فهد أسد غيم مطر برق رعد ليل فجر ضوء ظل باب نافذة كتاب قلم ورق حبر مفتاح ساعة طريق جسر قارب شراع موج شاطئ واحة صحراء وادي تل سهل غابة حقل بستان عنب تفاح برتقال ليمون تمر زيتون عسل خبز شاي قهوة').split()


def passphrase(t, p):
    n = max(3, min(10, int(num(p['n']))))
    return '-'.join(secrets.choice(WORDS) for _ in range(n)) + '\n(قائمة كلمات صغيرة: %d كلمة، الأمان أقل من كلمة سر عشوائية طويلة)' % len(WORDS)


def pin(t, p):
    n = max(3, min(12, int(num(p['n']))))
    return '\n'.join(''.join(secrets.choice('0123456789') for _ in range(n)) for _ in range(5))


def token(t, p):
    n = max(8, min(128, int(num(p['n']))))
    return secrets.token_hex(n // 2 + 1)[:n] if p['mode'] == 'Hex' else secrets.token_urlsafe(n)[:n]


def picker(t, p):
    ls = [l.strip() for l in t.split('\n') if l.strip()]
    if len(ls) < 2:
        raise ValueError('اكتب خيارين على الأقل، كل خيار في سطر')
    return 'الاختيار: ' + secrets.choice(ls)


def dice(t, p):
    n = max(1, min(20, int(num(p['n']))))
    s = max(2, min(100, int(num(p['sides']))))
    r = [secrets.randbelow(s) + 1 for _ in range(n)]
    return ' + '.join(map(str, r)) + ' = %d' % sum(r) if n > 1 else str(r[0])


def coin(t, p):
    return secrets.choice(['ملك', 'كتابة'])


def roman(t, p):
    s = t.strip().upper()
    vals = [(1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]
    if s.isalpha():
        d = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}
        if any(c not in d for c in s):
            raise ValueError('حروف رومانية غير صالحة')
        tot = 0
        for i, c in enumerate(s):
            tot += -d[c] if i + 1 < len(s) and d[c] < d[s[i + 1]] else d[c]
        return str(tot)
    n = int(num(t))
    if not 1 <= n <= 3999:
        raise ValueError('من 1 إلى 3999')
    out = ''
    for v, r in vals:
        while n >= v:
            out += r
            n -= v
    return out


def num_words_ar(t, p):
    n = int(num(t))
    if not 0 <= n <= 999999999:
        raise ValueError('من 0 إلى 999999999')
    ones = ['', 'واحد', 'اثنان', 'ثلاثة', 'أربعة', 'خمسة', 'ستة', 'سبعة', 'ثمانية', 'تسعة', 'عشرة', 'أحد عشر', 'اثنا عشر', 'ثلاثة عشر', 'أربعة عشر', 'خمسة عشر', 'ستة عشر', 'سبعة عشر', 'ثمانية عشر', 'تسعة عشر']
    tens = ['', '', 'عشرون', 'ثلاثون', 'أربعون', 'خمسون', 'ستون', 'سبعون', 'ثمانون', 'تسعون']
    hund = ['', 'مائة', 'مائتان', 'ثلاثمائة', 'أربعمائة', 'خمسمائة', 'ستمائة', 'سبعمائة', 'ثمانمائة', 'تسعمائة']

    def under1000(x):
        parts = []
        if x >= 100:
            parts.append(hund[x // 100])
            x %= 100
        if x:
            if x < 20:
                parts.append(ones[x])
            else:
                u = x % 10
                parts.append((ones[u] + ' و' if u else '') + tens[x // 10])
        return ' و'.join(parts)
    if n == 0:
        return 'صفر'
    out = []
    mil, r = divmod(n, 1000000)
    th, r = divmod(r, 1000)
    if mil:
        out.append('مليون' if mil == 1 else 'مليونان' if mil == 2 else under1000(mil) + (' ملايين' if mil < 11 else ' مليون'))
    if th:
        out.append('ألف' if th == 1 else 'ألفان' if th == 2 else under1000(th) + (' آلاف' if th < 11 else ' ألف'))
    if r:
        out.append(under1000(r))
    return ' و'.join(out)


def gcd_lcm(t, p):
    v = [int(x) for x in nums(t)]
    if len(v) < 2 or any(x <= 0 for x in v):
        raise ValueError('اكتب رقمين صحيحين موجبين أو أكتر')
    a = v[0]
    l = v[0]
    for x in v[1:]:
        a = math.gcd(a, x)
        l = l * x // math.gcd(l, x)
    return 'القاسم المشترك الأكبر: %d\nالمضاعف المشترك الأصغر: %d' % (a, l)


def prime(t, p):
    n = int(num(t))
    if n < 2 or n > 10 ** 12:
        raise ValueError('من 2 إلى 10^12')
    f, m, d = [], n, 2
    while d * d <= m:
        while m % d == 0:
            f.append(d)
            m //= d
        d += 1 if d == 2 else 2
    if m > 1:
        f.append(m)
    return ('%d عدد أولي' % n) if len(f) == 1 else '%d مش أولي\nالتحليل: %s' % (n, ' × '.join(map(str, f)))


def bmi(t, p):
    w, h = (nums(t) + [0, 0])[:2]
    if w <= 0 or h <= 0:
        raise ValueError('اكتب الوزن (كجم) ثم الطول (سم)')
    b = w / (h / 100.0) ** 2
    c = 'نحافة' if b < 18.5 else 'وزن طبيعي' if b < 25 else 'وزن زائد' if b < 30 else 'سمنة'
    return 'مؤشر كتلة الجسم: %s\nالتصنيف: %s\n(مؤشر عام وليس تشخيصا طبيا)' % (g(round(b, 1)), c)


def tip_split(t, p):
    a, b, c = (nums(t) + [0, 0, 1])[:3]
    if c < 1:
        raise ValueError('عدد الأشخاص لازم 1 أو أكتر')
    tp = a * b / 100.0
    return 'الإكرامية: %s\nالإجمالي: %s\nنصيب الفرد: %s' % (g(round(tp, 2)), g(round(a + tp, 2)), g(round((a + tp) / c, 2)))


def interest(t, p):
    a, r, y = (nums(t) + [0, 0, 0])[:3]
    if a <= 0 or y <= 0:
        raise ValueError('اكتب المبلغ ثم نسبة الفائدة % ثم عدد السنين')
    s = a * r / 100.0 * y
    c = a * (1 + r / 100.0) ** y
    return 'فائدة بسيطة: %s (الإجمالي %s)\nفائدة مركبة سنوية: الإجمالي %s' % (g(round(s, 2)), g(round(a + s, 2)), g(round(c, 2)))


def eq_solve(t, p):
    a, b, c = (nums(t) + [0, 0, 0])[:3]
    if a == 0:
        raise ValueError('a لازم تكون مش صفر')
    d = b * b - 4 * a * c
    if d > 0:
        return 'جذرين حقيقيين:\nس1 = %s\nس2 = %s' % (g(round((-b + math.sqrt(d)) / (2 * a), 6)), g(round((-b - math.sqrt(d)) / (2 * a), 6)))
    if d == 0:
        return 'جذر واحد: %s' % g(round(-b / (2 * a), 6))
    return 'مفيش جذور حقيقية (المميز %s)' % g(d)



def word_freq(t, p):
    ws = re.findall(r'[\w\u0600-\u06FF]+', t.lower())
    if not ws:
        raise ValueError('اكتب نص')
    d = {}
    for w in ws:
        d[w] = d.get(w, 0) + 1
    top = sorted(d.items(), key=lambda x: (-x[1], x[0]))[:30]
    return 'كلمات مختلفة: %d من %d\n\n' % (len(d), len(ws)) + '\n'.join('%s  ×%d' % x for x in top)


def number_lines(t, p):
    return '\n'.join('%d. %s' % (i + 1, l) for i, l in enumerate(t.split('\n')))


def find_replace(t, p):
    f = p['find']
    if not f:
        raise ValueError('اكتب الكلمة المطلوب البحث عنها')
    if p['mode'] == 'Regex':
        try:
            r = re.compile(f)
        except re.error as e:
            raise ValueError('نمط غير صالح: %s' % e)
        out, n = r.subn(p['repl'], t)
    else:
        n = t.count(f)
        out = t.replace(f, p['repl'])
    return out + '\n\n(%d استبدال)' % n


def strip_html(t, p):
    t = re.sub(r'(?is)<(script|style).*?>.*?</\1>', '', t)
    return html.unescape(re.sub(r'<[^>]+>', '', t)).strip()


def slugify(t, p):
    s = re.sub(r'[^\w\u0600-\u06FF]+', '-', t.strip().lower()).strip('-')
    if not s:
        raise ValueError('اكتب نص')
    return s


def digits_conv(t, p):
    if p['mode'] == 'إلى إنجليزي':
        return ''.join(_AR_DIG.get(c, c) for c in t)
    inv = dict(zip('0123456789', '٠١٢٣٤٥٦٧٨٩'))
    return ''.join(inv.get(c, c) for c in t)


def join_lines(t, p):
    ls = [l.strip() for l in t.split('\n') if l.strip()]
    sep = {'مسافة': ' ', 'فاصلة': ', ', 'شرطة': ' - '}[p['sep']]
    return sep.join(ls)


def extract(t, p):
    m = p['what']
    pat = {'إيميلات': r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', 'روابط': r'https?://[^\s<>"]+', 'أرقام': r'-?\d+(?:\.\d+)?'}[m]
    r = re.findall(pat, ''.join(_AR_DIG.get(c, c) for c in t) if m == 'أرقام' else t)
    if not r:
        return 'مفيش نتائج'
    return '%d نتيجة\n' % len(r) + '\n'.join(r)


def url_parse(t, p):
    u = urllib.parse.urlparse(t.strip())
    if not u.scheme or not u.netloc:
        raise ValueError('اكتب رابط كامل يبدأ بـ http')
    q = urllib.parse.parse_qsl(u.query)
    return 'البروتوكول: %s\nالدومين: %s\nالمسار: %s\nالاستعلام: %s' % (u.scheme, u.netloc, u.path or '/', ('\n' + '\n'.join('  %s = %s' % kv for kv in q)) if q else 'مفيش')


def loan(t, p):
    a, r, y = (nums(t) + [0, 0, 0])[:3]
    if a <= 0 or y <= 0 or r < 0:
        raise ValueError('اكتب المبلغ، الفائدة السنوية %، المدة بالسنين')
    n = int(round(y * 12))
    i = r / 1200.0
    m = a / n if i == 0 else a * i / (1 - (1 + i) ** -n)
    return 'القسط الشهري: %s\nإجمالي المدفوع: %s\nإجمالي الفوائد: %s' % (g(round(m, 2)), g(round(m * n, 2)), g(round(m * n - a, 2)))


def zakat(t, p):
    w, n = (nums(t) + [0, 0])[:2]
    if w < 0 or n <= 0:
        raise ValueError('اكتب إجمالي المال ثم قيمة النصاب (من سعر الذهب النهارده، 85 جرام ذهب عيار 24)')
    if w < n:
        return 'المال أقل من النصاب. مفيش زكاة.'
    return 'الزكاة (2.5%%): %s\n(النصاب بتدخله إنت. اتأكد منه ومن شروط الحول من جهة موثوقة)' % g(round(w * 0.025, 2))


def speed(t, p):
    a, b = (nums(t) + [0, 0])[:2]
    if a <= 0 or b <= 0:
        raise ValueError('اكتب قيمتين موجبتين')
    m = p['mode']
    if m == 'السرعة (مسافة، زمن بالساعة)':
        return 'السرعة: %s' % g(round(a / b, 4))
    if m == 'الزمن (مسافة، سرعة)':
        h = a / b
        return 'الزمن: %s ساعة (%d س %d د)' % (g(round(h, 4)), int(h), round((h - int(h)) * 60))
    return 'المسافة: %s' % g(round(a * b, 4))


def fuel(t, p):
    d, c, pr = (nums(t) + [0, 0, 0])[:3]
    if d <= 0 or c <= 0 or pr <= 0:
        raise ValueError('اكتب المسافة كم، الاستهلاك لتر لكل 100 كم، سعر اللتر')
    l = d * c / 100.0
    return 'اللترات: %s\nالتكلفة: %s' % (g(round(l, 2)), g(round(l * pr, 2)))


def time_add(t, p):
    m = re.findall(r'(\d+):(\d+)', ''.join(_AR_DIG.get(c, c) for c in t))
    if not m:
        raise ValueError('اكتب أوقات زي 1:30 و 0:45 (ساعة:دقيقة)')
    tot = sum(int(h) * 60 + int(x) for h, x in m)
    return 'المجموع: %d:%02d  (%d دقيقة)' % (tot // 60, tot % 60, tot)


def avg_grade(t, p):
    v = nums(t)
    return 'المتوسط: %s\nالمجموع: %s\nالعدد: %d' % (g(round(sum(v) / len(v), 3)), g(round(sum(v), 3)), len(v))


# spec: (cat, id, title, desc, fn, params, hint, multiline_input)
M = lambda *x: ('mode', 'الوضع', list(x))
TOOLS = [
    ('نصوص', 'words', 'عداد الكلمات', 'عدّ الكلمات في أي نص', words, [], '', True),
    ('نصوص', 'chars', 'عداد الحروف', 'مع المسافات وبدونها', chars, [], '', True),
    ('نصوص', 'sent', 'عداد الجمل', 'عدّ الجمل', sentences, [], '', True),
    ('نصوص', 'para', 'عداد الفقرات', 'عدّ الفقرات', paragraphs, [], '', True),
    ('نصوص', 'read', 'وقت القراءة', 'الوقت المتوقع للقراءة', reading_time, [], '', True),
    ('نصوص', 'case', 'محول الحروف', 'كبير، صغير، عناوين، جملة', case_conv, [M('كبير', 'صغير', 'عناوين', 'جملة')], '', True),
    ('نصوص', 'clean', 'منظف النصوص', 'إزالة المسافات الزائدة والأسطر الفاضية', clean_text, [], '', True),
    ('نصوص', 'dedupe', 'إزالة الأسطر المكررة', 'احتفظ بالأسطر الفريدة فقط', dedupe, [], '', True),
    ('نصوص', 'sort', 'ترتيب الأسطر', 'ترتيب أبجدي', sort_lines, [M('تصاعدي', 'تنازلي')], '', True),
    ('نصوص', 'revl', 'عكس الأسطر', 'اعكس ترتيب الأسطر', reverse_lines, [], '', True),
    ('نصوص', 'revt', 'عكس النص', 'اعكس حروف النص', reverse_text, [], '', True),
    ('نصوص', 'b64', 'Base64', 'ترميز وفك ترميز', b64, [M('ترميز', 'فك')], '', True),
    ('نصوص', 'url', 'ترميز الروابط', 'URL encode/decode', urlenc, [M('ترميز', 'فك')], '', True),
    ('نصوص', 'html', 'HTML Entities', 'ترميز وفك رموز HTML', htmlent, [M('ترميز', 'فك')], '', True),
    ('نصوص', 'arnorm', 'موحّد الحروف العربية', 'توحيد الألف والياء وإزالة التشكيل', ar_norm, [M('أساسي', 'كامل')], '', True),
    ('نصوص', 'tashk', 'إزالة التشكيل', 'حذف الحركات والتطويل', tashkeel, [], '', True),
    ('نصوص', 'uni', 'فاحص يونيكود', 'كود كل حرف واسمه', unicode_inspect, [], '', True),
    ('نصوص', 'diff', 'مقارنة نصين', 'اكتب النصين وبينهم سطر ===', text_diff, [], 'النص الأول\n===\nالنص التاني', True),
    ('نصوص', 'lorem', 'مولد نص تجريبي', 'نص عربي أو لاتيني', lorem, [('n', 'فقرات', ['3']), ('lang', 'اللغة', ['عربي', 'لاتيني'])], '', False),
    ('مطور', 'json', 'تنسيق وفحص JSON', 'نسّق وافحص واضغط', json_fmt, [M('تنسيق', 'ضغط')], '', True),
    ('مطور', 'regex', 'مختبر Regex', 'النمط، ثم سطر ===، ثم النص', regex_test, [], 'النمط\n===\nالنص', True),
    ('مطور', 'uuid', 'مولد UUID', 'معرفات عشوائية', uuids, [('n', 'العدد', ['5'])], '', False),
    ('مطور', 'hash', 'مولد الهاش للنص', 'MD5 و SHA', text_hash, [], '', True),
    ('مطور', 'unix', 'محول التوقيت Unix', 'رقم إلى تاريخ والعكس (UTC)', unix_time, [], '1700000000', False),
    ('مطور', 'color', 'محول الألوان', 'HEX و RGB و HSL', color_conv, [], '#7c4dff', False),
    ('مطور', 'jcsv', 'JSON و CSV', 'تحويل في الاتجاهين', json_csv, [M('JSON إلى CSV', 'CSV إلى JSON')], '', True),
    ('مطور', 'jwt', 'عارض JWT', 'اعرض محتوى التوكن محليا', jwt_view, [], '', True),
    ('مطور', 'base', 'محول الأنظمة العددية', 'ثنائي وعشري وست عشري وغيره', base_conv, [('from', 'من', ['10', '2', '8', '16', '36']), ('to', 'إلى', ['2', '10', '8', '16', '36'])], '255', False),
    ('حاسبات', 'pct', 'حاسبة النسبة المئوية', 'نسبة من رقم، كام نسبة، نسبة التغير', percent, [M('نسبة من رقم', 'كام نسبة', 'نسبة التغير')], 'اكتب رقمين: 20 150', False),
    ('حاسبات', 'disc', 'حاسبة الخصم', 'السعر ونسبة الخصم', discount, [], '500 20', False),
    ('حاسبات', 'tax', 'حاسبة الضريبة', 'السعر ونسبة الضريبة', tax, [M('إضافة', 'حذف')], '1000 14', False),
    ('حاسبات', 'age', 'حاسبة العمر', 'عمرك بالسنين والشهور والأيام', age, [], '2007-07-07', False),
    ('حاسبات', 'stats', 'حاسبة الإحصاء', 'متوسط ووسيط ومنوال وانحراف', stats, [], '4 8 15 16 23 42', True),
    ('حاسبات', 'geo', 'حاسبة الهندسة', 'مساحات وأحجام', geometry, [('shape', 'الشكل', ['دائرة (نق)', 'مستطيل (طول عرض)', 'مثلث (قاعدة ارتفاع)', 'مثلث (3 أضلاع)', 'كرة (نق)', 'أسطوانة (نق ارتفاع)', 'متوازي مستطيلات (3 أبعاد)'])], '5', False),
    ('حاسبات', 'eq', 'معادلة الدرجة الثانية', 'اكتب a b c', eq_solve, [], '1 -3 2', False),
    ('حاسبات', 'gcd', 'القاسم والمضاعف', 'ق.م.أ و م.م.أ', gcd_lcm, [], '12 18', False),
    ('حاسبات', 'prime', 'عدد أولي وتحليل', 'تحليل لعوامل أولية', prime, [], '360', False),
    ('حاسبات', 'roman', 'أرقام رومانية', 'رقم إلى روماني والعكس', roman, [], '2026', False),
    ('حاسبات', 'nwords', 'الرقم بالحروف (عربي)', 'اكتب رقم يطلع بالحروف', num_words_ar, [], '1250', False),
    ('حاسبات', 'bmi', 'مؤشر كتلة الجسم', 'الوزن كجم ثم الطول سم', bmi, [], '70 175', False),
    ('حاسبات', 'tip', 'تقسيم الحساب', 'المبلغ، الإكرامية %، عدد الأشخاص', tip_split, [], '600 10 4', False),
    ('حاسبات', 'int', 'حاسبة الفائدة', 'المبلغ، الفائدة %، السنين', interest, [], '10000 12 3', False),
    ('خصوصية', 'pstr', 'فحص قوة كلمة السر', 'تقدير تقريبي', pass_strength, [], '', False),
    ('خصوصية', 'pphr', 'مولد عبارة سر', 'كلمات عربية عشوائية', passphrase, [('n', 'عدد الكلمات', ['5'])], '', False),
    ('خصوصية', 'pin', 'مولد PIN', 'أرقام عشوائية آمنة', pin, [('n', 'الطول', ['6'])], '', False),
    ('خصوصية', 'tok', 'مولد توكن', 'Hex أو URL-safe', token, [('n', 'الطول', ['32']), M('Hex', 'URL-safe')], '', False),
    ('إنتاجية', 'pick', 'اختيار عشوائي', 'كل خيار في سطر', picker, [], '', True),
    ('إنتاجية', 'dice', 'نرد', 'عدد وأوجه', dice, [('n', 'العدد', ['1']), ('sides', 'الأوجه', ['6'])], '', False),
    ('إنتاجية', 'coin', 'ملك أو كتابة', 'عملة رقمية', coin, [], '', False),
    ('نصوص', 'freq', 'تكرار الكلمات', 'أكتر الكلمات استخداما', word_freq, [], '', True),
    ('نصوص', 'numl', 'ترقيم الأسطر', 'أضف رقم لكل سطر', number_lines, [], '', True),
    ('نصوص', 'repl', 'بحث واستبدال', 'عادي أو Regex', find_replace, [('find', 'ابحث عن', ['']), ('repl', 'استبدل بـ', ['']), M('عادي', 'Regex')], '', True),
    ('نصوص', 'joinl', 'دمج الأسطر', 'ضم الأسطر في سطر واحد', join_lines, [('sep', 'الفاصل', ['مسافة', 'فاصلة', 'شرطة'])], '', True),
    ('نصوص', 'digits', 'تحويل الأرقام', 'عربي وإنجليزي', digits_conv, [M('إلى إنجليزي', 'إلى عربي')], '', True),
    ('نصوص', 'extract', 'استخراج من النص', 'إيميلات أو روابط أو أرقام', extract, [('what', 'استخرج', ['إيميلات', 'روابط', 'أرقام'])], '', True),
    ('مطور', 'html2t', 'إزالة وسوم HTML', 'نص صافي من HTML', strip_html, [], '', True),
    ('مطور', 'slug', 'مولد Slug', 'رابط نظيف من عنوان', slugify, [], '', False),
    ('مطور', 'urlp', 'تحليل الرابط', 'الدومين والمسار والمعاملات', url_parse, [], 'https://example.com/a/b?x=1&y=2', False),
    ('حاسبات', 'loan', 'حاسبة القسط', 'المبلغ، الفائدة السنوية %، السنين', loan, [], '100000 15 5', False),
    ('حاسبات', 'zakat', 'حاسبة الزكاة', 'إجمالي المال ثم النصاب', zakat, [], '200000 150000', False),
    ('حاسبات', 'speed', 'السرعة والزمن والمسافة', 'احسب الناقص', speed, [('mode', 'احسب', ['السرعة (مسافة، زمن بالساعة)', 'الزمن (مسافة، سرعة)', 'المسافة (سرعة، زمن)'])], '120 80', False),
    ('حاسبات', 'fuel', 'تكلفة الوقود', 'مسافة، لتر/100كم، سعر اللتر', fuel, [], '300 8 12', False),
    ('حاسبات', 'tadd', 'جمع الأوقات', 'ساعة:دقيقة لكل سطر', time_add, [], '1:30\n0:45\n2:10', True),
    ('حاسبات', 'avg', 'متوسط الدرجات', 'اكتب الدرجات', avg_grade, [], '85 90 78', False),
]
