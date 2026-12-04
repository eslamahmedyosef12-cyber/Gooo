import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';

// Real content checks, not just "the file parses".
//
// Courses built with content/build_course.py have every example executed and
// its real output stored, so they must pass the strict checks below. Courses
// that are still generated drafts are declared here by slug; the app shows a
// banner on them. When a draft becomes a real course, remove it from this set
// in the same commit.
const draftCourses = {
  'cpp',
  'java',
  'csharp',
  'dart',
  'kotlin',
  'php',
  'sql',
  'go',
  'rust',
};

void main() {
  final dir = Directory('assets/courses');

  test('every course json has real, distinct lessons', () {
    final files = dir
        .listSync()
        .whereType<File>()
        .where((f) => f.path.endsWith('.json') && !f.path.endsWith('catalog.json'))
        .toList();
    expect(files.isNotEmpty, true);

    for (final f in files) {
      final slug = f.uri.pathSegments.last.replaceAll('.json', '');
      final d = jsonDecode(f.readAsStringSync()) as Map<String, dynamic>;
      final modules = d['modules'] as List;
      expect(modules.isNotEmpty, true, reason: '$slug: no modules');

      final titles = <String>{};
      final questions = <String>{};
      final answerSlots = <int>{};
      final exampleCode = <String>{};
      var lessons = 0;

      for (final m in modules) {
        final moduleLessons = m['lessons'] as List;
        expect(moduleLessons.isNotEmpty, true, reason: '$slug: empty module');
        for (final l in moduleLessons) {
          final lm = l as Map<String, dynamic>;
          final title = (lm['title'] as String).trim();
          expect(title.isNotEmpty, true, reason: '$slug: lesson without title');
          expect(titles.add(title), true,
              reason: '$slug: duplicated lesson title "$title"');
          lessons++;

          final draft = draftCourses.contains(slug);
          if (!draft) {
            final ex = lm['explanation'] as Map<String, dynamic>;
            final teaching = [
              ex['simple_intro'] ?? '',
              ex['core_concept'] ?? '',
              (ex['step_by_step'] as List? ?? []).join(' '),
            ].join(' ');
            expect(teaching.trim().length, greaterThan(200),
                reason: '$slug "$title": explanation too thin');
          }

          final examples = lm['worked_examples'] as List;
          expect(examples.isNotEmpty, true, reason: '$slug "$title": no example');
          for (final e in examples) {
            final em = e as Map<String, dynamic>;
            final code = (em['code'] as String).trim();
            expect(code.isNotEmpty, true,
                reason: '$slug "$title": empty example code');
            if (!draft) {
              expect(exampleCode.add(code), true,
                  reason: '$slug "$title": example code repeated elsewhere');
              expect((em['expected_result'] as String? ?? '').trim().isNotEmpty,
                  true,
                  reason: '$slug "$title": example has no stored real output');
            }
          }

          final quiz = lm['quiz'] as List;
          expect(quiz.isNotEmpty, true, reason: '$slug "$title": no quiz');
          for (final q in quiz) {
            final qm = q as Map<String, dynamic>;
            final question = (qm['question'] as String).trim();
            expect(question.isNotEmpty, true,
                reason: '$slug "$title": empty question');
            if (!draft) {
              expect(questions.add(question), true,
                  reason: '$slug "$title": quiz question repeated: "$question"');
            }
            final choices = qm['choices'] as List;
            expect(choices.length, greaterThanOrEqualTo(2),
                reason: '$slug "$title": quiz needs choices');
            final answer = qm['answer_index'] as int;
            expect(answer >= 0 && answer < choices.length, true,
                reason: '$slug "$title": answer index out of range');
            answerSlots.add(answer);
          }
        }
      }
      expect(lessons, greaterThanOrEqualTo(8), reason: '$slug: too few lessons');
      expect(answerSlots.length, greaterThan(1),
          reason: '$slug: correct answer sits in the same slot every time');
    }
  });
}
