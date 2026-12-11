import 'package:flutter/material.dart';
import '../courses/course_repository.dart';
import '../../core/progress.dart';

/// Revision list of the exam questions this learner answered wrong, with the
/// right answer and its explanation, so revision is targeted, not random.
class MistakesScreen extends StatefulWidget {
  const MistakesScreen({super.key, required this.slug});
  final String slug;

  @override
  State<MistakesScreen> createState() => _MistakesScreenState();
}

class _MistakeQuestion {
  _MistakeQuestion(this.key, this.lessonTitle, this.question, this.choices, this.answer, this.explanation);
  final String key;
  final String lessonTitle;
  final String question;
  final List<String> choices;
  final int answer;
  final String explanation;
}

class _MistakesScreenState extends State<MistakesScreen> {
  bool loading = true;
  String? error;
  List<_MistakeQuestion> items = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final keys = await Progress.mistakes(widget.slug);
      final course = await CourseRepository.loadCourse(widget.slug);
      final out = <_MistakeQuestion>[];
      for (final module in (course['modules'] as List)) {
        if (module is! Map) continue;
        for (final lesson in (module['lessons'] as List)) {
          if (lesson is! Map) continue;
          final quiz = lesson['quiz'];
          if (quiz is! List) continue;
          for (final q in quiz) {
            if (q is! Map) continue;
            final question = q['question']?.toString() ?? '';
            final key = '${lesson['id']}::${question.hashCode}';
            if (!keys.contains(key)) continue;
            final choices = q['choices'] is List ? (q['choices'] as List).map((e) => '$e').toList() : <String>[];
            final answer = q['answer_index'] is int ? q['answer_index'] as int : -1;
            if (choices.isEmpty || answer < 0 || answer >= choices.length) continue;
            out.add(_MistakeQuestion(key, lesson['title']?.toString() ?? '', question, choices, answer,
                q['explanation']?.toString() ?? ''));
          }
        }
      }
      if (!mounted) return;
      setState(() {
        items = out;
        loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        loading = false;
        error = 'تعذر تحميل الأسئلة: $e';
      });
    }
  }

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          appBar: AppBar(title: Text('مراجعة أخطاء ${CourseRepository.name(widget.slug)}')),
          body: loading
              ? const Center(child: CircularProgressIndicator())
              : error != null
                  ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(error!)))
                  : items.isEmpty
                      ? const Center(
                          child: Padding(
                            padding: EdgeInsets.all(24),
                            child: Text('مفيش أسئلة غلط محفوظة للمسار ده. اعمل امتحان المسار الأول.',
                                textAlign: TextAlign.center),
                          ),
                        )
                      : ListView(padding: const EdgeInsets.all(16), children: [
                          Text('${items.length} سؤال غلطت فيهم — راجعهم قبل الامتحان',
                              style: const TextStyle(fontWeight: FontWeight.bold)),
                          const SizedBox(height: 10),
                          for (final q in items)
                            Card(
                              child: Padding(
                                padding: const EdgeInsets.all(12),
                                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                  Text(q.question, style: const TextStyle(fontWeight: FontWeight.bold)),
                                  const SizedBox(height: 6),
                                  Text('الإجابة الصحيحة: ${q.choices[q.answer]}',
                                      style: const TextStyle(color: Colors.greenAccent)),
                                  if (q.explanation.isNotEmpty)
                                    Padding(
                                      padding: const EdgeInsets.only(top: 6),
                                      child: Text(q.explanation, style: const TextStyle(height: 1.6)),
                                    ),
                                  Padding(
                                    padding: const EdgeInsets.only(top: 4),
                                    child: Text('من درس: ${q.lessonTitle}',
                                        style: const TextStyle(fontSize: 11, color: Colors.white38)),
                                  ),
                                  Align(
                                    alignment: AlignmentDirectional.centerStart,
                                    child: TextButton(
                                      onPressed: () async {
                                        await Progress.clearMistake(widget.slug, q.key);
                                        await _load();
                                      },
                                      child: const Text('فهمتها — شيلها'),
                                    ),
                                  ),
                                ]),
                              ),
                            ),
                        ]),
        ),
      );
}
