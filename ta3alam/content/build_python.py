# -*- coding: utf-8 -*-
"""Merge real lessons into assets/courses/python.json. Runs every example and the
reference solutions; stores the real output as expected_result. Fails on any error."""
import random, json, subprocess, sys, importlib.util, os, glob
here=os.path.dirname(__file__)
path=os.path.join(here,'..','mobile','assets','courses','python.json')
d=json.load(open(path,encoding='utf-8'))
L={}
for f in sorted(glob.glob(os.path.join(here,'py_lessons_*.py'))):
    spec=importlib.util.spec_from_file_location('m',f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);L.update(m.L)
W={}
for f in sorted(glob.glob(os.path.join(here,'py_walk_*.py'))):
    spec=importlib.util.spec_from_file_location('w'+os.path.basename(f),f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);W.update(m.W)
def run(code):
    r=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=10)
    return r.returncode,(r.stdout+r.stderr).strip()
def shuffled(lid,q,ch,a,e):
    rnd=random.Random(lid+q); order=list(range(len(ch))); rnd.shuffle(order)
    return {"question":q,"choices":[ch[i] for i in order],"answer_index":order.index(a),"explanation":e}
bad=0;n=0
for mod in d['modules']:
    for les in mod['lessons']:
        c=L.get(les['id'])
        if not c: continue
        exs=[]
        for idx,(t,code) in enumerate(c['examples']):
            rc,out=run(code)
            if rc!=0: print('EXAMPLE FAILED',les['id'],t,out);bad+=1
            walk=W.get(les['id'],{}).get(idx) or []
            if not walk: print('NO WALKTHROUGH',les['id'],idx,t)
            exs.append({"title":t,"language":"Python","code":code,"walkthrough":[{"line":a,"explain":b} for a,b in walk],"expected_result":"الناتج:\n"+out})
        rc,out=run(c['solution'])
        if rc!=0: print('SOLUTION FAILED',les['id'],out);bad+=1
        les.update({
         "content_status":"reviewed_examples_run",
         "estimated_minutes":c['minutes'],
         "objectives":c['objectives'],
         "prerequisites":[],
         "explanation":{"simple_intro":c['intro'],"core_concept":c['concept'],"step_by_step":c['steps'],"key_terms":[{"term":a,"meaning":b} for a,b in c['terms']]},
         "worked_examples":exs,
         "common_mistakes":[{"mistake":a,"fix":b} for a,b in c['mistakes']],
         "practice":{"tasks":[c['task']],"starter_exercise":c['task']+"\n\nكود البداية:\n"+c['starter'],"solution":c['solution'],"solution_policy":"حاول الأول، وبعدين قارن بالحل."},
         "quiz":[shuffled(les['id'],q,ch,a,e) for q,ch,a,e in c['quiz']],
         "summary":c['summary'],
         "homework":{"task":c['homework'],"deliverables":[]},
        })
        les.pop('teacher_note',None); les.pop('required_sections',None)
        n+=1
print('lessons rewritten',n,'failures',bad)
if bad: sys.exit(1)
json.dump(d,open(path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
