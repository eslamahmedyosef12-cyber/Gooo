import 'package:flutter/material.dart';

import '../features/review/review_screen.dart';

/// مفتاح تنقّل عام، عشان الضغط على إشعار «مراجعة النهارده» يفتح الشاشة
/// اللي الإشعار بيتكلم عنها بدل ما يفتح التطبيق على الرئيسية وخلاص.
class AppNav {
  AppNav._();

  static final GlobalKey<NavigatorState> key = GlobalKey<NavigatorState>();

  static void openReview() {
    final nav = key.currentState;
    if (nav == null) return;
    nav.push(MaterialPageRoute<void>(builder: (_) => const ReviewScreen()));
  }
}
