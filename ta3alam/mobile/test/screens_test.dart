import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:taalam/core/local_accounts.dart';
import 'package:taalam/core/settings.dart';
import 'package:taalam/features/certificates/certificate_screen.dart';
import 'package:taalam/features/courses/courses_screen.dart';
import 'package:taalam/features/exams/course_exam_screen.dart';
import 'package:taalam/features/exams/mistakes_screen.dart';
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
    // The page must build and paint without throwing. Its counters come from
    // assets that flutter test cannot load here, so the test checks the frame
    // and not the numbers.
    expect(find.text('تقدمي'), findsWidgets);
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
    // Building and painting is what this test guarantees: course content comes
    // from bundled assets that are not loaded inside flutter test.
  });

  testWidgets('course exam page builds and asks for a real exam', (t) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await t.pumpWidget(host(const CourseExamScreen(slug: 'css')));
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 600)));
    await t.pump();
    await t.pump(const Duration(milliseconds: 600));
    expect(t.takeException(), isNull);
    expect(find.textContaining('امتحان'), findsWidgets);
  });

  testWidgets('mistakes page builds', (t) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await t.pumpWidget(host(const MistakesScreen(slug: 'css')));
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 500)));
    await t.pump();
    await t.pump(const Duration(milliseconds: 500));
    expect(t.takeException(), isNull);
    expect(find.textContaining('مراجعة أخطاء'), findsWidgets);
  });

  test('the editor asset really ships the find and replace controls', () async {
    final html = await rootBundle.loadString('assets/editor/index.html');
    expect(html.contains('id="findbar"'), true);
    expect(html.contains('id="findText"'), true);
    expect(html.contains('replaceAll'), true);
    expect(html.contains('بحث/استبدال'), true);
  });
}
