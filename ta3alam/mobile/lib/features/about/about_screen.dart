import 'package:flutter/material.dart';

import '../../core/updater.dart';

const String kAppVersion = appVersion;

class AboutScreen extends StatefulWidget {
  const AboutScreen({super.key});

  static const changelog = <String, List<String>>{
    '1.1.1': [
      'مراجعة الأخطاء: كل سؤال تغلط فيه في امتحان المسار بيتحفظ، وتلاقي جوه المسار زر «راجع أخطاءك» بيوريك الأسئلة الغلط بإجابتها الصحيحة وشرحها، وتقدر تشيل اللي فهمته.',
    ],
    '1.1.0': [
      'امتحان شامل لكل مسار: 20 سؤال من أسئلة دروس المسار نفسه، النجاح من 80%، وكل محاولة بتتحفظ بنتيجتها وتاريخها لكل حساب.',
      'صفحة تقدمي بقت تعرض آخر نتيجة امتحان لكل مسار مع زر امتحان تاني.',
    ],
    '1.0.0': [
      'شهادة إتمام لكل مسار تخلّصه، بتاريخ الإنجاز، وتقدر تنسخ نصها.',
      'مشاريع الوحدات ونقاط المراجعة ومشاريع التخرج بقت ظاهرة جوه كل مسار (كانت في المحتوى ومش بتظهر).',
      'هدف أسبوعي وسجل إنجاز بالتواريخ لكل حساب لوحده.',
      'إعدادات: حجم خط لكل التطبيق و4 ألوان.',
      'المحرر: بحث واستبدال جوه الكود.',
      'الهدف اليومي والعدّاد بقوا لكل حساب (كانا للجهاز).',
    ],
    '0.7.2': [
      'الاختبار بيتصحح في أي وقت: السؤال اللي ماجاوبتش عليه بيتحسب غلط وبيتكتب "لم تجب"، ومفيش مدح من غير إجابة.',
      'كل وحدات المنهج بتفتح مفتوحة من البداية ومكتوب عدد دروسها، فمفيش دروس مخفية.',
      'تسجيل الحساب: رسالة واضحة للبريد الغلط ولكلمة المرور القصيرة، ومشكلة المزامنة مابتبقى تقول إن الحساب فشل وهو اتعمل فعلا.',
    ],
    '0.7.1': [
      'كل مسار فيه خيار تحميل للاستخدام بدون إنترنت مع حالة واضحة: نسخة التطبيق أو نسخة محملة وماسحة التاريخ.',
    ],
    '0.7.0': [
      'مقال تعريفي لكل لغة: هي إيه وبتتستخدم في إيه فعلًا، وليه تبدأ بيها.',
      'بعد كل درس: خطوة "اكتب بنفسك" بتفتح المحرر بالكود الجاهز والمطلوب قدامك وانت بتكتب.',
      'زر تحديث داخل التطبيق: بيتأكد من آخر إصدار على GitHub وينزّل الـAPK ويفتح مثبت أندرويد.',
      'دورة C++ كاملة (24 درس حقيقي) ودورة C (8 دروس) بأمثلة اتشغلت فعلًا.',
    ],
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
  State<AboutScreen> createState() => _AboutScreenState();
}

class _AboutScreenState extends State<AboutScreen> {
  bool checking = false;
  int? percent;
  String? message;
  ReleaseInfo? available;
  bool upToDate = false;

  @override
  void initState() {
    super.initState();
    Updater.onProgress((p) {
      if (mounted) setState(() => percent = p);
    });
  }

  Future<void> _check() async {
    setState(() {
      checking = true;
      message = null;
      available = null;
      upToDate = false;
    });
    try {
      final release = await Updater.latest();
      if (!mounted) return;
      if (release == null) {
        setState(() => message = 'مفيش إصدار منشور على GitHub فيه ملف APK.');
      } else if (Updater.isNewer(release.version, appVersion)) {
        setState(() => available = release);
      } else {
        setState(() => upToDate = true);
      }
    } catch (e) {
      if (mounted) setState(() => message = 'تعذر التحقق من التحديث: $e');
    } finally {
      if (mounted) setState(() => checking = false);
    }
  }

  Future<void> _install(ReleaseInfo release, {bool force = false}) async {
    if (!force && !Updater.isNewer(release.version, appVersion)) {
      setState(() => upToDate = true);
      return;
    }
    setState(() {
      percent = 0;
      message = 'بينزّل الإصدار ${release.version}…';
    });
    try {
      await Updater.install(release);
      if (!mounted) return;
      setState(() {
        message = 'خلص التنزيل. لو شاشة التثبيت ظهرت اضغط "تثبيت"، ولو مظهرتش اسمح للتطبيق بتثبيت التطبيقات من الإعدادات وجرب تاني.';
        percent = null;
      });
    } catch (e) {
      if (mounted) {
        setState(() {
          message = 'التنزيل أو التثبيت ماكملش: $e';
          percent = null;
        });
      }
    }
  }

  Future<void> _reinstallCurrent() async {
    setState(() {
      checking = true;
      message = null;
    });
    try {
      final release = await Updater.latest();
      if (!mounted) return;
      setState(() => checking = false);
      if (release == null) {
        setState(() => message = 'مفيش إصدار منشور على GitHub.');
        return;
      }
      await _install(release, force: true);
    } catch (e) {
      if (mounted) {
        setState(() {
          checking = false;
          message = 'تعذر الوصول لإصدارات GitHub: $e';
        });
      }
    }
  }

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
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  const Text('تحديث التطبيق', style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  const Text('بيتحقق من آخر إصدار على GitHub، وينزّل ملف APK، ويفتح مثبت أندرويد.',
                      style: TextStyle(fontSize: 12.5, color: Colors.white70)),
                  const SizedBox(height: 10),
                  Wrap(spacing: 8, runSpacing: 8, children: [
                    FilledButton.icon(
                      onPressed: checking ? null : _check,
                      icon: checking
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.system_update_alt),
                      label: const Text('تحقق من التحديث'),
                    ),
                    OutlinedButton.icon(
                      onPressed: checking || percent != null ? null : _reinstallCurrent,
                      icon: const Icon(Icons.download_for_offline_outlined),
                      label: const Text('نزّل الإصدار المنشور وثبّته'),
                    ),
                  ]),
                  if (upToDate)
                    const Padding(
                      padding: EdgeInsets.only(top: 10),
                      child: Text('انت على أحدث إصدار منشور.', style: TextStyle(color: Colors.greenAccent)),
                    ),
                  if (available != null) ...[
                    Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: Text('فيه إصدار أحدث: ${available!.version}',
                          style: const TextStyle(fontWeight: FontWeight.bold)),
                    ),
                    if (available!.notes.isNotEmpty)
                      Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: Text(available!.notes, style: const TextStyle(fontSize: 12)),
                      ),
                    const SizedBox(height: 8),
                    FilledButton.icon(
                      onPressed: percent != null ? null : () => _install(available!),
                      icon: const Icon(Icons.arrow_downward),
                      label: Text('نزّل وثبّت ${available!.version}'),
                    ),
                  ],
                  if (percent != null) ...[
                    const SizedBox(height: 12),
                    LinearProgressIndicator(value: percent == 0 ? null : percent! / 100),
                    const SizedBox(height: 4),
                    Text('$percent%'),
                  ],
                  if (message != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: Text(message!, style: const TextStyle(fontSize: 12.5)),
                    ),
                ]),
              ),
            ),
            const SizedBox(height: 8),
            const Card(
              child: ListTile(
                leading: Icon(Icons.person),
                title: Text('المطوّر'),
                subtitle: Text('يوسف إسلام (الفكرة والتصميم)، وبُني التطبيق بمساعدة Instinct.'),
              ),
            ),
            const SizedBox(height: 8),
            const Text('ما الجديد', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            for (final e in AboutScreen.changelog.entries) ...[
              const SizedBox(height: 8),
              Text('الإصدار ${e.key}', style: const TextStyle(fontWeight: FontWeight.bold)),
              for (final line in e.value) Padding(padding: const EdgeInsets.only(top: 4), child: Text('• $line')),
            ],
            const SizedBox(height: 18),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  const Text('اللي لسه ناقص (بصراحة)', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  const Text(
                    '• المحرر بيحفظ كود كل لغة، مش مشروع بعدة ملفات وتبويبات.\n'
                    '• المساعد بيشتغل بقواعد محلية بدون إنترنت (يشرح الكود والأخطاء بالعربي)، مش نموذج ذكاء اصطناعي؛ النموذج الحقيقي محتاج مفتاح API مدفوع.\n'
                    '• التلميحات المتدرجة موجودة في صيد الأخطاء؛ الدروس محتاجة تلميحات في المحتوى نفسه.\n'
                    '• لون التطبيق داكن بـ4 ألوان، مفيش وضع فاتح كامل.',
                    style: TextStyle(height: 1.7, fontSize: 12.5),
                  ),
                ]),
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'ملاحظة صريحة: تشغيل لغات غير HTML/CSS/JavaScript يتم عبر خدمة Judge0 المجانية على الإنترنت، وبيتم إرسال الكود لها.',
              style: TextStyle(color: Colors.white60, fontSize: 12),
            ),
          ]),
        ),
      );
}
