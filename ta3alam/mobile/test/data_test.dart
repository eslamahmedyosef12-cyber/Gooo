import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('every course json parses and has lessons', () {
    final dir = Directory('assets/courses');
    var n = 0;
    for (final f in dir.listSync().whereType<File>().where((f) => f.path.endsWith('.json') && !f.path.endsWith('catalog.json'))) {
      final d = jsonDecode(f.readAsStringSync()) as Map<String, dynamic>;
      for (final m in d['modules'] as List) {
        expect((m['lessons'] as List).isNotEmpty, true, reason: f.path);
        n += (m['lessons'] as List).length;
      }
    }
    expect(n, greaterThan(300));
  });
}
