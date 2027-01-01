import 'package:flutter_test/flutter_test.dart';
import 'package:taalam/features/courses/notes_screen.dart';

void main() {
  final meta = <String, List<String>>{
    'l1': ['math-g5', 'درس الكسور'],
    'l2': ['science-g5', ''],
  };
  String courseName(String slug) => slug == 'math-g5' ? 'رياضيات خامسة' : 'علوم خامسة';

  test('نص الملاحظة بيبدأ بمسار ودرس', () {
    final t = noteAsText(const MapEntry('l1', 'راجع الأمثلة'), meta, courseName: courseName);
    expect(t, 'رياضيات خامسة — درس الكسور\n\nراجع الأمثلة');
  });

  test('لو اسم الدرس فاضي بيكتب اسم المسار بس', () {
    final t = noteAsText(const MapEntry('l2', 'الخلية'), meta, courseName: courseName);
    expect(t, 'علوم خامسة\n\nالخلية');
  });

  test('لو مفيش بيانات درس بيرجّع نص الملاحظة زي ما هو', () {
    final t = noteAsText(const MapEntry('l9', 'ملاحظة حرة'), meta, courseName: courseName);
    expect(t, 'ملاحظة حرة');
  });

  test('من غير دالة أسماء بيرجّع الـslug', () {
    final t = noteAsText(const MapEntry('l1', 'x'), meta);
    expect(t.startsWith('math-g5 — درس الكسور'), true);
  });
}
