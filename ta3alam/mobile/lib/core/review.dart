import 'package:shared_preferences/shared_preferences.dart';

import 'local_accounts.dart';
import 'progress.dart';

/// سبب دخول الدرس في «مراجعة النهارده».
enum ReviewReason { mistakes, due }

/// درس مستحق للمراجعة، مبني على بيانات المتعلم الحقيقية: تاريخ إتمام الدرس،
/// وتاريخ آخر مراجعة، وعدد المراجعات اللي خلصها، والأخطاء اللي لسه متصلّحتش.
class ReviewEntry {
  const ReviewEntry({
    required this.slug,
    required this.lessonId,
    required this.reason,
    required this.daysSince,
    required this.stage,
  });

  /// مسار الدرس (python, css, ...).
  final String slug;

  /// معرّف الدرس زي ما هو في ملفات المناهج.
  final String lessonId;

  final ReviewReason reason;

  /// كام يوم عدّوا من آخر مرة ذاكر أو راجع فيها الدرس.
  final int daysSince;

  /// عدد المراجعات اللي خلصها المتعلم في الدرس ده (0 = أول مراجعة).
  final int stage;

  /// المدة اللي بعدها الدرس يبقى مستحق تاني.
  int get nextIntervalDays => intervalDays(stage);
}

/// مسافات المراجعة بالأيام: أول مراجعة بعد يوم، وبعدها ٣ و٧ و١٦ و٣٥.
/// الدرس اللي بيتراجع بانتظام بيبعد عن القايمة بدل ما يفضل فيها كل يوم.
const List<int> reviewIntervals = <int>[1, 3, 7, 16, 35];

/// المدة المستحقة للمرحلة [stage].
int intervalDays(int stage) {
  if (stage < 0) return reviewIntervals.first;
  if (stage >= reviewIntervals.length) return reviewIntervals.last;
  return reviewIntervals[stage];
}

/// اسم المسار من معرّف الدرس (مثال: python_l3 -> python).
String slugOfLesson(String lessonId) {
  final i = lessonId.lastIndexOf('_l');
  if (i > 0) return lessonId.substring(0, i);
  final j = lessonId.indexOf('_');
  return j > 0 ? lessonId.substring(0, j) : lessonId;
}

/// نص إشعار التذكير اليومي. بيتغير لما يكون فيه دروس مستحقة للمراجعة،
/// والرقم جاي من بيانات المتعلم نفسها (مش رقم ثابت).
String reviewReminderBody(int due) {
  if (due <= 0) return 'ربع ساعة النهارده تحافظ على سلسلتك. افتح درس واحد.';
  if (due == 1) return 'درس واحد مستحق للمراجعة النهارده. افتح «مراجعة النهارده» وخلصه.';
  if (due == 2) return 'درسين مستحقين للمراجعة النهارده. افتح «مراجعة النهارده» وخلصهم.';
  if (due <= 10) return '$due دروس مستحقة للمراجعة النهارده. افتح «مراجعة النهارده» وابدأ بأول واحد.';
  return '$due درس مستحق للمراجعة النهارده. ابدأ بأول واحد والباقي على مدار الأسبوع.';
}

/// عدد الأيام الكاملة بين تاريخين، من غير تأثير الساعة.
int daysBetween(DateTime from, DateTime to) {
  final a = DateTime(from.year, from.month, from.day);
  final b = DateTime(to.year, to.month, to.day);
  return b.difference(a).inDays;
}

/// يبني قايمة مراجعة النهارده من بيانات المتعلم الحقيقية.
///
/// [doneAt]: الدرس -> تاريخ إتمامه.
/// [reviewedAt]: الدرس -> تاريخ آخر مراجعة.
/// [stages]: الدرس -> عدد المراجعات اللي خلصها.
/// [mistakeLessons]: دروس فيها أسئلة اتغلطت ولسه متصلّحتش.
///
/// الدرس اللي فيه أخطاء لسه متصلّحتش بييجي الأول مهما كان تاريخه، لأنه محتاج
/// تصحيح فعلي؛ وبعده الدروس اللي عدّت مدتها، الأقدم أولًا.
List<ReviewEntry> buildReviewQueue({
  required Map<String, DateTime> doneAt,
  required Map<String, DateTime> reviewedAt,
  required Map<String, int> stages,
  required Set<String> mistakeLessons,
  required DateTime now,
  int limit = 12,
}) {
  final out = <ReviewEntry>[];
  for (final entry in doneAt.entries) {
    final lessonId = entry.key;
    if (lessonId.isEmpty) continue;
    final finished = entry.value;
    final reviewed = reviewedAt[lessonId];
    final base = reviewed != null && reviewed.isAfter(finished) ? reviewed : finished;
    final since = daysBetween(base, now);
    final stage = stages[lessonId] ?? 0;
    final hasMistake = mistakeLessons.contains(lessonId);
    if (!hasMistake && since < intervalDays(stage)) continue;
    out.add(ReviewEntry(
      slug: slugOfLesson(lessonId),
      lessonId: lessonId,
      reason: hasMistake ? ReviewReason.mistakes : ReviewReason.due,
      daysSince: since < 0 ? 0 : since,
      stage: stage,
    ));
  }
  out.sort((a, b) {
    if (a.reason != b.reason) {
      return a.reason == ReviewReason.mistakes ? -1 : 1;
    }
    return b.daysSince.compareTo(a.daysSince);
  });
  if (limit > 0 && out.length > limit) return out.sublist(0, limit);
  return out;
}

/// حفظ مراجعات المتعلم على الجهاز، لكل حساب لوحده زي باقي التقدم.
class ReviewStore {
  ReviewStore._();

  static String get _reviewedPrefix => 'ta3_review_at_${LocalAccounts.ns}_';
  static String get _stagePrefix => 'ta3_review_n_${LocalAccounts.ns}_';

  static String reviewedKey(String lessonId) => '$_reviewedPrefix$lessonId';
  static String stageKey(String lessonId) => '$_stagePrefix$lessonId';

  /// تاريخ آخر مراجعة لكل درس.
  static Future<Map<String, DateTime>> reviewedAt() async {
    final p = await SharedPreferences.getInstance();
    final out = <String, DateTime>{};
    for (final k in p.getKeys()) {
      if (!k.startsWith(_reviewedPrefix)) continue;
      final d = DateTime.tryParse(p.getString(k) ?? '');
      if (d != null) out[k.substring(_reviewedPrefix.length)] = d;
    }
    return out;
  }

  /// عدد المراجعات اللي خلصها المتعلم في كل درس.
  static Future<Map<String, int>> stages() async {
    final p = await SharedPreferences.getInstance();
    final out = <String, int>{};
    for (final k in p.getKeys()) {
      if (!k.startsWith(_stagePrefix)) continue;
      out[k.substring(_stagePrefix.length)] = p.getInt(k) ?? 0;
    }
    return out;
  }

  /// تسجيل إن المتعلم خلّص مراجعة الدرس: التاريخ يتسجل والمرحلة تزيد واحدة.
  static Future<void> markReviewed(String lessonId) async {
    if (lessonId.isEmpty) return;
    final p = await SharedPreferences.getInstance();
    await p.setString(reviewedKey(lessonId), DateTime.now().toIso8601String());
    await p.setInt(stageKey(lessonId), (p.getInt(stageKey(lessonId)) ?? 0) + 1);
  }

  /// كل دروس مراجعة النهارده. بيتقرا من بيانات محفوظة على الجهاز بس،
  /// من غير تحميل أي ملف مناهج.
  static Future<List<ReviewEntry>> queue({DateTime? now}) async {
    final doneAt = await Progress.doneDates();
    if (doneAt.isEmpty) return const <ReviewEntry>[];
    return buildReviewQueue(
      doneAt: doneAt,
      reviewedAt: await reviewedAt(),
      stages: await stages(),
      mistakeLessons: await Progress.lessonsWithMistakes(),
      now: now ?? DateTime.now(),
    );
  }

  /// عدد دروس مراجعة النهارده، لبطاقة الرئيسية.
  static Future<int> dueCount({DateTime? now}) async {
    final doneAt = await Progress.doneDates();
    if (doneAt.isEmpty) return 0;
    final all = buildReviewQueue(
      doneAt: doneAt,
      reviewedAt: await reviewedAt(),
      stages: await stages(),
      mistakeLessons: await Progress.lessonsWithMistakes(),
      now: now ?? DateTime.now(),
      limit: 0,
    );
    return all.length;
  }
}
