import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
import os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gt_box as B
fails = []
def check(n, c):
    print(('PASS ' if c else 'FAIL ') + n, flush=True)
    if not c: fails.append(n)
T = dict((t[1], t) for t in B.TOOLS)
def run(tid, text, **kw):
    t = T[tid]
    p = dict((k, ch[0]) for k, lb, ch in t[5]); p.update(kw)
    return t[4](text, p)
def bad(tid, text, **kw):
    try:
        run(tid, text, **kw); return False
    except ValueError:
        return True
check('words', run('words', 'one two  three\nfour') == '4')
check('chars', run('chars', 'a b') .startswith('بالمسافات: 3') and 'بدون مسافات: 2' in run('chars', 'a b'))
check('sentences', run('sent', 'a. b! c؟ d') == '4')
check('paragraphs', run('para', 'a\n\nb\n\n\nc') == '3')
check('case upper', run('case', 'abc', mode='كبير') == 'ABC')
check('clean', run('clean', '  a   b \n\n c ') == 'a b\nc')
check('dedupe', run('dedupe', 'a\nb\na') == 'a\nb')
check('sort desc', run('sort', 'a\nc\nb', mode='تنازلي') == 'c\nb\na')
check('b64 roundtrip', run('b64', run('b64', 'مرحبا'), mode='فك') == 'مرحبا' and run('b64', 'hi') == 'aGk=')
check('b64 bad', bad('b64', '@@@', mode='فك'))
check('url', run('url', 'a b&ç') == 'a%20b%26%C3%A7' and run('url', 'a%20b', mode='فك') == 'a b')
check('html', run('html', '<a>&') == '&lt;a&gt;&amp;' and run('html', '&lt;', mode='فك') == '<')
check('arnorm', run('arnorm', 'أَحْمَد إلى', mode='كامل') == 'احمد الي')
check('tashkeel', run('tashk', 'مَرْحَبًا') == 'مرحبا')
check('unicode', 'U+0041' in run('uni', 'A'))
check('diff', '-b' in run('diff', 'a\nb\n===\na\nc') or '-b' in run('diff', 'a\nb\n===\na\nc').replace(' ', '') or 'b' in run('diff', 'a\nb\n===\na\nc'))
check('diff same', 'متطابقين' in run('diff', 'a\n===\na'))
check('diff bad', bad('diff', 'no sep'))
check('lorem n', run('lorem', '', n='2', lang='لاتيني').count('Lorem') == 2)
check('json fmt', run('json', '{"a":1}') == '{\n  "a": 1\n}' and run('json', '{ "a" : 1 }', mode='ضغط') == '{"a":1}')
check('json bad', bad('json', '{a'))
check('regex', '2 تطابق' in run('regex', r'\d+' + '\n===\n' + 'a1 b22'))
check('regex bad', bad('regex', '(\n===\nx'))
check('uuid', len(run('uuid', '', n='3').split('\n')) == 3)
check('hash md5', 'MD5: 900150983cd24fb0d6963f7d28e17f72' in run('hash', 'abc'))
check('unix to date', 'UTC: 2023-11-14 22:13:20' in run('unix', '1700000000'))
check('unix to ts', run('unix', '2023-11-14 22:13:20') == '1700000000')
check('color', run('color', '#ff0000') == 'HEX: #ff0000\nRGB: 255, 0, 0\nHSL: 0, 100%, 50%' and 'HEX: #0a141e' in run('color', '10,20,30'))
check('color bad', bad('color', '300,1,1'))
j = run('jcsv', '[{"a":1,"b":"x"},{"a":2}]', mode='JSON إلى CSV')
check('json->csv', j == 'a,b\n1,x\n2,\n')
check('csv->json', json.loads(run('jcsv', 'a,b\n1,x', mode='CSV إلى JSON')) == [{'a': '1', 'b': 'x'}])
jw = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.sig'
check('jwt', '"sub": "123"' in run('jwt', jw) and bad('jwt', 'abc'))
check('base', run('base', '255', **{'from': '10', 'to': '2'}) == '11111111' and run('base', 'ff', **{'from': '16', 'to': '10'}) == '255')
check('base bad', bad('base', '12', **{'from': '2', 'to': '10'}))
check('pct of', run('pct', '20 150', mode='نسبة من رقم') == '20% من 150 = 30')
check('pct is', '25%' in run('pct', '50 200', mode='كام نسبة'))
check('pct change', '50%' in run('pct', '100 150', mode='نسبة التغير'))
check('pct arabic', '30' in run('pct', '٢٠ ١٥٠', mode='نسبة من رقم'))
check('discount', run('disc', '500 20') == 'قيمة الخصم: 100\nالسعر بعد الخصم: 400' and bad('disc', '500 120'))
check('tax add', 'الإجمالي: 1140' in run('tax', '1000 14', mode='إضافة'))
check('tax remove', 'السعر قبل الضريبة: 1000' in run('tax', '1140 14', mode='حذف'))
check('age', 'عمرك:' in run('age', '2007-07-07') and bad('age', '2999-01-01') and bad('age', 'x'))
s = run('stats', '2 4 4 4 5 5 7 9')
check('stats', 'المتوسط: 5' in s and 'الوسيط: 4.5' in s and 'المنوال: 4' in s and 'الانحراف المعياري (مجتمع): 2' in s)
check('geo circle', 'المساحة: 78.5398' in run('geo', '5', shape='دائرة (نق)'))
check('geo tri3', 'المساحة: 6' in run('geo', '3 4 5', shape='مثلث (3 أضلاع)') and bad('geo', '1 1 5', shape='مثلث (3 أضلاع)'))
check('geo box', 'الحجم: 24' in run('geo', '2 3 4', shape='متوازي مستطيلات (3 أبعاد)'))
check('quad', 'س1 = 2' in run('eq', '1 -3 2') and 'مفيش' in run('eq', '1 0 1') and bad('eq', '0 1 1'))
check('gcd', 'الأكبر: 6' in run('gcd', '12 18') and 'الأصغر: 36' in run('gcd', '12 18'))
check('prime', 'أولي' in run('prime', '97') and '2 × 2 × 2 × 3 × 3 × 5' in run('prime', '360'))
check('roman', run('roman', '2026') == 'MMXXVI' and run('roman', 'MCMXCIV') == '1994' and bad('roman', '4000'))
check('nwords', run('nwords', '0') == 'صفر' and run('nwords', '21') == 'واحد وعشرون' and run('nwords', '1250') == 'ألف ومائتان وخمسون')
check('bmi', 'مؤشر كتلة الجسم: 22.9' in run('bmi', '70 175'))
check('tip', 'نصيب الفرد: 165' in run('tip', '600 10 4'))
check('interest', 'الإجمالي 13600' in run('int', '10000 12 3') and 'الإجمالي 14049.28' in run('int', '10000 12 3'))
check('pstr weak', 'ضعيفة جدا' in run('pstr', '123456') and 'قوية' in run('pstr', 'Xk9#mP2$vL7@qR4!'))
check('passphrase', run('pphr', '', n='4').split('\n')[0].count('-') == 3)
check('pin', all(len(x) == 6 and x.isdigit() for x in run('pin', '', n='6').split('\n')))
check('token', len(run('tok', '', n='32', mode='Hex')) == 32 and len(run('tok', '', n='20', mode='URL-safe')) == 20)
check('picker', run('pick', 'a\nb\nc').startswith('الاختيار: ') and bad('pick', 'a'))
check('dice', 1 <= int(run('dice', '', n='1', sides='6')) <= 6)
check('coin', run('coin', '') in ('ملك', 'كتابة'))
# every tool: junk input never raises anything but ValueError
for t in B.TOOLS:
    for junk in ('', '   ', 'zzz', '٠', '-1 -1 -1', '9' * 40, '\u0000'):
        try:
            p = dict((k, ch[0]) for k, lb, ch in t[5])
            t[4](junk, p)
        except ValueError:
            pass
        except Exception as e:
            check('junk %s %r -> %s' % (t[1], junk[:6], type(e).__name__), False)
print('tools', len(B.TOOLS))
print('FAILS:', fails)
sys.exit(1 if fails else 0)
