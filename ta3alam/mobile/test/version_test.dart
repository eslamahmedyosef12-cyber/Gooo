import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:taalam/core/updater.dart';

void main() {
  test('appVersion matches pubspec version', () {
    final pubspec = File('pubspec.yaml').readAsStringSync();
    final match = RegExp(r'^version:\s*([0-9]+\.[0-9]+\.[0-9]+)', multiLine: true)
        .firstMatch(pubspec);
    expect(match, isNotNull, reason: 'pubspec has no version line');
    expect(appVersion, match!.group(1),
        reason: 'updater.dart appVersion is out of sync with pubspec.yaml');
  });

  test('version comparison picks the newer build', () {
    expect(Updater.isNewer('0.7.1', '0.7.0'), true);
    expect(Updater.isNewer('0.8.0', '0.7.9'), true);
    expect(Updater.isNewer('1.0.0', '0.9.9'), true);
    expect(Updater.isNewer('0.7.0', '0.7.0'), false);
    expect(Updater.isNewer('0.6.9', '0.7.0'), false);
  });
}
