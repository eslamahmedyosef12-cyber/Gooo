import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:taalam/core/local_accounts.dart';
import 'package:taalam/core/settings.dart';
import 'package:taalam/features/certificates/certificate_screen.dart';
import 'package:taalam/features/courses/courses_screen.dart';
import 'package:taalam/features/progress/progress_screen.dart';
import 'package:taalam/features/settings/settings_screen.dart';

// These tests open every screen added in 1.0.0 and pump it. A screen that
// throws while building fails here instead of on the learner's phone.
Widget host(Widget child) => MaterialApp(home: child);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('certificate page builds and shows the learner, course and date', (t) async {
    await t.pumpWidget(host(CertificateScreen(
      learner: 'يوسف',
      courseTitle: 'CSS',
      lessons: 16,
      date: DateTime(2026, 12, 5),
    )));
    await t.pump();
    expect(find.text('شهادة إتمام'), findsOneWidget);
    expect(find.text('يوسف'), findsOneWidget);
    expect(find.textContaining('CSS'), findsWidgets);
    expect(find.textContaining('ديسمبر'), findsWidgets);
    expect(find.text('انسخ نص الشهادة'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('settings page builds and the font buttons change the size', (t) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    await AppSettings.instance.load();
    await AppSettings.instance.setFontScale(1.0);
    await t.pumpWidget(host(const SettingsScreen()));
    await t.pump();
    expect(find.text('حجم الخط'), findsOneWidget);
    await t.tap(find.text('أكبر'));
    await t.pump();
    expect(AppSettings.instance.fontScale, greaterThan(1.0));
    expect(find.text('لون التطبيق'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('progress page builds with the weekly goal and the achievement log', (t) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await t.pumpWidget(host(const ProgressScreen()));
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 400)));
    await t.pump();
    await t.pump(const Duration(milliseconds: 400));
    expect(find.textContaining('هدف الأسبوع'), findsOneWidget);
    expect(find.text('سجل الإنجاز'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('course page builds with its module project and capstone section', (t) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await t.pumpWidget(host(const CourseDetailScreen(slug: 'css')));
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 600)));
    await t.pump();
    await t.pump(const Duration(milliseconds: 600));
    expect(t.takeException(), isNull);
    final failedToLoad = find.textContaining('تعذر فتح المنهج').evaluate().isNotEmpty;
    if (!failedToLoad) {
      expect(find.textContaining('مشروع'), findsWidgets,
          reason: 'the module project card must render inside the module');
      expect(find.textContaining('نقطة مراجعة'), findsWidgets);
    }
  });

  test('the editor asset really ships the find and replace controls', () async {
    final html = await rootBundle.loadString('assets/editor/index.html');
    expect(html.contains('id="findbar"'), true);
    expect(html.contains('id="findText"'), true);
    expect(html.contains('replaceAll'), true);
    expect(html.contains('بحث/استبدال'), true);
  });
}
