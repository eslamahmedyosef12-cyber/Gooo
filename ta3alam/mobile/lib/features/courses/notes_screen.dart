import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../core/notes.dart';
import '../courses/course_repository.dart';
import '../courses/lesson_screen.dart';

/// بيرشّح الملاحظات بكلمة البحث: نص الملاحظة، أو اسم الدرس، أو اسم الكورس.
/// دالة نقية (من غير واجهة) عشان تتختبر لوحدها.
List<MapEntry<String, String>> filterNotes(
  List<MapEntry<String, String>> notes,
  Map<String, List<String>> meta,
  String query, {
  String Function(String slug)? courseName,
}) {
  final q = query.trim().toLowerCase();
  if (q.isEmpty) return notes;
  final out = <MapEntry<String, String>>[];
  for (final e in notes) {
    if (e.value.toLowerCase().contains(q) || e.key.toLowerCase().contains(q)) {
      out.add(e);
      continue;
    }
    final m = meta[e.key] ?? const <String>[];
    final title = m.length > 1 ? m[1] : '';
    if (title.toLowerCase().contains(q)) {
      out.add(e);
      continue;
    }
    final slug = m.isNotEmpty ? m[0] : '';
    final cname = courseName == null ? slug : courseName(slug);
    if (cname.toLowerCase().contains(q)) out.add(e);
  }
  return out;
}

/// بيبني نص الملاحظة للمشاركة/النسخ: اسم المسار والدرس فوق، وبعدهم نص الملاحظة.
String noteAsText(
  MapEntry<String, String> note,
  Map<String, List<String>> meta, {
  String Function(String slug)? courseName,
}) {
  final m = meta[note.key] ?? const <String>[];
  final slug = m.isNotEmpty ? m[0] : '';
  final title = m.length > 1 ? m[1] : '';
  final course = slug.isEmpty ? '' : (courseName == null ? slug : courseName(slug));
  final head = [if (course.isNotEmpty) course, if (title.isNotEmpty) title].join(' — ');
  return head.isEmpty ? note.value : '$head\n\n${note.value}';
}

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
  String _q = '';
  final TextEditingController _searchCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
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
    final filtered = filterNotes(_notes, _meta, _q, courseName: CourseRepository.name);
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        appBar: AppBar(
          title: Text(_q.isEmpty ? 'ملاحظاتي' : 'ملاحظاتي (${filtered.length} من ${_notes.length})'),
        ),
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
                : Column(
                    children: [
                      Padding(
                        padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
                        child: TextField(
                          controller: _searchCtrl,
                          textInputAction: TextInputAction.search,
                          onChanged: (v) => setState(() => _q = v),
                          decoration: InputDecoration(
                            hintText: 'دوّر في ملاحظاتك…',
                            prefixIcon: const Icon(Icons.search, size: 20),
                            suffixIcon: _q.isEmpty
                                ? null
                                : IconButton(
                                    icon: const Icon(Icons.close, size: 18),
                                    tooltip: 'مسح البحث',
                                    onPressed: () {
                                      _searchCtrl.clear();
                                      setState(() => _q = '');
                                    },
                                  ),
                            isDense: true,
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                        ),
                      ),
                      Expanded(
                        child: filtered.isEmpty
                            ? Center(
                                child: Padding(
                                  padding: const EdgeInsets.all(24),
                                  child: Text('مفيش ملاحظة فيها «$_q».',
                                      textAlign: TextAlign.center,
                                      style: const TextStyle(color: Colors.white60, height: 1.7)),
                                ),
                              )
                            : ListView.separated(
                                padding: const EdgeInsets.fromLTRB(16, 8, 16, 28),
                                itemCount: filtered.length,
                                separatorBuilder: (_, __) => const SizedBox(height: 10),
                                itemBuilder: (context, i) {
                                  final id = filtered[i].key;
                                  final text = filtered[i].value;
                                  final m = _meta[id] ?? const ['', ''];
                                  final title = m.length > 1 && m[1].isNotEmpty ? m[1] : 'درس';
                                  final course =
                                      m.isNotEmpty && m[0].isNotEmpty ? CourseRepository.name(m[0]) : '';
                                  return Card(
                                    child: InkWell(
                                      borderRadius: BorderRadius.circular(12),
                                      onTap: () => _open(id),
                                      child: Padding(
                                        padding: const EdgeInsets.all(14),
                                        child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.start,
                                            children: [
                                              Row(children: [
                                                Expanded(
                                                  child: Text(title,
                                                      style: const TextStyle(fontWeight: FontWeight.bold)),
                                                ),
                                                IconButton(
                                                  icon: const Icon(Icons.copy, size: 18),
                                                  tooltip: 'انسخ الملاحظة',
                                                  visualDensity: VisualDensity.compact,
                                                  onPressed: () async {
                                                    final txt = noteAsText(filtered[i], _meta,
                                                        courseName: CourseRepository.name);
                                                    await Clipboard.setData(ClipboardData(text: txt));
                                                    if (!context.mounted) return;
                                                    ScaffoldMessenger.of(context).showSnackBar(
                                                      const SnackBar(
                                                          content: Text('الملاحظة اتنسخت — الصقها في أي مكان')),
                                                    );
                                                  },
                                                ),
                                              ]),
                                              if (course.isNotEmpty)
                                                Padding(
                                                  padding: const EdgeInsets.only(top: 2),
                                                  child: Text(course,
                                                      style: const TextStyle(
                                                          color: Colors.white38, fontSize: 11.5)),
                                                ),
                                              const SizedBox(height: 8),
                                              Text(text,
                                                  style: const TextStyle(height: 1.7, fontSize: 13.5)),
                                            ]),
                                      ),
                                    ),
                                  );
                                },
                              ),
                      ),
                    ],
                  ),
      ),
    );
  }
}
