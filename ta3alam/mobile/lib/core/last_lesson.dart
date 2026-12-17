import 'package:shared_preferences/shared_preferences.dart';
import 'local_accounts.dart';

/// آخر درس فتحه المتعلم، عشان الرئيسية تقدر ترجّعه له في ضغطة واحدة.
/// بيتحفظ لكل حساب لوحده، ومعاه اسم المسار وعنوان الدرس (مش محتاج تحميل أي ملف).
class LastLesson {
  LastLesson._();

  static String get _key => 'ta3_last_lesson_${LocalAccounts.ns}';

  static Future<void> save(String slug, String lessonId, String title) async {
    if (slug.isEmpty || lessonId.isEmpty) return;
    final p = await SharedPreferences.getInstance();
    await p.setString(_key, [slug, lessonId, title].join('|'));
  }

  /// (slug, lessonId, title) أو null لو لسه مفتحش أي درس.
  static Future<List<String>?> read() async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getString(_key);
    if (raw == null || raw.isEmpty) return null;
    final parts = raw.split('|');
    if (parts.length < 2 || parts[0].isEmpty || parts[1].isEmpty) return null;
    return [parts[0], parts[1], parts.length > 2 ? parts[2] : ''];
  }

  static Future<void> clear() async {
    final p = await SharedPreferences.getInstance();
    await p.remove(_key);
  }
}
