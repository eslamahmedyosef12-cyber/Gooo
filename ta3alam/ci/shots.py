"""Real screenshots of the screens added since v1.0.0.

One invocation per screen:  python3 ta3alam/ci/shots.py <screen>

Each invocation force-stops the app, launches it fresh, walks to the screen,
checks that the expected text is really on screen, and only then writes
shots/<screen>.png (plus a uiautomator dump beside it). A screen that cannot
be reached writes nothing and exits 3, so a missing PNG means "not reached",
never a blank or empty-state picture.
"""
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

OUT = 'shots'
STATE = '/tmp/shots_state.json'
os.makedirs(OUT, exist_ok=True)


def sh(*a, timeout=90):
    try:
        return subprocess.run(['adb', 'shell', *a], capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        print('adb timeout', a, flush=True)
        return ''


def raw(*a, timeout=90):
    try:
        return subprocess.run(['adb', *a], capture_output=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        print('adb raw timeout', a, flush=True)
        return b''


def nodes():
    sh('uiautomator', 'dump', '/sdcard/u.xml')
    x = raw('exec-out', 'cat', '/sdcard/u.xml').decode('utf-8', 'replace')
    try:
        return list(ET.fromstring(x).iter('node'))
    except Exception:
        return []


def label(n):
    return (n.get('text') or '') + (n.get('content-desc') or '')


def texts():
    out = []
    for n in nodes():
        for v in (n.get('text'), n.get('content-desc')):
            if v and v.strip():
                out.append(v)
    return out


def find(sub):
    return [n for n in nodes() if sub in label(n)]


def center(n):
    a = list(map(int, re.findall(r'\d+', n.get('bounds'))))
    return (a[0] + a[2]) // 2, (a[1] + a[3]) // 2


def tap_node(n):
    x, y = center(n)
    sh('input', 'tap', str(x), str(y))
    time.sleep(1.5)


def tap_text(sub, idx=0):
    m = find(sub)
    print('tap', sub, len(m), 'matches', flush=True)
    if len(m) > idx:
        tap_node(m[idx])
        return True
    return False


def down(ms=300):
    sh('input', 'swipe', '360', '1000', '360', '420', str(ms))
    time.sleep(0.7)


def up(ms=300):
    sh('input', 'swipe', '360', '420', '360', '1000', str(ms))
    time.sleep(0.7)


def fast():
    sh('input', 'swipe', '360', '1100', '360', '150', '120')
    time.sleep(0.35)


def tap_fast(sub, tries=40):
    m = find(sub)
    if m:
        tap_node(m[0])
        return True
    for _ in range(tries):
        fast()
        m = find(sub)
        if m:
            tap_node(m[0])
            return True
    print('tap_fast MISS', sub, flush=True)
    return False


def scroll_to(sub, tries=12):
    for _ in range(tries):
        if find(sub):
            return True
        down()
    return False


def tap_any(sub, tries=26):
    m = find(sub)
    if m:
        print('tap+any', sub, len(m), flush=True)
        tap_node(m[0])
        return True
    for i in range(tries):
        (down() if i < tries // 2 else up())
        m = find(sub)
        if m:
            print('tap+any', sub, len(m), flush=True)
            tap_node(m[0])
            return True
    print('tap+any MISS', sub, flush=True)
    return False


def tap_title(title, tries=26):
    if tap_any(title, tries):
        return True
    return tap_any(title[:12], max(tries, 34))


def type_into(i, text):
    e = [n for n in nodes() if n.get('class') == 'android.widget.EditText']
    if len(e) > i:
        tap_node(e[i])
        sh('input', 'keyevent', '123')
        sh('input', 'keyevent', *['67'] * 45)
        sh('input', 'text', text)
        sh('input', 'keyevent', '4')
        time.sleep(0.8)
        return True
    print('no field', i, flush=True)
    return False


def shot(name):
    time.sleep(2.5)
    data = raw('exec-out', 'screencap', '-p')
    if len(data) < 8000:
        print('screencap too small, not saving:', len(data), flush=True)
        return False
    open(f'{OUT}/{name}.png', 'wb').write(data)
    open(f'{OUT}/{name}.txt', 'w').write(
        '\n'.join(f"{n.get('class')} | {n.get('text')} | {n.get('content-desc')}" for n in nodes()))
    print('SHOT', name, len(data), flush=True)
    return True


def fail(msg):
    print('RESULT fail:', msg, flush=True)
    sys.exit(3)


def ok(name):
    print('RESULT ok:', name, flush=True)
    sys.exit(0)


def wake():
    sh('svc', 'power', 'stayon', 'true')
    sh('settings', 'put', 'system', 'screen_off_timeout', '2147483647')
    sh('input', 'keyevent', '224')
    sh('wm', 'dismiss-keyguard')
    time.sleep(1)


def nav_ready():
    return bool(find('تقدمي') or find('تسجيل الدخول') or find('إنشاء حساب جديد'))


def fresh(tries=3):
    wake()
    for pkg in ('com.android.packageinstaller', 'com.google.android.packageinstaller', 'com.android.intentresolver'):
        sh('am', 'force-stop', pkg)
    for i in range(tries):
        sh('am', 'start', '-S', '-W', '-n', 'com.taalam.ta3alam/.MainActivity')
        time.sleep(8)
        if nav_ready():
            print('fresh ok', i, flush=True)
            return True
        for _ in range(3):
            sh('input', 'keyevent', '4')
            time.sleep(1.2)
            if nav_ready():
                print('fresh ok after back', i, flush=True)
                return True
        wake()
    print('fresh FAILED', flush=True)
    return False


def logged_in():
    return bool(find('تقدمي'))


def ensure_account():
    if logged_in():
        return True
    if not nav_ready() and not fresh():
        return False
    if logged_in():
        return True
    creds = None
    if os.path.exists(STATE):
        try:
            creds = json.load(open(STATE))
        except Exception:
            creds = None
    if creds:
        type_into(0, creds[0])
        type_into(1, creds[1])
        tap_text('تسجيل الدخول')
        time.sleep(11)
        if logged_in():
            print('logged in as', creds[0], flush=True)
            return True
        print('login did not reach the app', flush=True)
    if not tap_text('إنشاء حساب جديد'):
        return False
    time.sleep(2)
    email = 'shots%d@ta3alam-test.com' % int(time.time())
    type_into(0, 'Yosef')
    type_into(1, email)
    type_into(2, 'password123')
    tap_text('إنشاء الحساب', 1) or tap_text('إنشاء الحساب')
    time.sleep(11)
    if logged_in():
        json.dump([email, 'password123'], open(STATE, 'w'))
        print('registered', email, flush=True)
        return True
    return False


def open_course(name):
    if not tap_text('المناهج'):
        return False
    time.sleep(2.5)
    if not tap_any(name, 20):
        return False
    time.sleep(3)
    return True


# ---------------------------------------------------------------- screens

def s_setup():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('could not register or log in')
    ok('setup')


def s_settings():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('no account')
    if not tap_text('الإعدادات'):
        fail('settings button not found on home')
    time.sleep(2)
    if not find('لون التطبيق'):
        fail('settings screen did not open')
    tap_text('أكبر')
    time.sleep(1)
    tap_text('سماوي')
    time.sleep(1.5)
    if not (find('حجم الخط') and find('لون التطبيق')):
        fail('settings labels missing')
    if not shot('settings'):
        fail('screencap failed')
    # back to the defaults so the other screenshots look like a normal install
    tap_text('الافتراضي')
    time.sleep(0.8)
    tap_text('بنفسجي')
    time.sleep(1)
    ok('settings')


def s_complete_css():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('no account')
    if not open_course('CSS'):
        fail('could not open the CSS course')
    course = json.load(open('ta3alam/mobile/assets/courses/css.json'))
    titles = [l['title'] for m in course['modules'] for l in m['lessons']]
    print('lessons', len(titles), flush=True)
    missed = []
    for i, t in enumerate(titles):
        for _ in range(5):
            up()
        if not tap_title(t):
            print('miss', i, t, flush=True)
            missed.append(t)
            continue
        time.sleep(2)
        done = tap_fast('علّم الدرس كمكتمل', 45) or tap_any('الدرس مكتمل', 6)
        print('done', i, done, flush=True)
        sh('input', 'keyevent', '4')
        time.sleep(1.3)
    for t in missed:
        for _ in range(5):
            up()
        if not tap_title(t, 40):
            print('miss2', t, flush=True)
            continue
        time.sleep(2)
        done = tap_fast('علّم الدرس كمكتمل', 60) or tap_any('الدرس مكتمل', 6)
        print('done2', t, done, flush=True)
        sh('input', 'keyevent', '4')
        time.sleep(1.3)
    for _ in range(6):
        up()
    tap_any('حدّث العدّاد', 20)
    time.sleep(2)
    counter = [x for x in texts() if 'أنهيت' in (x or '')]
    print('COUNTER', counter, flush=True)
    if not counter:
        fail('counter line not found on the course page')
    if 'أنهيت %d من %d' % (len(titles), len(titles)) not in ' '.join(counter):
        fail('course not complete: %s' % counter)
    ok('complete_css')


def s_weekly_goal():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('no account')
    if not tap_text('تقدمي'):
        fail('progress tab not found')
    time.sleep(3)
    if not scroll_to('هدف الأسبوع', 6):
        fail('weekly goal card not found')
    for _ in range(4):
        up()
    time.sleep(1)
    if not scroll_to('هدف الأسبوع', 6):
        fail('weekly goal card lost while positioning')
    line = [x for x in texts() if 'هدف الأسبوع' in (x or '')]
    print('WEEKLY', line, flush=True)
    if not line or re.search(r'هدف الأسبوع: 0 /', line[0]):
        fail('weekly goal shows an empty state: %s' % line)
    if not shot('weekly_goal'):
        fail('screencap failed')
    ok('weekly_goal')


def s_module_project():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('no account')
    if not open_course('Python'):
        fail('could not open the Python course')
    if not scroll_to('المطلوب في المشروع', 60):
        fail('module project section not found')
    # bring the card toward the middle: one small swipe back, then re-check
    sh('input', 'swipe', '360', '500', '360', '800', '300')
    time.sleep(1)
    if not find('المطلوب في المشروع'):
        down()
        if not find('المطلوب في المشروع'):
            fail('module project brief not visible')
    print('PROJECT', [x for x in texts() if 'المشروع' in (x or '')][:4], flush=True)
    if not shot('module_project'):
        fail('screencap failed')
    ok('module_project')


def s_exam():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('no account')
    if not open_course('CSS'):
        fail('could not open the CSS course')
    if not tap_any('امتحان المسار الشامل', 26):
        fail('exam button not found on the course page')
    time.sleep(4)
    if not find('سؤالًا من دروس المسار'):
        fail('exam screen did not load its questions')
    questions = [x for x in texts() if 'سؤالًا من دروس المسار' in (x or '')]
    print('EXAM', questions, flush=True)
    if not shot('exam'):
        fail('screencap failed')
    ok('exam')


def answer_exam():
    """Tap one choice in every question we can reach, then hand in."""
    tapped = set()
    for _ in range(90):
        radios = [n for n in nodes() if n.get('class') == 'android.widget.RadioButton']
        fresh_ones = [n for n in radios if n.get('bounds') not in tapped]
        if fresh_ones:
            tapped.add(fresh_ones[0].get('bounds'))
            tap_node(fresh_ones[0])
        if find('سلّم الامتحان'):
            break
        down()
    return tap_any('سلّم الامتحان', 12)


def s_mistakes():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('no account')
    if not open_course('CSS'):
        fail('could not open the CSS course')
    if not tap_any('امتحان المسار الشامل', 26):
        fail('exam button not found')
    time.sleep(4)
    if not find('سؤالًا من دروس المسار'):
        fail('exam screen did not load')
    print('answering', flush=True)
    if not answer_exam():
        fail('could not hand in the exam')
    time.sleep(4)
    for _ in range(6):
        if any('نتيجتك' in (x or '') for x in texts()):
            break
        fast()
    result = [x for x in texts() if 'نتيجتك' in (x or '')]
    print('RESULT LINE', result, flush=True)
    if not result:
        fail('no result line after handing in the exam')
    if not shot('exam_result'):
        fail('screencap failed')
    sh('input', 'keyevent', '4')
    time.sleep(2.5)
    tap_any('حدّث العدّاد', 20)
    time.sleep(2)
    if not tap_any('راجع أخطاءك', 26):
        fail('no mistakes button: nothing was answered wrong')
    time.sleep(3)
    head = [x for x in texts() if 'سؤال غلطت فيهم' in (x or '')]
    print('MISTAKES HEAD', head, flush=True)
    if not head:
        fail('mistakes screen did not load its questions')
    if not shot('mistakes'):
        fail('screencap failed')
    ok('mistakes')


def s_certificate():
    if not fresh():
        fail('app did not launch')
    if not ensure_account():
        fail('no account')
    if not open_course('CSS'):
        fail('could not open the CSS course')
    if not tap_any('استلم شهادة المسار', 30):
        fail('certificate button not on the course page (course not complete)')
    time.sleep(3)
    if not find('شهادة إتمام'):
        fail('certificate screen did not open')
    body = [x for x in texts() if x and ('تُمنح' in x or 'لإتمام مسار' in x or 'بتاريخ' in x)]
    print('CERT', body, flush=True)
    if not shot('certificate'):
        fail('screencap failed')
    ok('certificate')


SCREENS = {
    'setup': s_setup,
    'settings': s_settings,
    'complete_css': s_complete_css,
    'weekly_goal': s_weekly_goal,
    'module_project': s_module_project,
    'exam': s_exam,
    'mistakes': s_mistakes,
    'certificate': s_certificate,
}

if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in SCREENS:
        print('usage: shots.py {%s}' % '|'.join(SCREENS), flush=True)
        sys.exit(2)
    SCREENS[sys.argv[1]]()
