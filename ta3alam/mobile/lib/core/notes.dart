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

  static Future<void> write(String lessonId, String text) async {
    if (lessonId.isEmpty) return;
    final p = await SharedPreferences.getInstance();
    final clean = text.trim();
    if (clean.isEmpty) {
      await p.remove(keyFor(lessonId));
    } else {
      await p.setString(keyFor(lessonId), clean);
    }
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
