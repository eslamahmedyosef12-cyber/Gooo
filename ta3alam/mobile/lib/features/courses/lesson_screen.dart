import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../editor/code_editor_screen.dart';
import '../../core/cloud.dart';
import '../../core/progress.dart';
import '../../core/notes.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'glossary_card.dart';

class LessonScreen extends StatelessWidget {
  const LessonScreen({super.key, required this.courseName, required this.lesson, this.courseSlug = '',
      this.lessonList, this.lessonIndex = 0});
  final String courseName;
  final String courseSlug;
  final Map<String, dynamic> lesson;

  /// كل دروس المسار بالترتيب وموقع الدرس الحالي فيها — عشان زرار
  /// «الدرس اللي بعده» يكمّل من غير ما يحمّل حاجة تانية.
  final List<Map<String, dynamic>>? lessonList;
  final int lessonIndex;

  Map<String, dynamic>? get nextLesson {
    final list = lessonList;
    if (list == null) return null;
    final i = lessonIndex + 1;
    return i < list.length ? list[i] : null;
  }

  List<dynamic> _list(dynamic value) => value is List ? value : const [];
  Map<String, dynamic> _map(dynamic value) =>
      value is Map ? Map<String, dynamic>.from(value) : <String, dynamic>{};

  @override
  Widget build(BuildContext context) {
    final explanation = _map(lesson['explanation']);
    final examples = _list(lesson['worked_examples']);
    final mistakes = _list(lesson['common_mistakes']);
    final quiz = _list(lesson['quiz']);
    final practice = _map(lesson['practice']);
    final homework = _map(lesson['homework']);
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        appBar: AppBar(title: Text(courseName)),
        body: ListView(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 28),
          children: [
            Text(lesson['title']?.toString() ?? 'الدرس',
                style: const TextStyle(fontSize: 25, fontWeight: FontWeight.bold)),
            const SizedBox(height: 6),
            Text('حوالي ${lesson['estimated_minutes'] ?? 25} دقيقة',
                style: const TextStyle(color: Colors.white60)),
            if (!(lesson['content_status']?.toString() ?? '').startsWith('reviewed'))
              Container(
                margin: const EdgeInsets.only(top: 12),
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: const Color(0x33FFA000),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: const Text('تنبيه: محتوى هذا الدرس مسودة عامة لم تتم مراجعتها بعد، وسيتم استبدالها بمحتوى حقيقي. الدروس المراجعة تظهر بدون هذا التنبيه.'),
              ),
            _section('هتتعلم إيه؟', _list(lesson['objectives']).map((x) => _bullet('$x')).toList()),
            if (_list(lesson['prerequisites']).isNotEmpty)
              _section('قبل ما تبدأ', _list(lesson['prerequisites']).map((x) => _bullet('$x')).toList()),
            _section('شرح مبسط', [
              Text(explanation['simple_intro']?.toString() ?? 'سيتم إضافة الشرح التفصيلي لهذا الجزء.'),
              const SizedBox(height: 10),
              Text(explanation['core_concept']?.toString() ?? ''),
            ]),
            if (_list(explanation['key_terms']).isNotEmpty)
              _section('مصطلحات مهمة', _list(explanation['key_terms']).map((item) {
                final term = _map(item);
                return ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(term['term']?.toString() ?? ''),
                  subtitle: Text(term['meaning']?.toString() ?? ''),
                );
              }).toList()),
            if (_list(explanation['step_by_step']).isNotEmpty)
              _section('خطوات التطبيق', _list(explanation['step_by_step']).asMap().entries.map((entry) {
                return ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: CircleAvatar(radius: 14, child: Text('${entry.key + 1}')),
                  title: Text('${entry.value}'),
                );
              }).toList()),
            ...examples.map((item) {
              final example = _map(item);
              final code = example['code']?.toString() ?? '';
              final walk = _list(example['walkthrough']);
              return _section(example['title']?.toString() ?? 'مثال عملي', [
                ...walk.where((w) => w is! Map).map((line) => _bullet('$line')),
                const SizedBox(height: 8),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: const Color(0xFF080D18),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: Colors.white12),
                  ),
                  child: SelectableText(code,
                      textDirection: TextDirection.ltr,
                      style: const TextStyle(fontFamily: 'monospace', fontSize: 13)),
                ),
                if ((example['expected_result'] ?? '').toString().isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text('الناتج المتوقع: ${example['expected_result']}'),
                  ),
                if (walk.where((w) => w is Map).isNotEmpty) ...[
                  const SizedBox(height: 12),
                  Text('شرح سطر بسطر',
                      style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                  ...walk.where((w) => w is Map).map((w) {
                    final m = Map<String, dynamic>.from(w as Map);
                    return Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: const Color(0xFF0B1220),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: SelectableText('${m['line'] ?? ''}',
                              textDirection: TextDirection.ltr,
                              style: const TextStyle(fontFamily: 'monospace', fontSize: 12.5)),
                        ),
                        const SizedBox(height: 4),
                        Text('${m['explain'] ?? ''}'),
                      ]),
                    );
                  }),
                ],
                const SizedBox(height: 8),
                Wrap(spacing: 8, children: [
                  OutlinedButton.icon(
                    onPressed: code.isEmpty ? null : () => Clipboard.setData(ClipboardData(text: code)),
                    icon: const Icon(Icons.copy, size: 17),
                    label: const Text('نسخ الكود'),
                  ),
                  FilledButton.icon(
                    onPressed: code.isEmpty ? null : () {
                      final lang = (example['language'] ?? courseName).toString().toLowerCase();
                      Navigator.push(context, MaterialPageRoute(
                        builder: (_) => CodeEditorScreen(initialCode: code, initialLanguage: lang),
                      ));
                    },
                    icon: const Icon(Icons.play_arrow, size: 18),
                    label: const Text('جرّب المثال في المحرر'),
                  ),
                ]),
              ]);
            }),
            if (mistakes.isNotEmpty)
              _section('أخطاء شائعة', mistakes.map((item) {
                final mistake = _map(item);
                return Card(
                  child: ListTile(
                    leading: const Icon(Icons.warning_amber_rounded, color: Colors.orange),
                    title: Text(mistake['mistake']?.toString() ?? ''),
                    subtitle: Text('التصحيح: ${mistake['fix'] ?? ''}'),
                  ),
                );
              }).toList()),
            Builder(builder: (context) {
              final taskText = _list(practice['tasks']).isNotEmpty
                  ? practice['tasks'].first.toString()
                  : (homework['task']?.toString() ?? '');
              final starterCode = (practice['starter_code'] ?? '').toString();
              final editorLang = courseSlug.isNotEmpty
                  ? courseSlug
                  : courseName.toLowerCase().replaceAll(' ', '');
              return _section('اكتب بنفسك دلوقتي', [
                const Text('المحرر هيفتح والكود الجاهز قدامك، واكتب انت الخطوة اللي اتعلمتها في الدرس ده.'),
                const SizedBox(height: 8),
                if (taskText.isNotEmpty)
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: const Color(0xFF16203A),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: Colors.white12),
                    ),
                    child: Text('المطلوب: $taskText'),
                  ),
                const SizedBox(height: 10),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: () => Navigator.push(context, MaterialPageRoute(
                      builder: (_) => CodeEditorScreen(
                        initialCode: starterCode,
                        initialLanguage: editorLang,
                        task: taskText,
                        expectedResult: _list(examples).isNotEmpty
                            ? (_map(_list(examples).first)['expected_result'] ?? '').toString()
                            : '',
                      ),
                    )),
                    icon: const Icon(Icons.edit_note),
                    label: const Text('افتح المحرر واكتب'),
                  ),
                ),
              ]);
            }),
            if (_list(practice['tasks']).isNotEmpty)
              _section('تدريبات عليك', _list(practice['tasks']).map((x) => _bullet('$x')).toList()),
            if ((practice['starter_exercise'] ?? '').toString().isNotEmpty)
              _section('ابدأ بنفسك', [
                Text(practice['starter_exercise'].toString()),
                if ((practice['solution'] ?? '').toString().isNotEmpty)
                  ExpansionTile(
                    tilePadding: EdgeInsets.zero,
                    title: const Text('شوف الحل (بعد ما تحاول)'),
                    children: [
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: const Color(0xFF080D18),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: SelectableText(practice['solution'].toString(),
                            textDirection: TextDirection.ltr,
                            style: const TextStyle(fontFamily: 'monospace', fontSize: 13)),
                      ),
                    ],
                  ),
              ]),
            if (quiz.isNotEmpty) _section('اختبر فهمك', [
              _QuizBlock(questions: quiz.map((x) => _map(x)).toList()),
            ]),
            if (_list(lesson['glossary']).isNotEmpty)
              GlossaryCard(
                entries: _list(lesson['glossary']),
                note: 'الكلمات الإنجليزية اللي فوق في الدرس ده، بنطقها ومعناها بالعامية.',
              ),
            if (_list(lesson['summary']).isNotEmpty)
              _section('الخلاصة', _list(lesson['summary']).map((x) => _bullet('$x')).toList()),
            if (homework.isNotEmpty)
              _section('واجب تطبيقي', [
                Text(homework['task']?.toString() ?? ''),
                ..._list(homework['deliverables']).map((x) => _bullet('$x')),
              ]),
            if (nextLesson != null) _nextCard(context, nextLesson!),
            const SizedBox(height: 10),
            _LessonNotes(
              lessonId: lesson['id']?.toString() ?? lesson['title']?.toString() ?? 'lesson',
              lessonTitle: lesson['title']?.toString() ?? 'الدرس',
              courseSlug: courseSlug,
            ),
            const SizedBox(height: 22),
            _LessonCompletion(lessonId: lesson['id']?.toString() ?? lesson['title']?.toString() ?? 'lesson'),
          ],
        ),
      ),
    );
  }

  /// كارت «الدرس اللي بعده» — يكمّل المسار من غير رجوع لقائمة الدروس.
  Widget _nextCard(BuildContext context, Map<String, dynamic> next) => Padding(
    padding: const EdgeInsets.only(top: 22),
    child: Card(
      color: const Color(0xFF14304A),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('الدرس اللي بعده', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 4),
          Text(next['title']?.toString() ?? 'الدرس التالي',
              style: const TextStyle(color: Colors.white70, fontSize: 13)),
          const SizedBox(height: 10),
          FilledButton.icon(
            onPressed: () => Navigator.push(context, MaterialPageRoute(
              builder: (_) => LessonScreen(
                courseName: courseName,
                courseSlug: courseSlug,
                lesson: next,
                lessonList: lessonList,
                lessonIndex: lessonIndex + 1,
              ),
            )),
            icon: const Icon(Icons.arrow_back),
            label: const Text('افتح الدرس'),
          ),
        ]),
      ),
    ),
  );

  Widget _section(String title, List<Widget> children) => Padding(
    padding: const EdgeInsets.only(top: 20),
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(title, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.bold)),
      const SizedBox(height: 9),
      ...children,
    ]),
  );

  Widget _bullet(String text) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const Text('•  '),
      Expanded(child: Text(text)),
    ]),
  );
}

class _QuizBlock extends StatefulWidget {
  const _QuizBlock({required this.questions});
  final List<Map<String, dynamic>> questions;
  @override
  State<_QuizBlock> createState() => _QuizBlockState();
}

class _QuizBlockState extends State<_QuizBlock> {
  final Map<int, int> answers = {};
  bool submitted = false;

  int _correctOf(Map<String, dynamic> q) => q['answer_index'] is int ? q['answer_index'] as int : -1;

  int get _score => widget.questions.asMap().entries.where((entry) {
        final picked = answers[entry.key];
        return picked != null && picked == _correctOf(entry.value);
      }).length;

  void _toggleSubmitted() {
    setState(() {
      if (submitted) {
        answers.clear();
        submitted = false;
      } else {
        submitted = true;
        if (_score == widget.questions.length && widget.questions.isNotEmpty) {
          Progress.recordActivity();
        }
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final total = widget.questions.length;
    final answered = answers.length;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      ...widget.questions.asMap().entries.map((entry) {
        final index = entry.key;
        final q = entry.value;
        final choices = q['choices'] is List ? (q['choices'] as List) : const [];
        final correct = _correctOf(q);
        final picked = answers[index];
        final isRight = picked != null && picked == correct;
        final correctText = correct >= 0 && correct < choices.length ? '${choices[correct]}' : 'غير محددة';
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('${index + 1}. ${q['question'] ?? 'سؤال'}',
                  style: const TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              ...choices.asMap().entries.map((choice) => RadioListTile<int>(
                contentPadding: EdgeInsets.zero,
                dense: true,
                value: choice.key,
                groupValue: picked,
                onChanged: submitted ? null : (value) => setState(() => answers[index] = value!),
                title: Text('${choice.value}'),
              )),
              if (submitted)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(
                    picked == null
                        ? 'لم تجب على السؤال ده.\nالإجابة الصحيحة: $correctText\n${q['explanation'] ?? ''}'
                        : (isRight
                            ? 'إجابة صحيحة.\n${q['explanation'] ?? ''}'
                            : 'إجابة غلط. الإجابة الصحيحة: $correctText\n${q['explanation'] ?? ''}'),
                    style: TextStyle(color: picked == null
                        ? Colors.white70
                        : (isRight ? Colors.greenAccent : Colors.orangeAccent)),
                  ),
                ),
            ]),
          ),
        );
      }),
      const SizedBox(height: 8),
      FilledButton(
        onPressed: _toggleSubmitted,
        child: Text(submitted ? 'إعادة الاختبار' : 'تصحيح الإجابات'),
      ),
      if (!submitted && answered < total)
        Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Text('جاوبت $answered من $total. تقدر تصحح في أي وقت، والأسئلة اللي مش هتجاوبها بتتحسب غلط.',
              style: const TextStyle(fontSize: 12, color: Colors.white60)),
        ),
      if (submitted)
        Padding(
          padding: const EdgeInsets.all(12),
          child: Text(
            answered < total
                ? 'نتيجتك: $_score من $total · أسئلة من غير إجابة: ${total - answered}'
                : 'نتيجتك: $_score من $total',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
          ),
        ),
    ]);
  }
}

class _LessonCompletion extends StatefulWidget {
  const _LessonCompletion({required this.lessonId});
  final String lessonId;

  @override
  State<_LessonCompletion> createState() => _LessonCompletionState();
}

class _LessonCompletionState extends State<_LessonCompletion> {
  bool completed = false;
  bool loaded = false;

  String get storageKey => Progress.doneKey(widget.lessonId);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      completed = prefs.getBool(storageKey) ?? false;
      loaded = true;
    });
  }

  Future<void> _toggle() async {
    final next = !completed;
    // one call keeps the flag, the completion date and the streak together
    await Progress.setDone(widget.lessonId, next);
    Cloud.instance.pushLocal();
    if (!mounted) return;
    setState(() => completed = next);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(next ? 'تم حفظ إنجاز الدرس على جهازك.' : 'تم إلغاء علامة الإنجاز.')),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (!loaded) return const Center(child: CircularProgressIndicator());
    return FilledButton.icon(
      onPressed: _toggle,
      icon: Icon(completed ? Icons.check_circle : Icons.task_alt),
      label: Text(completed ? 'الدرس مكتمل — اضغط لإلغاء التحديد' : 'علّم الدرس كمكتمل'),
      style: FilledButton.styleFrom(
        backgroundColor: completed ? Colors.green.shade700 : null,
        padding: const EdgeInsets.symmetric(vertical: 14),
      ),
    );
  }
}

/// ملاحظات المتعلم على الدرس: بتتحفظ على الجهاز لكل حساب لوحده،
/// وبتفضل موجودة لما يرجع للدرس تاني.
class _LessonNotes extends StatefulWidget {
  const _LessonNotes({required this.lessonId, required this.lessonTitle, this.courseSlug = ''});
  final String lessonId;
  final String lessonTitle;
  final String courseSlug;

  @override
  State<_LessonNotes> createState() => _LessonNotesState();
}

class _LessonNotesState extends State<_LessonNotes> {
  final _controller = TextEditingController();
  bool _loaded = false;
  bool _saving = false;
  bool _saved = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final text = await LessonNotes.read(widget.lessonId);
    if (!mounted) return;
    setState(() {
      _controller.text = text;
      _loaded = true;
    });
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    await LessonNotes.write(widget.lessonId, _controller.text,
        title: widget.lessonTitle, courseSlug: widget.courseSlug);
    if (!mounted) return;
    setState(() {
      _saving = false;
      _saved = true;
    });
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('ملاحظاتك اتحفظت على الجهاز.')),
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_loaded) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 20),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        const Text('ملاحظاتي على الدرس',
            style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold)),
        const SizedBox(height: 6),
        const Text('اكتب اللي فهمته بكلامك أو الحاجة اللي عايز ترجع لها بعدين — بتتحفظ على جهازك مع حسابك.',
            style: TextStyle(color: Colors.white60, fontSize: 12.5, height: 1.6)),
        const SizedBox(height: 10),
        TextField(
          controller: _controller,
          minLines: 3,
          maxLines: 8,
          textDirection: TextDirection.rtl,
          onChanged: (_) {
            if (_saved) setState(() => _saved = false);
          },
          decoration: InputDecoration(
            hintText: 'مثال: الـ for loop بتتكرر بعدد معروف، والـ while بتفضل تلف طول ما الشرط صح.',
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
          ),
        ),
        const SizedBox(height: 8),
        Row(children: [
          FilledButton.icon(
            onPressed: _saving ? null : _save,
            icon: Icon(_saved ? Icons.check_circle : Icons.save_outlined),
            label: Text(_saving ? 'بيتحفظ…' : (_saved ? 'اتحفظت' : 'احفظ الملاحظات')),
          ),
        ]),
      ]),
    );
  }
}
