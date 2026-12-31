import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:taalam/core/backup.dart';
import 'package:taalam/core/local_accounts.dart';
import 'package:taalam/core/progress.dart';
import 'package:taalam/core/review.dart';

// مراجعة النهارده: المنطق بيتحسب من بيانات حقيقية (تاريخ الإتمام، المراجعات
// السابقة، الأخطاء المتبقية)، والاختبارات دي بتتأكد إن القايمة مش هتطلع
// بدرّوس غلط ولا هتفضل تعرض درس اتذاكر امبارح.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('درس اتذاكر النهارده مش مستحق للمراجعة', () {
    final now = DateTime(2026, 12, 29, 9);
    final q = buildReviewQueue(
      doneAt: <String, DateTime>{'python_l1': now},
      reviewedAt: <String, DateTime>{},
      stages: <String, int>{},
      mistakeLessons: <String>{},
      now: now,
    );
    expect(q, isEmpty);
  });

  test('درس عدّى عليه يوم بقى مستحق', () {
    final now = DateTime(2026, 12, 29, 9);
    final q = buildReviewQueue(
      doneAt: <String, DateTime>{'python_l1': DateTime(2026, 12, 28, 21)},
      reviewedAt: <String, DateTime>{},
      stages: <String, int>{},
      mistakeLessons: <String>{},
      now: now,
    );
    expect(q.length, 1);
    expect(q.first.lessonId, 'python_l1');
    expect(q.first.slug, 'python');
    expect(q.first.reason, ReviewReason.due);
  });

  test('كل مراجعة بتطوّل المدة الجاية', () {
    expect(intervalDays(0), 1);
    expect(intervalDays(1), 3);
    expect(intervalDays(2), 7);
    expect(intervalDays(-1), 1);
    expect(intervalDays(99), 35);
  });

  test('مراجعة امبارح بتأجل الدرس', () {
    final now = DateTime(2026, 12, 29, 9);
    final q = buildReviewQueue(
      doneAt: <String, DateTime>{'css_l2': DateTime(2026, 12, 20, 9)},
      reviewedAt: <String, DateTime>{'css_l2': DateTime(2026, 12, 28, 9)},
      stages: <String, int>{'css_l2': 1},
      mistakeLessons: <String>{},
      now: now,
    );
    expect(q, isEmpty, reason: 'المرحلة ١ مدتها ٣ أيام، فمراجعة امبارح كفاية');
  });

  test('الدرس اللي فيه أخطاء بياخد الأولوية', () {
    final now = DateTime(2026, 12, 29, 9);
    final q = buildReviewQueue(
      doneAt: <String, DateTime>{
        'python_l1': DateTime(2026, 12, 20, 9),
        'java_l2': DateTime(2026, 12, 28, 9),
      },
      reviewedAt: <String, DateTime>{},
      stages: <String, int>{},
      mistakeLessons: <String>{'java_l2'},
      now: now,
    );
    expect(q.length, 2);
    expect(q.first.lessonId, 'java_l2');
    expect(q.first.reason, ReviewReason.mistakes);
  });

  test('الحد الأقصى للقايمة بيتطبق', () {
    final now = DateTime(2026, 12, 29, 9);
    final done = <String, DateTime>{};
    for (var i = 0; i < 20; i++) {
      done['go_l$i'] = DateTime(2026, 12, 1, 9);
    }
    final q = buildReviewQueue(
      doneAt: done,
      reviewedAt: <String, DateTime>{},
      stages: <String, int>{},
      mistakeLessons: <String>{},
      now: now,
      limit: 5,
    );
    expect(q.length, 5);
  });

  test('المراجعة بتتسجل لكل حساب لوحده', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await ReviewStore.markReviewed('html_l1');
    expect((await ReviewStore.reviewedAt()).containsKey('html_l1'), true);
    expect((await ReviewStore.stages())['html_l1'], 1);

    LocalAccounts.activeKey = 'user.b@example.com';
    expect((await ReviewStore.reviewedAt()).containsKey('html_l1'), false);
    expect((await ReviewStore.stages()).containsKey('html_l1'), false);
  });

  test('عدّاد المراجعة بيقرا من بيانات التقدم الحقيقية', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.c@example.com';
    final p = await SharedPreferences.getInstance();
    await p.setString(
      Progress.doneAtKey('rust_l1'),
      DateTime.now().subtract(const Duration(days: 5)).toIso8601String(),
    );
    await p.setString(Progress.doneAtKey('rust_l2'), DateTime.now().toIso8601String());
    expect(await ReviewStore.dueCount(), 1);
  });

  test('مراجعة النهارده بتدخل في النسخة الاحتياطية', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.g@example.com';
    await ReviewStore.markReviewed('php_l1');
    final json = await ProgressBackup.exportJson();
    expect(json.contains('ta3_review_at_'), true, reason: 'تاريخ المراجعة لازم يتنقل مع النسخة');
    expect(json.contains('ta3_review_n_'), true, reason: 'مرحلة المراجعة لازم تتنقل مع النسخة');
  });
}
