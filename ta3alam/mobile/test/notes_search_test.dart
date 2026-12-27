import 'package:flutter_test/flutter_test.dart';
import 'package:taalam/features/courses/notes_screen.dart';

void main() {
  final notes = <MapEntry<String, String>>[
    const MapEntry('l1', 'الكسور العشرية محتاجة مراجعة'),
    const MapEntry('l2', 'قانون مساحة المثلث'),
    const MapEntry('l3', 'ملاحظة عن الجاذبية'),
  ];
  final meta = <String, List<String>>{
    'l1': ['math-g5', 'درس الكسور'],
    'l2': ['math-g5', 'درس المساحات'],
    'l3': ['science-g5', 'درس القوى'],
  };
  String courseName(String slug) => slug == 'math-g5' ? 'رياضيات خامسة' : 'علوم خامسة';

  test('بحث فاضي بيرجّع كل الملاحظات', () {
    expect(filterNotes(notes, meta, '').length, 3);
    expect(filterNotes(notes, meta, '   ').length, 3);
  });

  test('بحث بنص الملاحظة', () {
    final r = filterNotes(notes, meta, 'الكسور');
    expect(r.length, 1);
    expect(r.first.key, 'l1');
  });

  test('بحث باسم الدرس', () {
    final r = filterNotes(notes, meta, 'المساحات');
    expect(r.length, 1);
    expect(r.first.key, 'l2');
  });

  test('بحث باسم الكورس', () {
    final r = filterNotes(notes, meta, 'علوم', courseName: courseName);
    expect(r.length, 1);
    expect(r.first.key, 'l3');
  });

  test('بحث مش موجود بيرجّع فاضي', () {
    expect(filterNotes(notes, meta, 'كيمياء').isEmpty, true);
  });

  test('البحث مش حساس لحالة الحروف', () {
    final en = <MapEntry<String, String>>[const MapEntry('x', 'Photosynthesis note')];
    expect(filterNotes(en, const {}, 'photosynthesis').length, 1);
    expect(filterNotes(en, const {}, 'PHOTO').length, 1);
  });
}
