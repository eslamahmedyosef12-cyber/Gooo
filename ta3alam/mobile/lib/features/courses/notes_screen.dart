import 'package:flutter/material.dart';

import '../../core/notes.dart';
import '../courses/course_repository.dart';
import '../courses/lesson_screen.dart';

/// كل ملاحظات المتعلم في مكان واحد — بيفتح الدرس صاحب الملاحظة بضغطة.
class NotesScreen extends StatefulWidget {
  const NotesScreen({super.key});

  @override
  State<NotesScreen> createState() => _NotesScreenState();
}

class _NotesScreenState extends State<NotesScreen> {
  List<MapEntry<String, String>> _notes = const [];
  Map<String, List<String>> _meta = {};
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final all = await LessonNotes.all();
    final meta = <String, List<String>>{};
    for (final id in all.keys) {
      meta[id] = await LessonNotes.meta(id);
    }
    final entries = all.entries.toList()
      ..sort((a, b) => (meta[b.key]?.last ?? b.key).compareTo(meta[a.key]?.last ?? a.key));
    if (!mounted) return;
    setState(() {
      _notes = entries;
      _meta = meta;
      _loading = false;
    });
  }

  Future<void> _open(String lessonId) async {
    final m = _meta[lessonId] ?? const ['', ''];
    final slug = m.isNotEmpty ? m[0] : '';
    if (slug.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('الملاحظة دي قديمة ومتسجلش معاها الدرس — افتحه من المناهج.')),
      );
      return;
    }
    try {
      final course = await CourseRepository.loadCourse(slug);
      final list = <Map<String, dynamic>>[
        for (final mod in (course['modules'] as List? ?? const []))
          if (mod is Map && mod['lessons'] is List)
            for (final l in (mod['lessons'] as List))
              if (l is Map) Map<String, dynamic>.from(l),
      ];
      final index = list.indexWhere((l) => l['id']?.toString() == lessonId);
      if (!mounted) return;
      if (index < 0) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('الدرس ده مش موجود في نسخة المناهج الحالية.')),
        );
        return;
      }
      Navigator.push(context, MaterialPageRoute(
        builder: (_) => LessonScreen(
          courseName: CourseRepository.name(slug),
          courseSlug: slug,
          lesson: list[index],
          lessonList: list,
          lessonIndex: index,
        ),
      ));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('مقدرتش أفتح الدرس.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        appBar: AppBar(title: const Text('ملاحظاتي')),
        body: _loading
            ? const Center(child: CircularProgressIndicator())
            : _notes.isEmpty
                ? const Center(
                    child: Padding(
                      padding: EdgeInsets.all(24),
                      child: Text('لسه مفيش ملاحظات. افتح أي درس واكتب في مربع «ملاحظاتي على الدرس».',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.white60, height: 1.7)),
                    ),
                  )
                : ListView.separated(
                    padding: const EdgeInsets.fromLTRB(16, 12, 16, 28),
                    itemCount: _notes.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 10),
                    itemBuilder: (context, i) {
                      final id = _notes[i].key;
                      final text = _notes[i].value;
                      final m = _meta[id] ?? const ['', ''];
                      final title = m.length > 1 && m[1].isNotEmpty ? m[1] : 'درس';
                      final course = m.isNotEmpty && m[0].isNotEmpty ? CourseRepository.name(m[0]) : '';
                      return Card(
                        child: InkWell(
                          borderRadius: BorderRadius.circular(12),
                          onTap: () => _open(id),
                          child: Padding(
                            padding: const EdgeInsets.all(14),
                            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                              Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
                              if (course.isNotEmpty)
                                Padding(
                                  padding: const EdgeInsets.only(top: 2),
                                  child: Text(course,
                                      style: const TextStyle(color: Colors.white38, fontSize: 11.5)),
                                ),
                              const SizedBox(height: 8),
                              Text(text, style: const TextStyle(height: 1.7, fontSize: 13.5)),
                            ]),
                          ),
                        ),
                      );
                    },
                  ),
      ),
    );
  }
}
