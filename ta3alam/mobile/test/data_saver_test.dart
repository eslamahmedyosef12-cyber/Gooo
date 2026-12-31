import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:taalam/core/review.dart';
import 'package:taalam/core/settings.dart';

// 1.2.6: نص إشعار المراجعة + وضع توفير البيانات.
// الاختبارات دي بتتأكد إن النص بيتغير بالرقم الحقيقي، وإن المفتاح بيتحفظ
// على الجهاز فعلًا (مش زرار شكله شغال ومش بيعمل حاجة).
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('نص الإشعار بيتغير حسب عدد الدروس المستحقة', () {
    expect(reviewReminderBody(0).contains('مستحق'), false,
        reason: 'من غير دروس مستحقة مفيش رقم مراجعة في النص');
    expect(reviewReminderBody(1).contains('درس واحد مستحق'), true);
    expect(reviewReminderBody(2).contains('درسين مستحقين'), true);
    expect(reviewReminderBody(5).contains('5 دروس'), true);
    expect(reviewReminderBody(12).contains('12 درس'), true);
  });

  test('وضع توفير البيانات بيتحفظ على الجهاز', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    final s = AppSettings.instance;
    await s.load();
    expect(s.dataSaver, false, reason: 'الافتراضي مقفول');

    await s.setDataSaver(true);
    expect(s.dataSaver, true);
    expect((await SharedPreferences.getInstance()).getBool('ta3_data_saver'), true);

    await s.setDataSaver(false);
    expect((await SharedPreferences.getInstance()).getBool('ta3_data_saver'), false);
  });

  test('الوضع بيتقرا تاني بعد ما التطبيق يتقفل ويتفتح', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{'ta3_data_saver': true});
    await AppSettings.instance.load();
    expect(AppSettings.instance.dataSaver, true);
    await AppSettings.instance.setDataSaver(false);
  });
}
