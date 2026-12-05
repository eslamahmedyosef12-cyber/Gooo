# -*- coding: utf-8 -*-
"""يحط قسم المصادر (sources) في كل ملف مسار داخل assets/courses.

المصادر نفسها في sources.py، وكل رابط فيها اتقرأ فعلًا.
التشغيل: python3 apply_sources.py
"""
import json
import os

import sources as S

here = os.path.dirname(os.path.abspath(__file__))
courses = os.path.join(here, '..', 'mobile', 'assets', 'courses')

written = []
for name in sorted(os.listdir(courses)):
    if not name.endswith('.json') or name == 'catalog.json':
        continue
    slug = name[:-5]
    items = S.SOURCES.get(slug)
    if not items:
        print('no sources for', slug)
        continue
    path = os.path.join(courses, name)
    data = json.load(open(path, encoding='utf-8'))
    data['sources'] = [dict(item) for item in items]
    data['sources_checked'] = S.CHECKED
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    written.append((slug, len(items)))
print('sources written for', len(written), 'courses:', written)
