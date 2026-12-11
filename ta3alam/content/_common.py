# -*- coding: utf-8 -*-
def q(a,b,i,e): return (a,b,i,e)
def mk(title,intro,concept,terms,steps,examples,mistakes,task,starter,solution,quiz,summary,homework,objectives,minutes=25):
    return dict(title=title,minutes=minutes,objectives=objectives,intro=intro,concept=concept,terms=terms,steps=steps,
        examples=examples,mistakes=mistakes,task=task,starter=starter,solution=solution,quiz=quiz,summary=summary,homework=homework)
def load_common(f):
    import importlib.util as u,os
    s=u.spec_from_file_location('cm',os.path.join(os.path.dirname(os.path.abspath(f)),'..','_common.py'));m=u.module_from_spec(s);s.loader.exec_module(m);return m
