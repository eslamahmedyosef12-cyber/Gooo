import subprocess, re, sys, time, xml.etree.ElementTree as ET
def sh(*a): return subprocess.run(['adb','shell',*a],capture_output=True,text=True).stdout
def shot(name):
    time.sleep(2)
    open(f'shots/{name}.png','wb').write(subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True).stdout)
    print('shot',name)
def nodes():
    sh('uiautomator','dump','/sdcard/u.xml')
    x=subprocess.run(['adb','exec-out','cat','/sdcard/u.xml'],capture_output=True,text=True).stdout
    try: return list(ET.fromstring(x).iter('node'))
    except Exception: return []
def center(n):
    a=list(map(int,re.findall(r'\d+',n.get('bounds'))));return (a[0]+a[2])//2,(a[1]+a[3])//2
def find(sub):
    return [n for n in nodes() if sub in (n.get('text') or '')+(n.get('content-desc') or '')]
def tap_text(sub,idx=0):
    m=find(sub); print('tap',sub,len(m),'matches')
    if len(m)>idx:
        x,y=center(m[idx]);sh('input','tap',str(x),str(y));time.sleep(1.5);return True
    return False
def scroll_to(sub,tries=8):
    for _ in range(tries):
        if find(sub): return True
        sh('input','swipe','360','1000','360','400','300');time.sleep(0.8)
    return False
def tap_xy(x,y): sh('input','tap',str(x),str(y));time.sleep(1.2)
def dump(name):
    open(f'shots/{name}.txt','w').write('\n'.join(f"{n.get('class')} | {n.get('text')} | {n.get('content-desc')}" for n in nodes()))
def type_into(i,text):
    e=[n for n in nodes() if n.get('class')=='android.widget.EditText']
    if len(e)>i:
        x,y=center(e[i]);tap_xy(x,y);sh('input','text',text);sh('input','keyevent','4');time.sleep(0.8)
def tap_radio(n=0):
    rs=[x for x in nodes() if x.get('class')=='android.widget.RadioButton']
    if len(rs)>n:
        x,y=center(rs[n]);tap_xy(x,y);return True
    return False
def back_until(sub,tries=8):
    for _ in range(tries):
        if find(sub): return True
        sh('input','keyevent','4'); time.sleep(1.2)
    return False
sh('wm','size','720x1280');sh('wm','density','230');time.sleep(5)
tap_text('إنشاء حساب جديد'); type_into(0,'Ali'); type_into(1,'walk%d@ta3alam-test.com'%int(time.time())); type_into(2,'123'); tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب'); time.sleep(3); shot('08a_register_short_password'); dump('08a_register_short_password')
type_into(2,'password123'); tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب'); time.sleep(6); shot('09_after_register'); dump('09_after_register')
tap_text('المناهج'); shot('10_courses_ordered')
scroll_to('Python'); tap_text('Python'); shot('11_python_modules'); dump('11_python_modules')

# ---- per-course offline download (real GitHub fetch, status shown on the card)
scroll_to('الاستخدام بدون إنترنت',5)
shot('11b_offline_before'); dump('11b_offline_before')
tap_text('نزّل نسخة محدثة')
time.sleep(14)
shot('11c_offline_after'); dump('11c_offline_after')
for _ in range(7):
    sh('input','swipe','360','400','360','1000','300'); time.sleep(0.6)
tap_text('ما البرمجة') or tap_xy(360,500); shot('12_lesson_top'); dump('12_lesson_top')
for k in range(1,6):
    sh('input','swipe','360','1000','360','350','300'); time.sleep(1)
    shot(f'13_lesson_scroll{k}')
scroll_to('علّم الدرس',12); tap_text('علّم الدرس'); shot('13z_completed')
scroll_to('تصحيح الإجابات',4)
shot('14_quiz_area')
tap_text('تصحيح الإجابات'); time.sleep(2); shot('14b_quiz_empty'); dump('14b_quiz_empty')
tap_text('إعادة الاختبار'); time.sleep(1.5)
tap_radio(0); time.sleep(1)
tap_text('تصحيح الإجابات'); time.sleep(2); shot('14c_quiz_one_answer'); dump('14c_quiz_one_answer')
# open example in editor
for _ in range(10):
    sh('input','swipe','360','400','360','1000','300')
scroll_to('جرّب المثال'); tap_text('جرّب المثال'); time.sleep(6); shot('15_editor_loaded'); dump('15_editor')
# press the run button in webview (look for text)
if not tap_text('تشغيل'): tap_text('Run')
time.sleep(12); shot('16_editor_after_run'); dump('16_editor_after_run')
# ---- new in 0.6: progress tab, about, notification test, bug hunt, C++ course
back_until('تقدمي')
tap_text('تقدمي'); time.sleep(2); shot('20_progress'); dump('20_progress')
tap_text('عن التطبيق'); time.sleep(2); shot('26_about'); dump('26_about')
sh('input','keyevent','4'); time.sleep(1.5)
scroll_to('جرّب إشعار الآن',5)
tap_text('جرّب إشعار الآن'); time.sleep(2)
tap_text('السماح') or tap_text('Allow') or tap_text('While using the app')
time.sleep(3); shot('21_notif_after_test'); dump('21_notif')
sh('input','keyevent','4'); time.sleep(1)
tap_text('الرئيسية'); time.sleep(1.5)
scroll_to('صيد الأخطاء',3); tap_text('صيد الأخطاء'); time.sleep(2); shot('22_bughunt_list'); dump('22_bughunt_list')
tap_text('نسيان النقطتين'); time.sleep(2); shot('23_bug_open'); dump('23_bug_open')
tap_text('تلميح 1'); time.sleep(1); shot('24_bug_hint')
tap_text('نقص'); time.sleep(1.5); shot('25_bug_answered'); dump('25_bug_answered')
sh('input','keyevent','4'); time.sleep(1); sh('input','keyevent','4'); time.sleep(1)
tap_text('المناهج'); time.sleep(1.5)
if scroll_to('C++',8): tap_text('C++')
time.sleep(2); shot('27_cpp_modules'); dump('27_cpp_modules')
tap_text('بيئة التطوير') or tap_xy(360,520); time.sleep(2); shot('28_cpp_lesson'); dump('28_cpp_lesson')
sh('cmd','notification','list')
open('shots/notifs.txt','w').write(sh('dumpsys','notification','--noredact')[:6000])
open('shots/alarms.txt','w').write(sh('dumpsys','alarm')[:3000])


# ---- JavaScript run inside the offline editor (sandboxed iframe path)
back_until('المناهج')
tap_text('المناهج'); time.sleep(1.5)
if scroll_to('JavaScript',8): tap_text('JavaScript')
time.sleep(2); shot('32_js_modules')
tap_xy(360,520); time.sleep(2)
scroll_to('جرّب المثال',12)
tap_text('جرّب المثال'); time.sleep(6)
tap_text('تشغيل') or tap_text('Run')
time.sleep(10); shot('33_js_editor_run'); dump('33_js_editor_run')
# ---- in-app update: check GitHub releases, download the APK, open the Android installer
sh('appops','set','com.taalam.taalam','REQUEST_INSTALL_PACKAGES','allow')
back_until('تقدمي')
tap_text('تقدمي'); time.sleep(1.5)
tap_text('عن التطبيق'); time.sleep(2)
tap_text('تحقق من التحديث'); time.sleep(10)
shot('29_update_checked'); dump('29_update_checked')
tap_text('نزّل الإصدار المنشور وثبّته')
for i in range(40):
    time.sleep(3)
    if find('تثبيت') or find('Install') or find('Update') or find('تحديث'):
        print('install dialog after', i*3, 's'); break
shot('30_install_dialog'); dump('30_install_dialog')
tap_text('تثبيت') or tap_text('Install') or tap_text('Update') or tap_text('تحديث')
time.sleep(25); shot('31_after_install'); dump('31_after_install')
