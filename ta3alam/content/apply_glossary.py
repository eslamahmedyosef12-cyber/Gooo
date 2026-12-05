# -*- coding: utf-8 -*-
"""يحط قاموس الكلمات في كل درس وكل مسار.

كل درس بياخد الكلمات الإنجليزية اللي بتظهر فعلاً في كوده وشرحه، مع النطق
والمعنى بالعامية. والمسار بياخد قاموس مجمّع لكل كلماته.

التشغيل: python3 apply_glossary.py [slug]
"""
import json
import os
import re
import sys

import glossary as Gl

here = os.path.dirname(os.path.abspath(__file__))
courses = os.path.join(here, '..', 'mobile', 'assets', 'courses')
TERMS = Gl.GLOSSARY
PATTERNS = {}
for term in TERMS:
    PATTERNS[term] = re.compile(r'(?<![A-Za-z0-9_])' + re.escape(term) + r'(?![A-Za-z0-9_])')


def scan(text):
    found = []
    for term, rx in PATTERNS.items():
        if rx.search(text):
            item = TERMS[term]
            found.append({'term': term, 'read': item['read'], 'meaning': item['meaning']})
    found.sort(key=lambda x: x['term'].lower())
    return found


def add_to_lesson(lesson):
    blob = json.dumps(lesson, ensure_ascii=False)
    entries = scan(blob)
    lesson['glossary'] = entries
    return entries


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for name in sorted(os.listdir(courses)):
        if not name.endswith('.json') or name == 'catalog.json':
            continue
        slug = name[:-5]
        if only and slug != only:
            continue
        path = os.path.join(courses, name)
        data = json.load(open(path, encoding='utf-8'))
        seen = {}
        total = 0
        for module in data.get('modules', []):
            for lesson in module.get('lessons', []):
                for e in add_to_lesson(lesson):
                    seen[e['term']] = e
                    total += 1
        data['glossary'] = [seen[k] for k in sorted(seen, key=lambda x: x.lower())]
        data['glossary_note'] = ('كل كلمة إنجليزية في الدروس مشروحة هنا: النطق بالعربي، '
                                 'والمعنى بالعامية. اضغط على الدرس تشوف كلماته لوحده.')
        json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(slug, 'lessons-glossary-entries', total, 'course-terms', len(data['glossary']))


if __name__ == '__main__':
    main()
