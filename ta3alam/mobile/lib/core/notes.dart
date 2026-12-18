import 'package:shared_preferences/shared_preferences.dart';
import 'local_accounts.dart';

/// ملاحظات المتعلم على كل درس: بتتحفظ على الجهاز ولكل حساب لوحده،
/// زي باقي التقدم. الدرس بيقراها ويكتبها من هنا بس.
class LessonNotes {
  LessonNotes._();

  static String get _prefix => 'ta3_note_${LocalAccounts.ns}_';

  static String keyFor(String lessonId) => '$_prefix$lessonId';

  static Future<String> read(String lessonId) async {
    if (lessonId.isEmpty) return '';
    final p = await SharedPreferences.getInstance();
    return p.getString(keyFor(lessonId)) ?? '';
  }

  static String get _metaPrefix => 'ta3_note_meta_${LocalAccounts.ns}_';

  static Future<void> write(String lessonId, String text,
      {String title = '', String courseSlug = ''}) async {
    if (lessonId.isEmpty) return;
    final p = await SharedPreferences.getInstance();
    final clean = text.trim();
    if (clean.isEmpty) {
      await p.remove(keyFor(lessonId));
      await p.remove('$_metaPrefix$lessonId');
    } else {
      await p.setString(keyFor(lessonId), clean);
      if (title.isNotEmpty || courseSlug.isNotEmpty) {
        await p.setString('$_metaPrefix$lessonId', '$courseSlug|$title');
      }
    }
  }

  /// (slug, title) للدرس — بيرجع فاضي لو الملاحظة قديمة ومتسجلش معاها عنوان.
  static Future<List<String>> meta(String lessonId) async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getString('$_metaPrefix$lessonId');
    if (raw == null || raw.isEmpty) return const ['', ''];
    final parts = raw.split('|');
    return [parts.isNotEmpty ? parts[0] : '', parts.length > 1 ? parts[1] : ''];
  }

  /// كل ملاحظات الحساب الحالي: معرّف الدرس -> نص الملاحظة.
  static Future<Map<String, String>> all() async {
    final p = await SharedPreferences.getInstance();
    final out = <String, String>{};
    for (final k in p.getKeys()) {
      if (!k.startsWith(_prefix)) continue;
      final v = p.getString(k);
      if (v == null || v.trim().isEmpty) continue;
      out[k.substring(_prefix.length)] = v;
    }
    return out;
  }

  static Future<int> count() async => (await all()).length;
}
