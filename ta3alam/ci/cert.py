import subprocess, re, time, json, os, xml.etree.ElementTree as ET
os.makedirs('shots', exist_ok=True)
def sh(*a):
    try:
        return subprocess.run(['adb','shell',*a],capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired:
        return ''
def shot(n):
    time.sleep(1.5)
    open(f'shots/{n}.png','wb').write(subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=60).stdout)
    print('shot',n,flush=True)
def nodes():
    sh('uiautomator','dump','/sdcard/u.xml')
    x=subprocess.run(['adb','exec-out','cat','/sdcard/u.xml'],capture_output=True,text=True,timeout=60).stdout
    try: return list(ET.fromstring(x).iter('node'))
    except Exception: return []
def center(n):
    a=list(map(int,re.findall(r'\d+',n.get('bounds'))));return (a[0]+a[2])//2,(a[1]+a[3])//2
def find(sub): return [n for n in nodes() if sub in (n.get('text') or '')+(n.get('content-desc') or '')]
def tap_node(n):
    x,y=center(n);sh('input','tap',str(x),str(y));time.sleep(1.2)
def tap_text(sub,idx=0):
    m=find(sub); print('tap',sub,len(m),flush=True)
    if len(m)>idx: tap_node(m[idx]);return True
    return False
def swipe_fast(): sh('input','swipe','360','1100','360','150','120');time.sleep(0.35)
def up(): sh('input','swipe','360','400','360','1000','200');time.sleep(0.4)
def tap_title(t,tries=26):
    if tap_any(t,tries): return True
    short=t[:12]
    return tap_any(short,max(tries,34))
def tap_any(sub,tries=25,scroller=None):
    m=find(sub)
    if m: tap_node(m[0]);return True
    for _ in range(tries):
        (scroller or swipe_fast)()
        m=find(sub)
        if m: tap_node(m[0]);return True
    print('MISS',sub,flush=True); return False
def type_into(i,text):
    e=[n for n in nodes() if n.get('class')=='android.widget.EditText']
    if len(e)>i:
        tap_node(e[i]);sh('input','keyevent','123');sh('input','keyevent',*['67']*45)
        sh('input','text',text);sh('input','keyevent','4');time.sleep(0.6)
def fresh():
    for pkg in ['com.google.android.packageinstaller','com.android.packageinstaller','com.android.intentresolver']:
        sh('am','force-stop',pkg)
    sh('am','start','-S','-W','-n','com.taalam.taalam/.MainActivity');time.sleep(6)

sh('wm','size','720x1280');sh('wm','density','230');sh('svc','power','stayon','true');time.sleep(3)
sh('input','keyevent','224')
fresh()
EMAIL='cert%d@ta3alam-test.com'%int(time.time())
print('account',EMAIL,flush=True)
if tap_text('إنشاء حساب جديد'):
    type_into(0,'Cert'); type_into(1,EMAIL); type_into(2,'password123')
    tap_text('إنشاء الحساب',1) or tap_text('إنشاء الحساب')
    time.sleep(8)
shot('01_after_register')
tap_text('المناهج'); time.sleep(2)
tap_any('CSS',20); time.sleep(3)
course=json.load(open('ta3alam/mobile/assets/courses/css.json'))
titles=[l['title'] for m in course['modules'] for l in m['lessons']]
print('lessons',len(titles),flush=True)
missed=[]
for i,t in enumerate(titles):
    for _ in range(4): up()
    if not tap_title(t): print('miss',i,t,flush=True); missed.append(t); continue
    time.sleep(1.8)
    ok = tap_any('علّم الدرس كمكتمل',20) or tap_any('الدرس مكتمل',6)
    print('done',i,ok,flush=True)
    sh('input','keyevent','4'); time.sleep(1.2)
# second pass over the lessons that were not found the first time
for t in missed:
    for _ in range(4): up()
    if not tap_title(t,40): print('miss2',t,flush=True); continue
    time.sleep(1.8)
    ok = tap_any('علّم الدرس كمكتمل',24) or tap_any('الدرس مكتمل',6)
    print('done2',t,ok,flush=True)
    sh('input','keyevent','4'); time.sleep(1.2)
for _ in range(6): up()
tap_any('حدّث العدّاد',20); time.sleep(2)
shot('02_course_done')
if tap_any('استلم شهادة المسار',22):
    time.sleep(2.5); shot('03_certificate')
else:
    print('no certificate button',flush=True)
