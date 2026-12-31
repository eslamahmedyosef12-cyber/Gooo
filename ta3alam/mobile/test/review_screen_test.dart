import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:taalam/core/local_accounts.dart';
import 'package:taalam/core/progress.dart';
import 'package:taalam/features/courses/course_repository.dart';
import 'package:taalam/features/review/review_screen.dart';

// الشاشة الجديدة لازم تفتح فعلًا على قايمة فاضية وعلى قايمة فيها دروس مستحقة،
// عشان أي خطأ في البناء يبان هنا مش على موبايل يوسف.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('شاشة المراجعة بتفتح بقايمة فاضية من غير أخطاء', (t) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.e@example.com';
    await t.pumpWidget(const MaterialApp(home: ReviewScreen()));
    await t.pumpAndSettle(const Duration(milliseconds: 50));
    expect(find.text('مراجعة النهارده'), findsOneWidget);
    expect(find.textContaining('مفيش دروس مستحقة'), findsOneWidget);
  });

  testWidgets('الدرس المستحق بيظهر بعنوانه وسبب استحقاقه', (t) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.f@example.com';
    final p = await SharedPreferences.getInstance();
    await p.setString(
      Progress.doneAtKey('css_l1'),
      DateTime.now().subtract(const Duration(days: 4)).toIso8601String(),
    );
    // ملف المسار بيتحمّل من الأصول (مش مؤقت)، فبنسخّنه قبل ما نفتح الشاشة.
    await t.runAsync(() async {
      await CourseRepository.loadCourse('css');
    });
    await t.pumpWidget(const MaterialApp(home: ReviewScreen()));
    await t.pump();
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 300)));
    await t.pump();
    expect(find.textContaining('عدّى'), findsWidgets);
    expect(find.textContaining('CSS'), findsWidgets);
    expect(find.textContaining('إيه هو CSS'), findsWidgets);
  });
}
