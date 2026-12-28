import 'package:flutter/material.dart';

import '../../core/review.dart';
import '../../core/progress.dart';
import '../courses/course_repository.dart';
import '../courses/lesson_screen.dart';
import '../exams/mistakes_screen.dart';

/// «مراجعة النهارده»: قايمة الدروس اللي مستحقة مراجعة، مبنية على اللي
/// المتعلم عمله فعلًا (دروس خلّصها + مراجعات سابقة + أسئلة اتغلطت فيها).
class ReviewScreen extends StatefulWidget {
  const ReviewScreen({super.key});

  @override
  State<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewItem {
  _ReviewItem(this.entry, this.title);
  final ReviewEntry entry;
  final String title;
}

class _ReviewScreenState extends State<ReviewScreen> {
  bool _loading = true;
  String? _error;
  List<_ReviewItem> _items = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final doneAt = await Progress.doneDates();
      final entries = buildReviewQueue(
        doneAt: doneAt,
        reviewedAt: await ReviewStore.reviewedAt(),
        stages: await ReviewStore.stages(),
        mistakeLessons: await Progress.lessonsWithMistakes(),
        now: DateTime.now(),
      );
      final titles = <String, String>{};
      final slugs = <String>{for (final e in entries) e.slug};
      for (final slug in slugs) {
        try {
          final course = await CourseRepository.loadCourse(slug);
          for (final m in (course['modules'] as List? ?? const [])) {
            if (m is! Map) continue;
            for (final l in (m['lessons'] as List? ?? const [])) {
              if (l is Map) titles[l['id']?.toString() ?? ''] = l['title']?.toString() ?? '';
            }
          }
        } catch (_) {
          // مسار مش موجود في النسخة الحالية: بنعرض معرّف الدرس زي ما هو.
        }
      }
      if (!mounted) return;
      setState(() {
        _items = [for (final e in entries) _ReviewItem(e, titles[e.lessonId] ?? e.lessonId)];
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'تعذر تحميل المراجعة: $e';
      });
    }
  }

  Future<void> _openLesson(_ReviewItem item) async {
    try {
      final course = await CourseRepository.loadCourse(item.entry.slug);
      final all = <Map<String, dynamic>>[];
      Map<String, dynamic>? found;
      for (final m in (course['modules'] as List? ?? const [])) {
        if (m is! Map) continue;
        for (final l in (m['lessons'] as List? ?? const [])) {
          if (l is! Map) continue;
          final lesson = Map<String, dynamic>.from(l);
          all.add(lesson);
          if (lesson['id']?.toString() == item.entry.lessonId) found = lesson;
        }
      }
      if (!mounted) return;
      final lesson = found;
      if (lesson == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('الدرس ده مش في نسخة المناهج الحالية — افتحه من المناهج.')),
        );
        return;
      }
      await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => LessonScreen(
          courseName: CourseRepository.name(item.entry.slug),
          courseSlug: item.entry.slug,
          lesson: lesson,
          lessonList: all,
          lessonIndex: all.indexWhere((l) => l['id']?.toString() == item.entry.lessonId),
        ),
      ));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('مقدرتش أفتح الدرس — جرّب من المناهج.')),
      );
    }
  }

  Future<void> _openMistakes(_ReviewItem item) async {
    await Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => MistakesScreen(slug: item.entry.slug),
    ));
    await _load();
  }

  Future<void> _markReviewed(_ReviewItem item) async {
    await ReviewStore.markReviewed(item.entry.lessonId);
    if (!mounted) return;
    setState(() {
      _items = _items.where((e) => e.entry.lessonId != item.entry.lessonId).toList();
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('تم تسجيل مراجعة «${item.title}»')),
    );
  }

  String _reasonText(ReviewEntry e) {
    if (e.reason == ReviewReason.mistakes) {
      return 'فيه أسئلة اتغلطت فيها ولسه متصلّحتش';
    }
    final days = e.daysSince;
    final stage = e.stage + 1;
    return 'عدّى $days يوم من آخر مراجعة · المراجعة رقم $stage';
  }

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          appBar: AppBar(title: const Text('مراجعة النهارده')),
          body: _loading
              ? const Center(child: CircularProgressIndicator())
              : _error != null
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(24),
                        child: Text(_error!, textAlign: TextAlign.center),
                      ),
                    )
                  : _items.isEmpty
                      ? const Center(
                          child: Padding(
                            padding: EdgeInsets.all(24),
                            child: Text(
                              'مفيش دروس مستحقة للمراجعة دلوقتي. ذاكر درس جديد، أو راجع أخطاءك من شاشة المسار.',
                              textAlign: TextAlign.center,
                            ),
                          ),
                        )
                      : ListView.separated(
                          padding: const EdgeInsets.all(14),
                          itemCount: _items.length,
                          separatorBuilder: (_, __) => const SizedBox(height: 8),
                          itemBuilder: (context, i) {
                            final item = _items[i];
                            return Card(
                              child: ListTile(
                                contentPadding:
                                    const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                                leading: CircleAvatar(
                                  child: Text(CourseRepository.icon(item.entry.slug)),
                                ),
                                title: Text(item.title,
                                    style: const TextStyle(fontWeight: FontWeight.bold)),
                                subtitle: Text(
                                  '${CourseRepository.name(item.entry.slug)} · ${_reasonText(item.entry)}',
                                ),
                                onTap: () => _openLesson(item),
                                trailing: item.entry.reason == ReviewReason.mistakes
                                    ? TextButton(
                                        onPressed: () => _openMistakes(item),
                                        child: const Text('أخطائي'),
                                      )
                                    : IconButton(
                                        tooltip: 'خلصت المراجعة',
                                        onPressed: () => _markReviewed(item),
                                        icon: const Icon(Icons.check_circle_outline),
                                      ),
                              ),
                            );
                          },
                        ),
        ),
      );
}
