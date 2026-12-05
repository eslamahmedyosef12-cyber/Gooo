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
}
