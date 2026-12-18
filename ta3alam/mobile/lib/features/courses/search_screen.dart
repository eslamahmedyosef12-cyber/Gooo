import 'package:flutter/material.dart';

import '../../core/progress.dart';
import 'course_repository.dart';
import 'lesson_screen.dart';

/// بحث في كل دروس المسارات: بتحمّل ملفات المسارات مرة واحدة (الكاش في
/// CourseRepository) وتبني فهرس للعناوين والأهداف، وبعدها الفلترة فورية.
class CourseSearchScreen extends StatefulWidget {
  const CourseSearchScreen({super.key});

  @override
  State<CourseSearchScreen> createState() => _CourseSearchScreenState();
}

class _LessonHit {
  _LessonHit(this.slug, this.courseTitle, this.moduleTitle, this.lesson, this.index, this.list);
  final String slug;
  final String courseTitle;
  final String moduleTitle;
  final Map<String, dynamic> lesson;
  final int index;
  final List<Map<String, dynamic>> list;
}

class _CourseSearchScreenState extends State<CourseSearchScreen> {
  final _controller = TextEditingController();
  final List<_LessonHit> _all = <_LessonHit>[];
  bool _loading = true;
  String _query = '';
  Set<String> _done = <String>{};

  @override
  void initState() {
    super.initState();
    _build();
  }

  Future<void> _build() async {
    final hits = <_LessonHit>[];
    for (final slug in CourseRepository.slugs) {
      try {
        final course = await CourseRepository.loadCourse(slug);
        final list = <Map<String, dynamic>>[
          for (final m in (course['modules'] as List? ?? const []))
            if (m is Map && m['lessons'] is List)
              for (final l in (m['lessons'] as List))
                if (l is Map) Map<String, dynamic>.from(l),
        ];
        var i = 0;
        for (final m in (course['modules'] as List? ?? const [])) {
          if (m is! Map || m['lessons'] is! List) continue;
          final moduleTitle = m['title']?.toString() ?? '';
          for (final l in (m['lessons'] as List)) {
            if (l is! Map) continue;
            final lesson = Map<String, dynamic>.from(l);
            hits.add(_LessonHit(slug, course['title']?.toString() ?? CourseRepository.name(slug),
                moduleTitle, lesson, i, list));
            i++;
          }
        }
      } catch (_) {
        // مسار مش موجود أو تلف — بنكمل الباقي بدل ما الشاشة تفشل
      }
    }
    Set<String> done = <String>{};
    try {
      final p = await Progress.load();
      // أسماء الدروس المكتملة موجودة في history كمعرّفات
      for (final h in p.history) {
        done.add(h.lessonId);
      }
    } catch (_) {}
    if (!mounted) return;
    setState(() {
      _all
        ..clear()
        ..addAll(hits);
      _done = done;
      _loading = false;
    });
  }

  String _haystack(_LessonHit h) {
    final objectives = (h.lesson['objectives'] is List) ? (h.lesson['objectives'] as List).join(' ') : '';
    return '${h.lesson['title'] ?? ''} ${h.courseTitle} ${h.moduleTitle} $objectives';
  }

  List<_LessonHit> get _results {
    final q = _query.trim();
    if (q.isEmpty) return const <_LessonHit>[];
    final lower = q.toLowerCase();
    return _all.where((h) => _haystack(h).toLowerCase().contains(lower)).take(60).toList();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final results = _results;
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        appBar: AppBar(title: const Text('ابحث في الدروس')),
        body: Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: TextField(
              controller: _controller,
              autofocus: true,
              textDirection: TextDirection.rtl,
              decoration: InputDecoration(
                hintText: 'اكتب كلمة من اسم الدرس أو اللي عايز تتعلمه…',
                prefixIcon: const Icon(Icons.search),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
              ),
              onChanged: (v) => setState(() => _query = v),
            ),
          ),
          if (_loading)
            const Padding(
              padding: EdgeInsets.all(24),
              child: Column(children: [
                CircularProgressIndicator(),
                SizedBox(height: 12),
                Text('بنجهّز فهرس الدروس…', style: TextStyle(color: Colors.white60)),
              ]),
            )
          else if (_query.trim().isEmpty)
            const Padding(
              padding: EdgeInsets.all(24),
              child: Text('مثال: المتغيرات · الدوال · if · array · python',
                  style: TextStyle(color: Colors.white60)),
            )
          else if (results.isEmpty)
            const Padding(
              padding: EdgeInsets.all(24),
              child: Text('مفيش درس فيه الكلمة دي — جرّب كلمة أقصر.',
                  style: TextStyle(color: Colors.white60)),
            )
          else
            Expanded(
              child: ListView.separated(
                padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                itemCount: results.length,
                separatorBuilder: (_, __) => const Divider(height: 1),
                itemBuilder: (context, i) {
                  final h = results[i];
                  final done = _done.contains(h.lesson['id']?.toString() ?? '');
                  return ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: Icon(done ? Icons.check_circle : Icons.play_circle_outline,
                        color: done ? Colors.green : null),
                    title: Text(h.lesson['title']?.toString() ?? 'درس'),
                    subtitle: Text('${h.courseTitle} · ${h.moduleTitle}'),
                    trailing: const Icon(Icons.chevron_left),
                    onTap: () => Navigator.push(context, MaterialPageRoute(
                      builder: (_) => LessonScreen(
                        courseName: h.courseTitle,
                        courseSlug: h.slug,
                        lesson: h.lesson,
                        lessonList: h.list,
                        lessonIndex: h.index,
                      ),
                    )),
                  );
                },
              ),
            ),
        ]),
      ),
    );
  }
}
