import 'package:flutter/material.dart';
import 'course_repository.dart';
import 'lesson_screen.dart';
import 'search_screen.dart';
import '../certificates/certificate_screen.dart';
import '../exams/course_exam_screen.dart';
import '../exams/mistakes_screen.dart';
import '../../core/progress.dart';
import '../../core/last_lesson.dart';
import '../../core/local_accounts.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'offline_card.dart';
import 'glossary_card.dart';
import 'sources_card.dart';

class CoursesScreen extends StatefulWidget {
  const CoursesScreen({super.key});
  @override
  State<CoursesScreen> createState() => _CoursesScreenState();
}

class _CoursesScreenState extends State<CoursesScreen> {
  late Future<List<Map<String, dynamic>>> future;
  String query = '';

  @override
  void initState() {
    super.initState();
    future = CourseRepository.loadCatalog();
  }

  @override
  Widget build(BuildContext context) => Directionality(
    textDirection: TextDirection.rtl,
    child: Scaffold(
      appBar: AppBar(
        title: const Text('المناهج والمسارات'),
        actions: [
          IconButton(
            tooltip: 'ابحث في الدروس',
            icon: const Icon(Icons.search),
            onPressed: () => Navigator.push(context,
                MaterialPageRoute(builder: (_) => const CourseSearchScreen())),
          ),
        ],
      ),
      body: FutureBuilder<List<Map<String, dynamic>>>(
        future: future,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError || !snapshot.hasData) {
            return Center(child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.error_outline, size: 40),
                const SizedBox(height: 8),
                const Text('تعذر تحميل المناهج'),
                Text('${snapshot.error ?? ''}'),
                TextButton(
                  onPressed: () => setState(() => future = CourseRepository.loadCatalog()),
                  child: const Text('إعادة المحاولة'),
                ),
              ],
            ));
          }
          final rows = snapshot.data!.where((course) {
            final text = '${course['name'] ?? ''} ${course['purpose'] ?? ''} ${course['slug'] ?? ''}';
            return text.toLowerCase().contains(query.trim().toLowerCase());
          }).toList()
            ..sort((a, b) {
              int pos(Map<String, dynamic> c) {
                final i = CourseRepository.slugs.indexOf(c['slug']?.toString() ?? '');
                return i < 0 ? 999 : i;
              }
              return pos(a).compareTo(pos(b));
            });

          return Column(children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 14, 16, 8),
              child: TextField(
                onChanged: (value) => setState(() => query = value),
                decoration: InputDecoration(
                  prefixIcon: const Icon(Icons.search),
                  hintText: 'ابحث عن لغة أو مجال...',
                  suffixIcon: query.isEmpty ? null : IconButton(
                    onPressed: () => setState(() { query = ''; }),
                    icon: const Icon(Icons.clear),
                  ),
                ),
              ),
            ),
            Expanded(
              child: rows.isEmpty
                ? const Center(child: Text('مفيش نتائج مطابقة لبحثك.'))
                : ListView.builder(
                    padding: const EdgeInsets.all(16),
                    itemCount: rows.length,
                    itemBuilder: (context, index) {
                      final course = rows[index];
                      final slug = course['slug']?.toString() ?? '';
                      return Card(
                        child: ListTile(
                          leading: CircleAvatar(
                            child: Text(CourseRepository.icon(slug), style: const TextStyle(fontSize: 21)),
                          ),
                          title: Text(course['name']?.toString() ?? CourseRepository.name(slug),
                              style: const TextStyle(fontWeight: FontWeight.bold)),
                          subtitle: Text(
                            '${course['purpose'] ?? 'مسار تعليمي'}\n${course['modules'] ?? 0} وحدات · ${course['lessons'] ?? 0} درسًا',
                          ),
                          isThreeLine: true,
                          trailing: const Icon(Icons.chevron_left),
                          onTap: slug.isEmpty ? null : () => Navigator.push(
                            context,
                            MaterialPageRoute(builder: (_) => CourseDetailScreen(slug: slug)),
                          ),
                        ),
                      );
                    },
                  ),
            ),
          ]);
        },
      ),
    ),
  );
}

class CourseDetailScreen extends StatefulWidget {
  const CourseDetailScreen({super.key, required this.slug});
  final String slug;
  @override
  State<CourseDetailScreen> createState() => _CourseDetailScreenState();
}

class _CourseDetailScreenState extends State<CourseDetailScreen> {
  late Future<Map<String, dynamic>> future;

  @override
  void initState() {
    super.initState();
    future = CourseRepository.loadCourse(widget.slug);
  }

  @override
  Widget build(BuildContext context) => Directionality(
    textDirection: TextDirection.rtl,
    child: Scaffold(
      appBar: AppBar(title: Text(CourseRepository.name(widget.slug))),
      body: FutureBuilder<Map<String, dynamic>>(
        future: future,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError || !snapshot.hasData) {
            return Center(child: Text('تعذر فتح المنهج: ${snapshot.error ?? ''}'));
          }
          final data = snapshot.data!;
          final modules = data['modules'] is List ? data['modules'] as List : const [];
          // كل دروس المسار بالترتيب — بيتسلم للدرس عشان زرار «اللي بعده» يشتغل
          final allLessons = <Map<String, dynamic>>[
            for (final m in modules)
              if (m is Map && m['lessons'] is List)
                for (final l in (m['lessons'] as List))
                  if (l is Map) Map<String, dynamic>.from(l),
          ];
          final moduleCount = modules.length;
          final lessonCount = modules.fold<int>(0, (sum, module) {
            if (module is! Map || module['lessons'] is! List) return sum;
            return sum + (module['lessons'] as List).length;
          });
          final courseMap = data['course_map'] is Map
              ? Map<String, dynamic>.from(data['course_map']) : <String, dynamic>{};
          final article = data['intro_article'] is Map
              ? Map<String, dynamic>.from(data['intro_article'] as Map) : <String, dynamic>{};

          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Container(
                padding: const EdgeInsets.all(18),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(20),
                  gradient: const LinearGradient(
                    colors: [Color(0xFF554BC8), Color(0xFF176B91)],
                  ),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(data['title']?.toString() ?? CourseRepository.name(widget.slug),
                        style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    Text(data['purpose']?.toString() ?? courseMap['purpose']?.toString() ?? 'مسار تعليمي منظم'),
                    const SizedBox(height: 12),
                    Text('$moduleCount وحدات · $lessonCount درسًا'),
                    const SizedBox(height: 8),
                    if (CourseRepository.isDraft(widget.slug))
                      const Text('هذا المسار لسه مسودة تعليمية: الدروس هتتستبدل بمحتوى حقيقي متجرب قريب.',
                          style: TextStyle(fontSize: 12, color: Colors.white70)),
                  ],
                ),
              ),
              if (article.isNotEmpty) ...[
                const SizedBox(height: 18),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('${CourseRepository.name(widget.slug)} دي إيه وبتتستخدم في إيه؟',
                            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                        const SizedBox(height: 10),
                        Text(article['what_it_is']?.toString() ?? '',
                            style: const TextStyle(height: 1.6)),
                        if (article['used_for'] is List && (article['used_for'] as List).isNotEmpty) ...[
                          const SizedBox(height: 12),
                          const Text('بتتستخدم في:', style: TextStyle(fontWeight: FontWeight.bold)),
                          const SizedBox(height: 6),
                          ...(article['used_for'] as List).map(
                            (u) => Padding(
                              padding: const EdgeInsets.only(bottom: 4),
                              child: Text('• $u', style: const TextStyle(height: 1.5)),
                            ),
                          ),
                        ],
                        if ((article['used_by'] ?? '').toString().isNotEmpty) ...[
                          const SizedBox(height: 10),
                          Text('من بيستخدمها: ${article['used_by']}',
                              style: const TextStyle(height: 1.5, color: Colors.white70)),
                        ],
                        if ((article['why_start'] ?? '').toString().isNotEmpty) ...[
                          const SizedBox(height: 10),
                          Text('ليه تبدأ بيها؟ ${article['why_start']}',
                              style: const TextStyle(height: 1.5)),
                        ],
                        if ((article['difficulty'] ?? '').toString().isNotEmpty) ...[
                          const SizedBox(height: 12),
                          Chip(
                            avatar: const Icon(Icons.speed, size: 16),
                            label: Text('مستوى البدء: ${article['difficulty']}'),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ],
              if (data['glossary'] is List && (data['glossary'] as List).isNotEmpty)
                ExpansionTile(
                  title: Text('قاموس كلمات المسار (${(data['glossary'] as List).length} كلمة)',
                      style: const TextStyle(fontWeight: FontWeight.bold)),
                  children: [
                    GlossaryCard(
                      entries: data['glossary'] as List,
                      title: 'كل الكلمات الإنجليزية في المسار',
                      note: data['glossary_note']?.toString(),
                    ),
                  ],
                ),
              if (data['sources'] is List && (data['sources'] as List).isNotEmpty) ...[
                const SizedBox(height: 18),
                SourcesCard(
                  sources: data['sources'] as List,
                  checked: data['sources_checked']?.toString(),
                ),
              ],
              OfflineCard(slug: widget.slug),
              const SizedBox(height: 18),
              const Text('خريطة المنهج',
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
              ...modules.asMap().entries.map((entry) {
                final module = entry.value is Map
                    ? Map<String, dynamic>.from(entry.value as Map)
                    : <String, dynamic>{};
                final lessons = module['lessons'] is List ? module['lessons'] as List : const [];
                return Card(
                  child: ExpansionTile(
                    initiallyExpanded: true,
                    title: Text('الوحدة ${entry.key + 1}: ${module['title'] ?? 'وحدة تعليمية'}'),
                    subtitle: Text('${lessons.length} دروس'),
                    children: [
                      ...lessons.map((rawLesson) {
                      final lesson = rawLesson is Map
                          ? Map<String, dynamic>.from(rawLesson) : <String, dynamic>{};
                      return ListTile(
                        leading: const Icon(Icons.play_circle_outline),
                        title: Text(lesson['title']?.toString() ?? 'درس'),
                        subtitle: Text('${lesson['estimated_minutes'] ?? 25} دقيقة'),
                        onTap: () {
                          // يفتكر آخر درس عشان الرئيسية ترجّعه له بضغطة
                          LastLesson.save(widget.slug, lesson['id']?.toString() ?? '',
                              lesson['title']?.toString() ?? '');
                          Navigator.push(context, MaterialPageRoute(
                            builder: (_) => LessonScreen(
                              courseName: CourseRepository.name(widget.slug),
                              courseSlug: widget.slug,
                              lesson: lesson,
                              lessonList: allLessons,
                              lessonIndex: allLessons.indexWhere((l) =>
                                  l['id']?.toString() == lesson['id']?.toString()),
                            ),
                          ));
                        },
                      );
                      }).toList(),
                      ..._moduleExtras(module),
                    ],
                  ),
                );
              }),
              if (data['capstone_projects'] is List && (data['capstone_projects'] as List).isNotEmpty)
                _CapstoneSection(projects: data['capstone_projects'] as List),
              _CourseExtras(
                slug: widget.slug,
                title: data['title']?.toString() ?? CourseRepository.name(widget.slug),
                lessonIds: [
                  for (final m in modules)
                    if (m is Map && m['lessons'] is List)
                      for (final l in m['lessons'] as List)
                        if (l is Map) l['id']?.toString() ?? '',
                ].where((id) => id.isNotEmpty).toList(),
              ),
            ],
          );
        },
      ),
    ),
  );
}


const Map<String, String> _rubricNames = {
  'correctness': 'الصحة',
  'clarity': 'الوضوح',
  'testing': 'الاختبار',
  'organization': 'التنظيم',
};

/// The module project and its review checkpoint come from the course content;
/// they used to be invisible in the app.
List<Widget> _moduleExtras(Map<String, dynamic> module) {
  final out = <Widget>[];
  final project = module['module_project'] is Map
      ? Map<String, dynamic>.from(module['module_project'] as Map)
      : <String, dynamic>{};
  final check = module['review_checkpoint'] is Map
      ? Map<String, dynamic>.from(module['review_checkpoint'] as Map)
      : <String, dynamic>{};
  if (project.isNotEmpty) {
    final reqs = project['requirements'] is List ? project['requirements'] as List : const [];
    final rubric = project['rubric'] is Map
        ? Map<String, dynamic>.from(project['rubric'] as Map)
        : <String, dynamic>{};
    out.add(Padding(
      padding: const EdgeInsets.fromLTRB(14, 4, 14, 12),
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: const Color(0xFF16203A),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: Colors.white12),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            const Icon(Icons.build_circle_outlined, size: 20),
            const SizedBox(width: 8),
            Expanded(
              child: Text(project['title']?.toString() ?? 'مشروع الوحدة',
                  style: const TextStyle(fontWeight: FontWeight.bold)),
            ),
          ]),
          if ((project['brief'] ?? '').toString().isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(project['brief'].toString(), style: const TextStyle(height: 1.6)),
          ],
          if (reqs.isNotEmpty) ...[
            const SizedBox(height: 8),
            const Text('المطلوب في المشروع:',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
            ...reqs.map((r) => Padding(
                  padding: const EdgeInsets.only(top: 4),
                  child: Text('• $r', style: const TextStyle(height: 1.5)),
                )),
          ],
          if (rubric.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(
              'التقييم: ${rubric.entries.map((e) => '${_rubricNames[e.key] ?? e.key} ${e.value}').join(' · ')}',
              style: const TextStyle(fontSize: 12, color: Colors.white70),
            ),
          ],
        ]),
      ),
    ));
  }
  if (check.isNotEmpty) {
    final q = check['questions'] ?? 5;
    final pass = check['pass_mark_percent'] ?? 80;
    final retry = check['retry_allowed'] == true ? ' · تقدر تعيدها' : '';
    out.add(Padding(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
      child: Row(children: [
        const Icon(Icons.fact_check_outlined, size: 18, color: Colors.white70),
        const SizedBox(width: 8),
        Expanded(
          child: Text('نقطة مراجعة: $q أسئلة · النجاح من $pass%$retry',
              style: const TextStyle(fontSize: 12, color: Colors.white70)),
        ),
      ]),
    ));
  }
  return out;
}

class _CapstoneSection extends StatelessWidget {
  const _CapstoneSection({required this.projects});
  final List projects;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('مشاريع التخرج', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          for (final raw in projects)
            if (raw is Map)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Row(children: [
                      const Icon(Icons.workspace_premium, size: 20, color: Color(0xFFF0C040)),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(raw['title']?.toString() ?? 'مشروع تخرج',
                            style: const TextStyle(fontWeight: FontWeight.bold)),
                      ),
                      if ((raw['level'] ?? '').toString().isNotEmpty)
                        Chip(label: Text(raw['level'].toString(), style: const TextStyle(fontSize: 11))),
                    ]),
                    if ((raw['brief'] ?? '').toString().isNotEmpty) ...[
                      const SizedBox(height: 8),
                      Text(raw['brief'].toString(), style: const TextStyle(height: 1.6)),
                    ],
                    if (raw['features'] is List) ...[
                      const SizedBox(height: 8),
                      ...(raw['features'] as List).map((f) => Padding(
                            padding: const EdgeInsets.only(top: 4),
                            child: Text('• $f', style: const TextStyle(height: 1.5)),
                          )),
                    ],
                  ]),
                ),
              ),
        ]),
      );
}

/// Shows how much of the course is done and unlocks the certificate when the
/// whole course is finished.
class _CourseExtras extends StatefulWidget {
  const _CourseExtras({required this.slug, required this.title, required this.lessonIds});
  final String slug;
  final String title;
  final List<String> lessonIds;

  @override
  State<_CourseExtras> createState() => _CourseExtrasState();
}

class _CourseExtrasState extends State<_CourseExtras> {
  int done = 0;
  bool loaded = false;
  DateTime? certDate;
  String learner = '';
  int mistakes = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final p = await SharedPreferences.getInstance();
    final d = widget.lessonIds.where((id) => p.getBool(Progress.doneKey(id)) ?? false).length;
    final complete = widget.lessonIds.isNotEmpty && d == widget.lessonIds.length;
    final date = await Progress.certificateDateFor(widget.slug, complete: complete);
    final wrong = (await Progress.mistakes(widget.slug)).length;
    String name = '';
    try {
      name = await LocalAccounts.instance.displayName();
    } catch (_) {}
    if (!mounted) return;
    setState(() {
      done = d;
      certDate = date;
      learner = name;
      mistakes = wrong;
      loaded = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (!loaded) return const SizedBox.shrink();
    final total = widget.lessonIds.length;
    final complete = total > 0 && done == total;
    return Padding(
      padding: const EdgeInsets.only(top: 18),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('أنهيت $done من $total درسًا في المسار ده',
                style: const TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            LinearProgressIndicator(value: total == 0 ? 0 : done / total),
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed: () => Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => CourseExamScreen(slug: widget.slug)),
                ),
                icon: const Icon(Icons.quiz_outlined),
                label: const Text('امتحان المسار الشامل'),
              ),
            ),
            if (mistakes > 0)
              SizedBox(
                width: double.infinity,
                child: TextButton.icon(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => MistakesScreen(slug: widget.slug)),
                  ),
                  icon: const Icon(Icons.error_outline),
                  label: Text('راجع أخطاءك ($mistakes سؤال)'),
                ),
              ),
            const SizedBox(height: 8),
            if (complete)
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => CertificateScreen(
                        learner: learner,
                        courseTitle: widget.title,
                        lessons: total,
                        date: certDate ?? DateTime.now(),
                      ),
                    ),
                  ),
                  icon: const Icon(Icons.workspace_premium),
                  label: const Text('استلم شهادة المسار'),
                ),
              )
            else
              Text('لما تخلص الـ$total درسًا كلهم، شهادة المسار بتتفتح هنا.',
                  style: const TextStyle(fontSize: 12, color: Colors.white60)),
            const SizedBox(height: 8),
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton.icon(
                onPressed: _load,
                icon: const Icon(Icons.refresh, size: 18),
                label: const Text('حدّث العدّاد'),
              ),
            ),
          ]),
        ),
      ),
    );
  }
}
