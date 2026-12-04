import subprocess, re, sys, time, xml.etree.ElementTree as ET
def sh(*a): return subprocess.run(['adb','shell',*a],capture_output=True,text=True).stdout
def shot(name):
    time.sleep(2)
    with open(f'shots/{name}.png','wb') as f:
        f.write(subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True).stdout)
    print('shot',name)
def nodes():
    sh('uiautomator','dump','/sdcard/u.xml')
    x=subprocess.run(['adb','exec-out','cat','/sdcard/u.xml'],capture_output=True,text=True).stdout
    try: return list(ET.fromstring(x).iter('node'))
    except Exception: return []
def center(n):
    a=list(map(int,re.findall(r'\d+',n.get('bounds'))));return (a[0]+a[2])//2,(a[1]+a[3])//2
def tap_text(sub,idx=0):
    m=[n for n in nodes() if sub in (n.get('text') or '')+(n.get('content-desc') or '')]
    print('tap',sub,len(m),'matches')
    if len(m)>idx:
        x,y=center(m[idx]);sh('input','tap',str(x),str(y));time.sleep(1.5);return True
    return False
def tap_xy(x,y): sh('input','tap',str(x),str(y));time.sleep(1.2)
def edits():
    return [n for n in nodes() if n.get('class')=='android.widget.EditText']
def type_into(i,text):
    e=edits()
    if len(e)>i:
        x,y=center(e[i]);tap_xy(x,y);sh('input','keyevent','--longpress','67') if False else None;sh('input','text',text);sh('input','keyevent','4');time.sleep(0.8)
    else: print('no edit',i)
def dump(name):
    open(f'shots/{name}.txt','w').write('\n'.join(f"{n.get('class')} | {n.get('text')} | {n.get('content-desc')}" for n in nodes()))
sh('wm','size','720x1280');sh('wm','density','230');time.sleep(5); shot('01_login'); dump('01_login')
# login with no account must fail clearly
type_into(0,'a@b.com'); type_into(1,'secret123'); tap_text('تسجيل الدخول',1) or tap_text('تسجيل الدخول'); shot('02_login_unknown_user')
tap_text('إنشاء حساب جديد'); shot('03_register')
type_into(0,'Ali'); type_into(1,'ali@test.com'); type_into(2,'password123'); tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب'); shot('04_home')
tap_text('المناهج'); shot('05_courses'); dump('05_courses')
tap_text('Python'); shot('06_python_modules'); dump('06_python_modules')
sh('input','swipe','360','1000','360','400');
tap_text('ما البرمجة') or tap_xy(360,500); shot('07_lesson'); dump('07_lesson')
sh('input','swipe','360','1000','360','300','300'); sh('input','swipe','360','1000','360','300','300'); shot('08_lesson_scrolled')
tap_text('جرّب المثال') ; shot('09_editor_from_lesson')
