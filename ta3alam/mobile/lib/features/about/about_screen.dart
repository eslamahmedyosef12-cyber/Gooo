import 'package:flutter/material.dart';

const String kAppVersion = '0.6.0';

class AboutScreen extends StatelessWidget {
  const AboutScreen({super.key});

  static const changelog = <String, List<String>>{
    '0.6.0': [
      'محرر جديد يعمل بدون إنترنت: تلوين الكود، إغلاق الأقواس تلقائيًا، مسافات تلقائية، اقتراحات، شريط رموز.',
      'شرح الأخطاء بالعربي وزر "اشرح الكود".',
      'تسجيل دخول أونلاين ومزامنة التقدم مع الحساب.',
      'صفحة تقدمي: سلسلة أيام، هدف يومي، أوسمة.',
      'دورات Python وJavaScript وHTML وCSS بدروس حقيقية وأمثلة اتشغلت فعلًا.',
    ],
    '0.5.0': ['حسابات على الجهاز، تشغيل لغات عبر Judge0، ترتيب المسارات من الأسهل.'],
  };

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          appBar: AppBar(title: const Text('عن التطبيق')),
          body: ListView(padding: const EdgeInsets.all(18), children: [
            const Center(child: Text('🎓', style: TextStyle(fontSize: 56))),
            const Center(child: Text('تعلّم · TA3ALAM', style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold))),
            const Center(child: Text('الإصدار $kAppVersion')),
            const SizedBox(height: 16),
            const Card(
              child: ListTile(
                leading: Icon(Icons.person),
                title: Text('المطوّر'),
                subtitle: Text('يوسف إسلام (الفكرة والتصميم)، وبُني التطبيق بمساعدة Instinct.'),
              ),
            ),
            const SizedBox(height: 8),
            const Text('ما الجديد', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            for (final e in changelog.entries) ...[
              const SizedBox(height: 8),
              Text('الإصدار ${e.key}', style: const TextStyle(fontWeight: FontWeight.bold)),
              for (final line in e.value) Padding(padding: const EdgeInsets.only(top: 4), child: Text('• $line')),
            ],
            const SizedBox(height: 18),
            const Text(
              'ملاحظة صريحة: تشغيل لغات غير HTML/CSS/JavaScript يتم عبر خدمة Judge0 المجانية على الإنترنت، وبيتم إرسال الكود لها.',
              style: TextStyle(color: Colors.white60, fontSize: 12),
            ),
          ]),
        ),
      );
}
