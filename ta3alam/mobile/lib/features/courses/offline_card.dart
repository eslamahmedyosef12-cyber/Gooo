import 'package:flutter/material.dart';
import 'course_repository.dart';

import '../../core/offline.dart';

/// Per-course offline status: what is already on the device, and a real
/// download of the published course file so lessons can update without
/// reinstalling the app.
class OfflineCard extends StatefulWidget {
  const OfflineCard({super.key, required this.slug});
  final String slug;

  @override
  State<OfflineCard> createState() => _OfflineCardState();
}

class _OfflineCardState extends State<OfflineCard> {
  DateTime? savedAt;
  int bytes = 0;
  bool loading = true;
  bool downloading = false;
  String? message;

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  Future<void> _refresh() async {
    final at = await OfflineStore.savedAt(widget.slug);
    final size = await OfflineStore.savedBytes(widget.slug);
    if (!mounted) return;
    setState(() {
      savedAt = at;
      bytes = size;
      loading = false;
    });
  }

  String get _sizeText => bytes >= 1024 ? '${(bytes / 1024).round()} ك.ب' : '$bytes بايت';

  String get _dateText {
    final at = savedAt;
    if (at == null) return '';
    String two(int v) => v.toString().padLeft(2, '0');
    return '${at.year}-${two(at.month)}-${two(at.day)} ${two(at.hour)}:${two(at.minute)}';
  }

  Future<void> _download() async {
    setState(() {
      downloading = true;
      message = 'بينزّل آخر نسخة من GitHub…';
    });
    try {
      final size = await OfflineStore.download(widget.slug);
      CourseRepository.clearCache(widget.slug);
      await _refresh();
      if (!mounted) return;
      setState(() {
        downloading = false;
        message = 'اتحفظت نسخة محدثة على الجهاز (${(size / 1024).round()} ك.ب). الدروس هتفتح بدون إنترنت.';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        downloading = false;
        message = 'التحميل ماكملش: $e';
      });
    }
  }

  Future<void> _delete() async {
    await OfflineStore.remove(widget.slug);
    CourseRepository.clearCache(widget.slug);
    await _refresh();
    if (!mounted) return;
    setState(() => message = 'اتمسحت النسخة المحملة. المسار رجع للنسخة اللي جوه التطبيق.');
  }

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              const Icon(Icons.cloud_download_outlined, size: 20),
              const SizedBox(width: 8),
              const Text('الاستخدام بدون إنترنت', style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
              const Spacer(),
              if (loading)
                const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
              else
                Chip(
                  visualDensity: VisualDensity.compact,
                  avatar: Icon(savedAt != null ? Icons.check_circle : Icons.offline_pin_outlined,
                      size: 15, color: savedAt != null ? Colors.greenAccent : Colors.white70),
                  label: Text(savedAt != null ? 'نسخة محملة' : 'نسخة التطبيق',
                      style: const TextStyle(fontSize: 11.5)),
                ),
            ]),
            const SizedBox(height: 8),
            const Text('دروس المسار مدمجة في التطبيق، فبتفتح بدون إنترنت. التحميل بيجيب آخر نسخة منشورة من GitHub ويحفظها على الجهاز.',
                style: TextStyle(fontSize: 12.5, height: 1.5, color: Colors.white70)),
            const SizedBox(height: 8),
            Text(
              savedAt != null
                  ? 'محفوظ على الجهاز: $_sizeText · آخر تحديث $_dateText'
                  : 'مفيش نسخة محملة إضافية. بتستخدم نسخة التطبيق الحالية.',
              style: const TextStyle(fontSize: 12.5),
            ),
            const SizedBox(height: 10),
            if (downloading) ...[
              const LinearProgressIndicator(),
              const SizedBox(height: 8),
            ],
            Wrap(spacing: 8, runSpacing: 8, children: [
              FilledButton.icon(
                onPressed: downloading ? null : _download,
                icon: const Icon(Icons.download, size: 18),
                label: Text(savedAt != null ? 'حدّث النسخة المحملة' : 'نزّل نسخة محدثة'),
              ),
              if (savedAt != null)
                OutlinedButton.icon(
                  onPressed: downloading ? null : _delete,
                  icon: const Icon(Icons.delete_outline, size: 18),
                  label: const Text('امسح النسخة المحملة'),
                ),
            ]),
            if (message != null)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(message!, style: const TextStyle(fontSize: 12.5)),
              ),
          ]),
        ),
      );
}
