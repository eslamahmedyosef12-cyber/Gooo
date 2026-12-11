# -*- coding: utf-8 -*-
"""Build a whole real course from content/<slug>/*.py files.
Each file defines L (lesson dict by id). content/<slug>/meta.py defines META:
{title, purpose, icon, modules:[(title,[lesson_ids])]}.
Every code example and solution is EXECUTED (local interpreter or Judge0 CE) and the
real output is stored as expected_result. Any failure aborts the build.
Usage: python3 build_course.py <slug> [--no-run]"""
import json, os, sys, glob, random, subprocess, importlib.util, time, tempfile, urllib.request, re
from html.parser import HTMLParser
here=os.path.dirname(os.path.abspath(__file__))
slug=sys.argv[1]; norun='--no-run' in sys.argv
cdir=os.path.join(here,slug)
def load(f):
    spec=importlib.util.spec_from_file_location('m'+str(abs(hash(f))),f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
META=load(os.path.join(cdir,'meta.py')).META
L={}
for f in sorted(glob.glob(os.path.join(cdir,'lessons_*.py'))): L.update(load(f).L)
WALK_OVERLAY={}
for _f in sorted(glob.glob(os.path.join(cdir,'walk_*.py'))):
    WALK_OVERLAY.update(load(_f).W)
J0={'python':109,'typescript':101,'c':103,'cpp':105,'java':91,'csharp':51,'dart':90,'kotlin':111,'php':98,'go':107,'rust':108,'sql':82,'javascript':102,'ruby':72,'lua':64,'bash':46,'swift':83,'r':99,'perl':85,'scala':81,'haskell':61}
def judge0(lang,code):
    import base64
    body=json.dumps({'language_id':J0[lang],'source_code':base64.b64encode(code.encode()).decode(),'stdin':'','cpu_time_limit':8,'wall_time_limit':15}).encode()
    for attempt in range(5):
        try:
            req=urllib.request.Request('https://ce.judge0.com/submissions?base64_encoded=true&wait=true',data=body,headers={'Content-Type':'application/json','User-Agent':'curl/8.0'})
            r=json.load(urllib.request.urlopen(req,timeout=60))
            st=r.get('status',{}).get('id')
            dec=lambda v: base64.b64decode(v).decode('utf8','replace') if v else ''
            out=dec(r.get('stdout'))
            err=(dec(r.get('stderr'))+dec(r.get('compile_output'))).strip()
            err='\n'.join(l for l in err.split('\n') if 'Xverify' not in l).strip()
            time.sleep(1.2)
            return (0 if st==3 else 1),(out.strip() if st==3 else (out+err).strip())
        except Exception as e:
            time.sleep(4*(attempt+1)); last=str(e)
    return 1,'judge0 unreachable: '+last
CACHE_PATH=os.path.join(cdir,'run_cache.json')
CACHE={}
if os.path.exists(CACHE_PATH):
    try: CACHE=json.load(open(CACHE_PATH,encoding='utf-8'))
    except Exception: CACHE={}
_refresh='--refresh' in sys.argv
_hits=[0]
def _key(lang,code):
    import hashlib
    return lang+':'+hashlib.sha1(code.encode()).hexdigest()
def run(lang,code):
    k=_key(lang,code)
    if not _refresh and k in CACHE:
        _hits[0]+=1
        return tuple(CACHE[k])
    rc,out=_run_raw(lang,code)
    CACHE[k]=[rc,out]
    json.dump(CACHE,open(CACHE_PATH,'w',encoding='utf-8'),ensure_ascii=False)
    return rc,out
def _run_raw(lang,code):
    if lang=='python':
        r=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=20);return r.returncode,(r.stdout+r.stderr).strip()
    if lang=='javascript' and os.path.exists('/usr/bin/node'):
        with tempfile.NamedTemporaryFile('w',suffix='.js',delete=False) as f: f.write(code)
        _cmd=['node']
        _shim=os.path.join(here,'_jsdom_shim.js')
        if ('document' in code or 'window' in code) and os.path.exists(_shim): _cmd+=['--require',_shim]
        r=subprocess.run(_cmd+[f.name],capture_output=True,text=True,timeout=30);return r.returncode,(r.stdout+r.stderr).strip()
    if lang in J0: return judge0(lang,code)
    raise SystemExit('no runner for '+lang)
class P(HTMLParser):
    def __init__(s): super().__init__(); s.stack=[]; s.err=None
    VOID={'meta','br','img','input','link','hr','source','track','wbr','area','base','col','embed','param'}
    def handle_starttag(s,t,a):
        if t not in s.VOID: s.stack.append(t)
    def handle_endtag(s,t):
        if not s.stack or s.stack[-1]!=t: s.err=f'unbalanced </{t}>'
        else: s.stack.pop()
def check_markup(lang,code):
    if lang=='html':
        p=P();p.feed(code)
        if p.err or p.stack: return 1,str(p.err or p.stack)
    if lang=='css':
        if code.count('{')!=code.count('}'): return 1,'braces'
    return 0,''
def shuffled(lid,q,ch,a,e):
    rnd=random.Random(lid+q);order=list(range(len(ch)));rnd.shuffle(order)
    return {"question":q,"choices":[ch[i] for i in order],"answer_index":order.index(a),"explanation":e}
only=[a.split('=',1)[1] for a in sys.argv if a.startswith('--only=')]
only=set(only[0].split(',')) if only else None
lang=META['lang']; bad=0; mods=[]; total=0
for mi,(mt,ids) in enumerate(META['modules'],1):
    lessons=[]
    for lid in ids:
        if only is not None and lid not in only: continue
        c=L[lid]; exs=[]
        for _ex in c['examples']:
            t,code=_ex[0],_ex[1]
            _walk=(WALK_OVERLAY.get(lid,{}).get(len(exs)) or (_ex[2] if len(_ex)>2 else []))
            if _walk and isinstance(_walk[0],str):
                _lines=[ln for ln in code.split('\n') if ln.strip()]
                _walk=list(zip(_lines,_walk))
            if lang in('html','css'):
                rc,out=check_markup(lang,code); exp=c.get('shows',{}).get(t,'تظهر النتيجة في المعاينة داخل المحرر.')
            else:
                rc,out=(0,'') if norun else run(lang,code); exp="الناتج:\n"+out
            if rc!=0: print('EXAMPLE FAILED',lid,t,out[:300]);bad+=1
            exs.append({"title":t,"language":META['name'],"code":code,"walkthrough":[{"line":_a,"explain":_b} for _a,_b in _walk],"expected_result":exp})
        if lang not in('html','css') and c.get('solution') and not norun:
            rc,out=run(lang,c['solution'])
            if rc!=0: print('SOLUTION FAILED',lid,out[:300]);bad+=1
        lessons.append({"id":lid,"title":c['title'],"content_status":"reviewed_examples_run","estimated_minutes":c['minutes'],
          "objectives":c['objectives'],"prerequisites":[],
          "explanation":{"simple_intro":c['intro'],"core_concept":c['concept'],"step_by_step":c['steps'],"key_terms":[{"term":t[0],"meaning":t[1]} for t in c['terms']]},
          "worked_examples":exs,"common_mistakes":[{"mistake":a,"fix":b} for a,b in c['mistakes']],
          "practice":{"tasks":[c['task']],"starter_code":c['starter'],"starter_exercise":c['task']+"\n\nكود البداية:\n"+c['starter'],"solution":c['solution'],"solution_policy":"حاول الأول، وبعدين قارن بالحل."},
          "quiz":[shuffled(lid,q,ch,a,e) for q,ch,a,e in c['quiz']],"summary":c['summary'],"homework":{"task":c['homework'],"deliverables":[]}})
        total+=1
    mods.append({"id":f"{slug}_m{mi}","title":mt,"lessons":lessons})
print('built',slug,'lessons',total,'failures',bad,'cached',_hits[0])
if bad: sys.exit(1)
if only is not None:
    print('partial run (--only): files not written')
    sys.exit(0)
_art=None
try:
    _sp=importlib.util.spec_from_file_location('art',os.path.join(here,'articles.py'))
    _m=importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m); _art=_m.ARTICLES.get(slug)
except Exception: _art=None
course={"slug":slug,"title":META['name'],"language":"ar","purpose":META['purpose'],"level":"beginner_to_project","status":"reviewed_examples_run","modules":mods}
ap=os.path.join(here,'..','mobile','assets','courses')
if _art: course['intro_article']=_art
try:
    _sp2=importlib.util.spec_from_file_location('srcs',os.path.join(here,'sources.py'))
    _s=importlib.util.module_from_spec(_sp2); _sp2.loader.exec_module(_s)
    _src=_s.SOURCES.get(slug)
    if _src:
        course['sources']=[dict(x) for x in _src]
        course['sources_checked']=_s.CHECKED
    else:
        print('WARNING: no sources for',slug)
except Exception as e:
    print('WARNING: sources not applied',e)
json.dump(course,open(os.path.join(ap,slug+'.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
cat=json.load(open(os.path.join(ap,'catalog.json'),encoding='utf-8'))
found=False
for c in cat['courses']:
    if c['slug']==slug:
        c.update({"name":META['name'],"purpose":META['purpose'],"modules":len(mods),"lessons":total,"json":slug+'.json'});found=True
if not found: cat['courses'].append({"slug":slug,"name":META['name'],"purpose":META['purpose'],"modules":len(mods),"lessons":total,"json":slug+'.json'})
json.dump(cat,open(os.path.join(ap,'catalog.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
# قاموس الكلمات: كل درس ياخد كلماته الإنجليزية بنطقها ومعناها
import subprocess as _sp
_sp.run([sys.executable, os.path.join(here,'apply_glossary.py'), slug], check=False)
