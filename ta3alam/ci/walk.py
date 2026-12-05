import subprocess, re, sys, time, xml.etree.ElementTree as ET
def sh(*a):
    try:
        return subprocess.run(['adb','shell',*a],capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired:
        print('adb timeout:', a, flush=True)
        return ''
def shot(name):
    time.sleep(2)
    open(f'shots/{name}.png','wb').write(subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=60).stdout)
    print('shot',name)
def nodes():
    sh('uiautomator','dump','/sdcard/u.xml')
    x=subprocess.run(['adb','exec-out','cat','/sdcard/u.xml'],capture_output=True,text=True,timeout=60).stdout
    try: return list(ET.fromstring(x).iter('node'))
    except Exception: return []
def center(n):
    a=list(map(int,re.findall(r'\d+',n.get('bounds'))));return (a[0]+a[2])//2,(a[1]+a[3])//2
def find(sub):
    return [n for n in nodes() if sub in (n.get('text') or '')+(n.get('content-desc') or '')]
def find_exact(sub):
    return [n for n in nodes() if sub in ((n.get('text') or ''), (n.get('content-desc') or ''))]
def tap_node(n):
    x,y=center(n);sh('input','tap',str(x),str(y));time.sleep(1.5)
def tap_text(sub,idx=0):
    m=find(sub); print('tap',sub,len(m),'matches')
    if len(m)>idx: tap_node(m[idx]);return True
    return False
def down(): sh('input','swipe','360','1000','360','400','300');time.sleep(0.8)
def up(): sh('input','swipe','360','400','360','1000','300');time.sleep(0.8)
def scroll_to(sub,tries=8):
    for _ in range(tries):
        if find(sub): return True
        down()
    return False
def tap_scroll(sub,tries=15):
    for _ in range(tries):
        m=find(sub)
        if m:
            print('tap+down',sub,len(m)); tap_node(m[0]); return True
        down()
    print('tap+down MISS',sub); return False
def tap_up(sub,tries=15):
    for _ in range(tries):
        m=find(sub)
        if m:
            print('tap+up',sub,len(m)); tap_node(m[0]); return True
        up()
    print('tap+up MISS',sub); return False
def tap_any(sub,tries=26):
    m=find(sub)
    if m:
        print('tap+any',sub,len(m)); tap_node(m[0]); return True
    for i in range(tries):
        (down() if i < tries//2 else up())
        m=find(sub)
        if m:
            print('tap+any',sub,len(m)); tap_node(m[0]); return True
    print('tap+any MISS',sub); return False
def allow_notifications(tries=6):
    for _ in range(tries):
        if tap_text('Allow') or tap_text('السماح'):
            return True
        time.sleep(1.5)
    return False
def tap_radio(n=0):
    rs=[x for x in nodes() if x.get('class')=='android.widget.RadioButton']
    if len(rs)>n: tap_node(rs[n]);return True
    print('no radio button', len(rs)); return False
def back_until(sub,tries=8):
    for _ in range(tries):
        if find(sub): return True
        sh('input','keyevent','4'); time.sleep(1.2)
    return False
def tap_xy(x,y): sh('input','tap',str(x),str(y));time.sleep(1.2)
def dump(name):
    open(f'shots/{name}.txt','w').write('\n'.join(f"{n.get('class')} | {n.get('text')} | {n.get('content-desc')}" for n in nodes()))
def type_into(i,text):
    e=[n for n in nodes() if n.get('class')=='android.widget.EditText']
    if len(e)>i:
        tap_node(e[i])
        # clear first: typing appends to whatever is already in the field, which
        # once stored '123password123' and made the login step fail
        sh('input','keyevent','123'); sh('input','keyevent',*['67']*45)
        sh('input','text',text);sh('input','keyevent','4');time.sleep(0.8)

sh('wm','size','720x1280');sh('wm','density','230');time.sleep(5)

# ---- registration, including a deliberately bad password
EMAIL_A='walk%d@ta3alam-test.com'%int(time.time())
tap_text('إنشاء حساب جديد'); type_into(0,'Ali'); type_into(1,EMAIL_A); type_into(2,'123')
tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب'); time.sleep(3); shot('08a_register_short_password'); dump('08a_register_short_password')
type_into(2,'password123'); tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب'); time.sleep(6); shot('09_after_register'); dump('09_after_register')

# ---- courses list -> Python course
tap_text('المناهج'); shot('10_courses_ordered')
tap_scroll('Python',8); shot('11_python_modules'); dump('11_python_modules')

# ---- per-course offline download
scroll_to('نزّل نسخة محدثة',12); shot('11b_offline_before'); dump('11b_offline_before')
tap_text('نزّل نسخة محدثة'); time.sleep(14); shot('11c_offline_after'); dump('11c_offline_after')
for _ in range(8): up()

# ---- open a lesson
tap_scroll('ما البرمجة',15); shot('12_lesson_top'); dump('12_lesson_top')
scroll_to('شرح سطر بسطر',30); shot('12w_walkthrough'); dump('12w_walkthrough')
for _ in range(2): up()
for k in range(1,6):
    down(); shot(f'13_lesson_scroll{k}')
tap_scroll('علّم الدرس',30); shot('13z_completed')

def wake_screen():
    sh('svc','power','stayon','true')
    sh('settings','put','system','screen_off_timeout','2147483647')
    sh('input','keyevent','224')
    sh('wm','dismiss-keyguard')
    time.sleep(1)

def nav_visible():
    return bool(find('تقدمي') or find('تسجيل الدخول') or find('إنشاء حساب جديد'))

def fresh(wait=10):
    wake_screen()
    for _pkg in ('com.android.packageinstaller','com.google.android.packageinstaller','com.android.intentresolver'):
        sh('am','force-stop',_pkg)
    time.sleep(1)
    for attempt in range(3):
        # -S stops the app before starting it, -W waits for the launch, so a
        # pushed screen such as About cannot survive as the foreground route
        sh('am','start','-S','-W','-n','com.taalam.ta3alam/.MainActivity'); time.sleep(wait)
        ok = nav_visible()
        print('fresh', attempt, ok)
        if ok: return True
        for _ in range(3):
            sh('input','keyevent','4'); time.sleep(1.2)
            if nav_visible():
                print('fresh back-nav ok'); return True
        wake_screen()
    return False

def do_logout():
    if tap_text('تسجيل الخروج'):
        time.sleep(4); return True
    tap_xy(690,70); time.sleep(4)
    return bool(find('تسجيل الدخول') or find('إنشاء حساب جديد'))

def go_progress():
    if not nav_visible():
        back_until('تقدمي',4)
    tap_text('تقدمي'); time.sleep(3)

def ensure_app():
    if find('تقدمي') or find('تسجيل الدخول') or find('إنشاء حساب جديد'): return True
    return fresh()

wake_screen()

# ---- two accounts on one device: progress must stay separate
fresh(); time.sleep(1)
tap_text('الرئيسية'); time.sleep(2)
go_progress(); shot('50_progress_userA'); dump('50_progress_userA')
tap_text('الرئيسية'); time.sleep(2)
do_logout(); fresh(); shot('51_after_logout'); dump('51_after_logout')
EMAIL_B='walkb%d@ta3alam-test.com'%int(time.time())
tap_text('إنشاء حساب جديد'); time.sleep(2)
type_into(0,'B'); type_into(1,EMAIL_B); type_into(2,'password123')
tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب'); time.sleep(8); shot('52b_after_register_B'); dump('52b_after_register_B')
go_progress(); shot('52_progress_userB'); dump('52_progress_userB')
tap_text('الرئيسية'); time.sleep(2)
do_logout()
PASS_A='password123'
for attempt in (1,2):
    type_into(0,EMAIL_A); type_into(1,PASS_A); time.sleep(1)
    shot('53a_login_filled'); dump('53a_login_filled')
    tap_text('تسجيل الدخول'); time.sleep(10)
    shot('53b_after_login_A'); dump('53b_after_login_A')
    if find('تقدمي') or find('الرئيسية'): break
    print('login attempt',attempt,'did not reach the app')
go_progress(); shot('53_progress_userA_again'); dump('53_progress_userA_again')
print('ACCOUNTS A=',EMAIL_A,'B=',EMAIL_B)


# ---- quiz: check with nothing answered, then with one answer
tap_up('تصحيح الإجابات',20); shot('14_quiz_area'); dump('14_quiz_area')
tap_text('تصحيح الإجابات'); time.sleep(2); shot('14b_quiz_empty'); dump('14b_quiz_empty')
tap_text('إعادة الاختبار'); time.sleep(1.5)
tap_radio(0); time.sleep(1)
tap_text('تصحيح الإجابات'); time.sleep(2); shot('14c_quiz_one_answer'); dump('14c_quiz_one_answer')

# ---- open the lesson example in the editor
tap_up('جرّب المثال',25); time.sleep(6); shot('15_editor_loaded'); dump('15_editor')
if not tap_text('تشغيل'): tap_text('Run')
time.sleep(12); shot('16_editor_after_run'); dump('16_editor_after_run')

# ---- practice step: the learner writes what they just learned
back_until('اختبر فهمك')
tap_any('افتح المحرر واكتب',22); time.sleep(7); shot('17_practice_editor'); dump('17_practice_editor')
tap_text('شوف الناتج المتوقع'); time.sleep(2); shot('17b_practice_expected'); dump('17b_practice_expected')
back_until('اختبر فهمك')

# ---- progress tab, About, notification test
back_until('تقدمي')
tap_text('تقدمي'); time.sleep(2); shot('20_progress'); dump('20_progress')
scroll_to('جرّب إشعار الآن',10); tap_text('جرّب إشعار الآن'); time.sleep(3)
print('perm granted:', allow_notifications())
time.sleep(5); shot('21_notif_after_test'); dump('21_notif')
open('shots/notifs_after.txt','w').write(sh('dumpsys','notification','--noredact')[:5000])
back_until('تقدمي')
tap_text('عن التطبيق'); time.sleep(2); shot('26_about'); dump('26_about')

# ---- Bug Hunt
sh('input','keyevent','4'); time.sleep(1)
tap_text('الرئيسية'); time.sleep(1.5)
tap_scroll('صيد الأخطاء',5); time.sleep(2); shot('22_bughunt_list'); dump('22_bughunt_list')
tap_scroll('نسيان النقطتين',5); time.sleep(2); shot('23_bug_open'); dump('23_bug_open')
tap_text('تلميح 1'); time.sleep(1); shot('24_bug_hint')
tap_text('نقص'); time.sleep(1.5); shot('25_bug_answered'); dump('25_bug_answered')

# ---- C++ lesson
sh('input','keyevent','4'); time.sleep(1); sh('input','keyevent','4'); time.sleep(1)
tap_text('المناهج'); time.sleep(1.5)
tap_scroll('C++',10); time.sleep(2); shot('27_cpp_modules'); dump('27_cpp_modules')
tap_scroll('بيئة التطوير',15); time.sleep(2); shot('28_cpp_lesson'); dump('28_cpp_lesson')

# ---- JavaScript example inside the offline editor (sandboxed iframe path)
back_until('المناهج')
tap_text('المناهج'); time.sleep(1.5)
tap_scroll('JavaScript',10); time.sleep(2); shot('32_js_modules')
tap_any('أول برنامج',18); time.sleep(3); shot('32b_js_lesson'); dump('32b_js_lesson')
tap_any('جرّب المثال في المحرر',22); time.sleep(7); shot('33_js_editor_loaded'); dump('33_js_editor_loaded')
if not tap_text('تشغيل'): tap_text('Run')
time.sleep(15); shot('33_js_editor_run'); dump('33_js_editor_run')

# ---- in-app update: check GitHub, download the published APK, open the Android installer
sh('appops','set','com.taalam.taalam','REQUEST_INSTALL_PACKAGES','allow')
back_until('تقدمي')
tap_text('تقدمي'); time.sleep(1.5)
tap_text('عن التطبيق'); time.sleep(2)
tap_text('تحقق من التحديث'); time.sleep(10); shot('29_update_checked'); dump('29_update_checked')
tap_text('نزّل الإصدار المنشور وثبّته')
opened=False
for i in range(50):
    time.sleep(3)
    if find_exact('تثبيت') or find_exact('Install'):
        print('install dialog after', i*3, 's'); opened=True; break
shot('30_install_dialog'); dump('30_install_dialog')
if opened:
    tap_text('تثبيت') or tap_text('Install') or tap_text('Update')
time.sleep(30); shot('31_after_install'); dump('31_after_install')
for _pkg in ('com.android.packageinstaller','com.google.android.packageinstaller','com.android.intentresolver'):
    sh('am','force-stop',_pkg)
time.sleep(2)
open('shots/installed_version.txt','w').write(sh('dumpsys','package','com.taalam.taalam').split('versionName')[1][:60] if 'versionName' in sh('dumpsys','package','com.taalam.taalam') else 'no package info')

sh('cmd','notification','list')
open('shots/notifs.txt','w').write(sh('dumpsys','notification','--noredact')[:6000])
open('shots/alarms.txt','w').write(sh('dumpsys','alarm')[:3000])

# ---- v1.0.0: settings, module projects, weekly goal, editor search
wake_screen(); time.sleep(1)
back_until('الرئيسية', 6); tap_text('الرئيسية'); time.sleep(1.5)
if tap_text('الإعدادات'):
    time.sleep(2); shot('60_settings'); dump('60_settings')
    tap_text('أكبر'); time.sleep(2); shot('61_settings_bigger'); dump('61_settings_bigger')
    tap_text('سماوي'); time.sleep(2); shot('62_settings_accent')
    back_until('الرئيسية', 6); time.sleep(1.5); shot('63_home_after_settings')

tap_text('المناهج'); time.sleep(2)
tap_any('Python', 20); time.sleep(3)
scroll_to('مشروع تطبيقي', 30); shot('64_module_project'); dump('64_module_project')
tap_any('مشاريع التخرج', 30); shot('65_capstone'); dump('65_capstone')

back_until('الرئيسية', 8); tap_text('تقدمي'); time.sleep(2.5)
shot('66_progress_weekly'); dump('66_progress_weekly')
up(); up(); time.sleep(1); shot('67_progress_history'); dump('67_progress_history')

tap_text('المحرر'); time.sleep(4)
if tap_text('بحث/استبدال'):
    time.sleep(1.5); shot('68_editor_search'); dump('68_editor_search')

# ---- certificate: finish the whole CSS course, then open its certificate
back_until('الرئيسية', 6); tap_text('المناهج'); time.sleep(2)
tap_any('CSS', 20); time.sleep(3)
try:
    import json as _json
    _c = _json.load(open('ta3alam/mobile/assets/courses/css.json'))
    _titles = [l['title'] for m in _c['modules'] for l in m['lessons']]
except Exception as _e:
    _titles = []; print('no css course json', _e)
print('css lessons', len(_titles))
for _i, _t in enumerate(_titles):
    up(); up(); up()
    if not tap_any(_t, 30):
        print('lesson miss', _i, _t); continue
    time.sleep(2)
    if not (tap_any('علّم الدرس كمكتمل', 26) or tap_any('الدرس مكتمل', 12)):
        print('complete miss', _i, _t)
    time.sleep(0.8)
    sh('input','keyevent','4'); time.sleep(1.2)
up(); up(); up()
tap_any('حدّث العدّاد', 20); time.sleep(2)
shot('69_course_done'); dump('69_course_done')
if tap_any('استلم شهادة المسار', 25):
    time.sleep(2.5); shot('70_certificate'); dump('70_certificate')
else:
    print('certificate button not found')
