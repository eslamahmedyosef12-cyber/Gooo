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
sh('wm','size','720x1280');sh('wm','density','230');time.sleep(5)
tap_text('إنشاء حساب جديد'); type_into(0,'Ali'); type_into(1,'walk%d@ta3alam-test.com'%int(time.time())); type_into(2,'password123'); tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب'); time.sleep(5); shot('09_after_register')
tap_text('المناهج'); shot('10_courses_ordered')
scroll_to('Python'); tap_text('Python'); shot('11_python_modules'); dump('11_python_modules')
tap_text('ما البرمجة') or tap_xy(360,500); shot('12_lesson_top'); dump('12_lesson_top')
for k in range(1,6):
    sh('input','swipe','360','1000','360','350','300'); time.sleep(1)
    shot(f'13_lesson_scroll{k}')
scroll_to('علّم الدرس',12); tap_text('علّم الدرس'); shot('13z_completed')
scroll_to('تصحيح الإجابات',3)
shot('14_quiz_area')
# open example in editor
for _ in range(10):
    sh('input','swipe','360','400','360','1000','300')
scroll_to('جرّب المثال'); tap_text('جرّب المثال'); time.sleep(6); shot('15_editor_loaded'); dump('15_editor')
# press the run button in webview (look for text)
if not tap_text('تشغيل'): tap_text('Run')
time.sleep(12); shot('16_editor_after_run'); dump('16_editor_after_run')
