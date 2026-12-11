import 'dart:math';
import 'package:flutter/material.dart';
import '../courses/course_repository.dart';
import '../../core/progress.dart';

/// A real exam built from the quiz questions that already exist inside the
/// course lessons. Nothing is invented: every question comes from a lesson.
class CourseExamScreen extends StatefulWidget {
  const CourseExamScreen({super.key, required this.slug, this.questionsPerExam = 20});
  final String slug;
  final int questionsPerExam;

  @override
  State<CourseExamScreen> createState() => _CourseExamScreenState();
}

class _ExamQuestion {
  _ExamQuestion(this.lessonId, this.lessonTitle, this.question, this.choices, this.answer, this.explanation);
  final String lessonId;
  final String lessonTitle;
  final String question;
  final List<String> choices;
  final int answer;
  final String explanation;
}

class _CourseExamScreenState extends State<CourseExamScreen> {
  bool loading = true;
  String? error;
  List<_ExamQuestion> questions = const [];
  final Map<int, int> answers = {};
  bool submitted = false;
  int? savedScore;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final course = await CourseRepository.loadCourse(widget.slug);
      final pool = <_ExamQuestion>[];
      for (final module in (course['modules'] as List)) {
        if (module is! Map) continue;
        for (final lesson in (module['lessons'] as List)) {
          if (lesson is! Map) continue;
          final quiz = lesson['quiz'];
          if (quiz is! List) continue;
          for (final q in quiz) {
            if (q is! Map) continue;
            final choices = (q['choices'] is List) ? (q['choices'] as List).map((e) => '$e').toList() : <String>[];
            final answer = q['answer_index'] is int ? q['answer_index'] as int : -1;
            if (choices.isEmpty || answer < 0 || answer >= choices.length) continue;
            pool.add(_ExamQuestion(
              lesson['id']?.toString() ?? '',
              lesson['title']?.toString() ?? '',
              q['question']?.toString() ?? '',
              choices,
              answer,
              q['explanation']?.toString() ?? '',
            ));
          }
        }
      }
      if (pool.isEmpty) {
        setState(() {
          loading = false;
          error = 'المسار ده مفيهوش أسئلة كفاية لعمل امتحان.';
        });
        return;
      }
      pool.shuffle(Random(DateTime.now().millisecondsSinceEpoch));
      final picked = pool.take(min(widget.questionsPerExam, pool.length)).toList();
      final previous = await Progress.examResults(widget.slug);
      if (!mounted) return;
      setState(() {
        questions = picked;
        loading = false;
        savedScore = previous.isEmpty ? null : previous.first.score;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        loading = false;
        error = 'تعذر تحميل أسئلة الامتحان: $e';
      });
    }
  }

  int get score => questions.asMap().entries.where((e) => answers[e.key] == e.value.answer).length;

  Future<void> _submit() async {
    final s = score;
    await Progress.saveExamResult(widget.slug, s, questions.length);
    // keep the questions answered wrong so revision can target them
    final wrong = <String>[];
    for (final e in questions.asMap().entries) {
      if (answers[e.key] != e.value.answer) wrong.add('${e.value.lessonId}::${e.value.question.hashCode}');
    }
    await Progress.addMistakes(widget.slug, wrong);
    if (!mounted) return;
    setState(() {
      submitted = true;
      savedScore = s;
    });
  }

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          appBar: AppBar(title: Text('امتحان ${CourseRepository.name(widget.slug)}')),
          body: loading
              ? const Center(child: CircularProgressIndicator())
              : error != null
                  ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(error!)))
                  : ListView(padding: const EdgeInsets.all(16), children: [
                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            Text('${questions.length} سؤالًا من دروس المسار',
                                style: const TextStyle(fontWeight: FontWeight.bold)),
                            const SizedBox(height: 6),
                            const Text(
                              'الامتحان من أسئلة الدروس نفسها. لازم تجيب 80% عشان يتحسب ناجح.',
                              style: TextStyle(fontSize: 12.5, color: Colors.white70),
                            ),
                            if (savedScore != null)
                              Padding(
                                padding: const EdgeInsets.only(top: 6),
                                child: Text('آخر نتيجة محفوظة: $savedScore من ${questions.length}',
                                    style: const TextStyle(fontSize: 12.5, color: Colors.white60)),
                              ),
                          ]),
                        ),
                      ),
                      const SizedBox(height: 10),
                      ...questions.asMap().entries.map((entry) {
                        final i = entry.key;
                        final q = entry.value;
                        final picked = answers[i];
                        final right = picked == q.answer;
                        return Card(
                          child: Padding(
                            padding: const EdgeInsets.all(12),
                            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                              Text('${i + 1}. ${q.question}',
                                  style: const TextStyle(fontWeight: FontWeight.bold)),
                              const SizedBox(height: 6),
                              ...q.choices.asMap().entries.map((c) => RadioListTile<int>(
                                    contentPadding: EdgeInsets.zero,
                                    dense: true,
                                    value: c.key,
                                    groupValue: picked,
                                    onChanged: submitted ? null : (v) => setState(() => answers[i] = v!),
                                    title: Text(c.value),
                                  )),
                              if (submitted)
                                Padding(
                                  padding: const EdgeInsets.only(top: 6),
                                  child: Text(
                                    picked == null
                                        ? 'ماجاوبتش. الإجابة الصحيحة: ${q.choices[q.answer]}\n${q.explanation}'
                                        : right
                                            ? 'صح.\n${q.explanation}'
                                            : 'غلط. الإجابة الصحيحة: ${q.choices[q.answer]}\n${q.explanation}',
                                    style: TextStyle(
                                      color: picked == null
                                          ? Colors.white70
                                          : (right ? Colors.greenAccent : Colors.orangeAccent),
                                    ),
                                  ),
                                ),
                              Padding(
                                padding: const EdgeInsets.only(top: 4),
                                child: Text('من درس: ${q.lessonTitle}',
                                    style: const TextStyle(fontSize: 11, color: Colors.white38)),
                              ),
                            ]),
                          ),
                        );
                      }),
                      const SizedBox(height: 10),
                      if (!submitted)
                        FilledButton(
                          onPressed: () => _submit(),
                          child: Text('سلّم الامتحان (جاوبت ${answers.length} من ${questions.length})'),
                        )
                      else ...[
                        Text(
                          'نتيجتك: $score من ${questions.length}'
                          '${score * 100 >= 80 * questions.length ? ' — ناجح' : ' — محتاج تجيب 80%'}',
                          textAlign: TextAlign.center,
                          style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 8),
                        OutlinedButton(
                          onPressed: () {
                            setState(() {
                              answers.clear();
                              submitted = false;
                            });
                            _load();
                          },
                          child: const Text('امتحان جديد بأسئلة تانية'),
                        ),
                      ],
                    ]),
        ),
      );
}
