# -*- coding: utf-8 -*-
"""Write the per-language intro article into every course json."""
import json, os, glob, importlib.util
here=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location('art',os.path.join(here,'articles.py'))
A=importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
ap=os.path.join(here,'..','mobile','assets','courses')
for f in sorted(glob.glob(os.path.join(ap,'*.json'))):
    slug=os.path.basename(f)[:-5]
    if slug=='catalog': continue
    d=json.load(open(f,encoding='utf-8'))
    art=A.ARTICLES.get(slug)
    if not art:
        print('NO ARTICLE',slug); continue
    d['intro_article']=art
    json.dump(d,open(f,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('article ->',slug)
