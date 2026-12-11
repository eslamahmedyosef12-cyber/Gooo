import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:taalam/core/local_accounts.dart';
import 'package:taalam/core/progress.dart';

// Real behaviour checks for progress ownership.
//
// These exist because of a real bug: lesson completion used to be stored under
// a device-wide key while the progress screen and cloud sync read per-account
// keys, so the counter showed zero and sync pushed nothing. If someone ever
// writes a completion key without the account namespace, these tests fail.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('lesson completion belongs to the signed-in account, not the device',
      () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    final p = await SharedPreferences.getInstance();

    LocalAccounts.activeKey = 'user.a@example.com';
    await p.setBool(Progress.doneKey('python_l1'), true);
    var a = await Progress.load();
    expect(a.totalDone, 1, reason: 'account A sees its own completed lesson');

    LocalAccounts.activeKey = 'user.b@example.com';
    final b = await Progress.load();
    expect(b.totalDone, 0,
        reason: 'a second account on the same device must not see A progress');

    LocalAccounts.activeKey = 'user.a@example.com';
    a = await Progress.load();
    expect(a.totalDone, 1, reason: 'account A keeps its progress after re-login');
  });

  test('a legacy device-wide key moves into the current account once',
      () async {
    SharedPreferences.setMockInitialValues(<String, Object>{
      'taalam_done_python_l1': true,
    });
    LocalAccounts.activeKey = 'user.a@example.com';
    await LocalAccounts.migrateLegacy();

    final p = await SharedPreferences.getInstance();
    expect(p.getBool('taalam_done_user.a@example.com_python_l1'), true);
    expect(p.getBool('taalam_done_python_l1'), isNull,
        reason: 'the device-wide key must not stay behind for the next account');

    final a = await Progress.load();
    expect(a.totalDone, 1);
  });

  test('the daily counter and the daily goal belong to the account', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    final p = await SharedPreferences.getInstance();

    LocalAccounts.activeKey = 'user.a@example.com';
    await p.setBool(Progress.doneKey('python_l1'), true);
    await Progress.recordActivity();
    await Progress.setDailyGoal(3);
    var a = await Progress.load();
    expect(a.todayCount, 1, reason: 'A finished one lesson today');
    expect(a.dailyGoal, 3);
    expect(a.streak, 1);
    expect(a.bestStreak, 1);

    LocalAccounts.activeKey = 'user.b@example.com';
    final b = await Progress.load();
    expect(b.todayCount, 0,
        reason: "a second account must not inherit today's count from the device");
    expect(b.dailyGoal, 1, reason: 'the goal is a per-account setting');
    expect(b.streak, 0, reason: 'no study days of its own yet');
    expect(b.bestStreak, 0);

    LocalAccounts.activeKey = 'user.a@example.com';
    a = await Progress.load();
    expect(a.todayCount, 1, reason: 'A keeps its own count after re-login');
    expect(a.dailyGoal, 3);
  });

  test('a legacy device-wide daily count moves only into an account with lessons',
      () async {
    final today = Progress.dayKey(DateTime.now());
    SharedPreferences.setMockInitialValues(<String, Object>{'ta3_count_$today': 2});
    final p = await SharedPreferences.getInstance();

    LocalAccounts.activeKey = 'user.b@example.com';
    var b = await Progress.load();
    expect(b.todayCount, 0,
        reason: 'a brand-new account must not inherit the old device count');

    LocalAccounts.activeKey = 'user.a@example.com';
    await p.setBool(Progress.doneKey('python_l1'), true);
    final a = await Progress.load();
    expect(a.todayCount, 2, reason: 'the account that has the lessons keeps the count');
  });

  test('finishing a lesson records its date, the week count and the history', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await Progress.setDone('python_l1', true);

    var a = await Progress.load();
    expect(a.history.length, 1, reason: 'the finished lesson is in the history');
    expect(a.history.first.lessonId, 'python_l1');
    expect(a.history.first.at.difference(DateTime.now()).inMinutes.abs() < 2, true,
        reason: 'the history keeps the real completion time');
    expect(a.weekCount, 1, reason: 'one lesson this week');
    expect(a.weeklyGoal, 5);

    await Progress.setWeeklyGoal(7);
    a = await Progress.load();
    expect(a.weeklyGoal, 7);

    await Progress.setDone('python_l1', false);
    a = await Progress.load();
    expect(a.history, isEmpty, reason: 'un-marking removes the entry, not just the flag');
    expect(a.weekCount, 0);

    LocalAccounts.activeKey = 'user.b@example.com';
    final b = await Progress.load();
    expect(b.history, isEmpty, reason: 'history is per account');
    expect(b.weeklyGoal, 5, reason: 'the weekly goal is per account too');
  });

  test('the certificate date is stored once and only for a finished course', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';

    expect(await Progress.certificateDateFor('python', complete: false), isNull,
        reason: 'an unfinished course must not get a certificate date');

    final first = await Progress.certificateDateFor('python', complete: true);
    expect(first, isNotNull);
    final again = await Progress.certificateDateFor('python', complete: true);
    expect(again!.toIso8601String(), first!.toIso8601String(),
        reason: 'the certificate keeps the day it was issued');

    LocalAccounts.activeKey = 'user.b@example.com';
    expect(await Progress.certificateDateFor('python', complete: false), isNull,
        reason: 'another account does not inherit the certificate');
  });

  test('exam results are saved per account and keep the pass mark', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await Progress.saveExamResult('css', 17, 20);
    await Progress.saveExamResult('css', 9, 20);

    final a = await Progress.examResults('css');
    expect(a.length, 2);
    expect(a.first.score, 9, reason: 'newest attempt comes first');
    expect(a.first.passed, false, reason: '9 of 20 is under 80%');
    expect(a.last.passed, true, reason: '17 of 20 is over 80%');

    LocalAccounts.activeKey = 'user.b@example.com';
    expect(await Progress.examResults('css'), isEmpty,
        reason: 'another account does not inherit exam results');
  });

  test('wrong exam answers are kept per account and can be cleared', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalAccounts.activeKey = 'user.a@example.com';
    await Progress.addMistakes('css', ['css_l1::11', 'css_l2::22']);
    await Progress.addMistakes('css', ['css_l1::11', 'css_l3::33']);
    var m = await Progress.mistakes('css');
    expect(m.length, 3, reason: 'the same question is not stored twice');
    await Progress.clearMistake('css', 'css_l1::11');
    m = await Progress.mistakes('css');
    expect(m.contains('css_l1::11'), false);

    LocalAccounts.activeKey = 'user.b@example.com';
    expect(await Progress.mistakes('css'), isEmpty,
        reason: 'mistakes belong to the account that made them');
  });
}
