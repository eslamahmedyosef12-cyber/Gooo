import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

const List<String> _arabicMonths = [
  'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
  'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر',
];

String arabicDate(DateTime d) => '${d.day} ${_arabicMonths[d.month - 1]} ${d.year}';

/// The certificate for one finished course. It only exists when every lesson
/// of the course is done, so nothing here can claim an achievement early.
class CertificateScreen extends StatelessWidget {
  const CertificateScreen({
    super.key,
    required this.learner,
    required this.courseTitle,
    required this.lessons,
    required this.date,
  });

  final String learner;
  final String courseTitle;
  final int lessons;
  final DateTime date;

  String get _text =>
      'شهادة إتمام من تعلّم TA3ALAM\n'
      'تُمنح إلى: $learner\n'
      'لإتمام مسار $courseTitle بنجاح ($lessons درسًا مكتملًا)\n'
      'بتاريخ ${arabicDate(date)}';

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          appBar: AppBar(title: const Text('الشهادة')),
          body: ListView(padding: const EdgeInsets.all(16), children: [
            Container(
              padding: const EdgeInsets.all(22),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: const Color(0xFF756BFF), width: 2),
                gradient: const LinearGradient(
                  colors: [Color(0xFF151C2E), Color(0xFF0B1020)],
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                ),
              ),
              child: Column(children: [
                const Icon(Icons.workspace_premium, size: 54, color: Color(0xFFF0C040)),
                const SizedBox(height: 10),
                const Text('شهادة إتمام',
                    style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold)),
                const SizedBox(height: 4),
                const Text('تعلّم TA3ALAM', style: TextStyle(color: Colors.white70)),
                const SizedBox(height: 22),
                const Text('تُمنح هذه الشهادة إلى', style: TextStyle(color: Colors.white70)),
                const SizedBox(height: 8),
                Text(learner.isEmpty ? 'طالب تعلّم' : learner,
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold)),
                const SizedBox(height: 18),
                Text('لإتمام مسار $courseTitle بنجاح',
                    textAlign: TextAlign.center, style: const TextStyle(fontSize: 17, height: 1.6)),
                const SizedBox(height: 8),
                Text('$lessons درسًا مكتملًا',
                    style: const TextStyle(fontSize: 15, color: Colors.white70)),
                const SizedBox(height: 22),
                Container(height: 1, color: Colors.white24),
                const SizedBox(height: 12),
                Text('بتاريخ ${arabicDate(date)}',
                    style: const TextStyle(fontSize: 15, color: Colors.white70)),
                const SizedBox(height: 6),
                const Text('شهادة داخل التطبيق — تقدر تصورها وتشاركها',
                    style: TextStyle(fontSize: 11, color: Colors.white38)),
              ]),
            ),
            const SizedBox(height: 14),
            FilledButton.icon(
              onPressed: () async {
                await Clipboard.setData(ClipboardData(text: _text));
                if (!context.mounted) return;
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('اتنسخ نص الشهادة.')),
                );
              },
              icon: const Icon(Icons.copy),
              label: const Text('انسخ نص الشهادة'),
            ),
            const SizedBox(height: 10),
            const Text(
              'الشهادة بتتفتح لما تخلص كل دروس المسار. مفيش ملف PDF: الصفحة دي هي الشهادة، وتقدر تصورها من الموبايل.',
              style: TextStyle(fontSize: 12, color: Colors.white60, height: 1.6),
            ),
          ]),
        ),
      );
}
