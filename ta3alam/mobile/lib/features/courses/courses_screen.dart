import 'package:flutter/material.dart';
import 'course_repository.dart';
import 'lesson_screen.dart';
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
      appBar: AppBar(title: const Text('المناهج والمسارات')),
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
                    children: lessons.map((rawLesson) {
                      final lesson = rawLesson is Map
                          ? Map<String, dynamic>.from(rawLesson) : <String, dynamic>{};
                      return ListTile(
                        leading: const Icon(Icons.play_circle_outline),
                        title: Text(lesson['title']?.toString() ?? 'درس'),
                        subtitle: Text('${lesson['estimated_minutes'] ?? 25} دقيقة'),
                        onTap: () => Navigator.push(context, MaterialPageRoute(
                          builder: (_) => LessonScreen(
                            courseName: CourseRepository.name(widget.slug),
                            courseSlug: widget.slug,
                            lesson: lesson,
                          ),
                        )),
                      );
                    }).toList(),
                  ),
                );
              }),
            ],
          );
        },
      ),
    ),
  );
}
