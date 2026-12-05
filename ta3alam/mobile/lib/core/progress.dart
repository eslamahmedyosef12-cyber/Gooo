import 'package:shared_preferences/shared_preferences.dart';
import 'local_accounts.dart';
import '../features/courses/course_repository.dart';

/// Real progress tracking computed from what the learner actually completed.
/// Everything is stored on the device (and lesson completion is also synced online by Cloud).
class CourseProgress {
  CourseProgress(this.slug, this.done, this.total);
  final String slug;
  final int done;
  final int total;
  double get fraction => total == 0 ? 0 : done / total;
}

class Badge {
  const Badge(this.id, this.emoji, this.title, this.how, this.earned);
  final String id;
  final String emoji;
  final String title;
  final String how;
  final bool earned;
}

class StatsSnapshot {
  StatsSnapshot({
    required this.totalDone,
    required this.streak,
    required this.bestStreak,
    required this.todayCount,
    required this.dailyGoal,
    required this.courses,
    required this.badges,
    required this.activeDays,
  });
  final int totalDone;
  final int streak;
  final int bestStreak;
  final int todayCount;
  final int dailyGoal;
  final List<CourseProgress> courses;
  final List<Badge> badges;
  final int activeDays;
}

class Progress {
  Progress._();
  static String get _donePrefix => 'taalam_done_${LocalAccounts.ns}_';

  /// Per-account storage key for one lesson. Every reader and writer of
  /// lesson completion must use this, or progress silently belongs to the
  /// device instead of the account.
  static String doneKey(String lessonId) => '$_donePrefix$lessonId';
  static String get _daysKey => 'ta3_active_days_${LocalAccounts.ns}';
  static String get _goalKey => 'ta3_daily_goal_${LocalAccounts.ns}';
  static const _legacyGoalKey = 'ta3_daily_goal';

  /// One account's count of lessons finished on a given day.
  static String _countKey(String day) => 'ta3_count_${LocalAccounts.ns}_$day';

  /// Old builds counted the day in a single device-wide key, so a second
  /// account on the same phone inherited the first account's number.
  static String _legacyCountKey(String day) => 'ta3_count_$day';
  static String get _bugKey => 'ta3_bug_solved_${LocalAccounts.ns}';

  static String dayKey(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  /// Call when the learner marks a lesson done (not when un-marking).
  static Future<void> recordActivity() async {
    final p = await SharedPreferences.getInstance();
    final days = (p.getStringList(_daysKey) ?? <String>[]).toList();
    final today = dayKey(DateTime.now());
    if (!days.contains(today)) {
      days.add(today);
      await p.setStringList(_daysKey, days);
    }
    final countKey = _countKey(today);
    await p.setInt(countKey, (p.getInt(countKey) ?? 0) + 1);
  }

  static Future<void> recordUndo() async {
    final p = await SharedPreferences.getInstance();
    final countKey = _countKey(dayKey(DateTime.now()));
    final c = p.getInt(countKey) ?? 0;
    if (c > 0) await p.setInt(countKey, c - 1);
  }

  static Future<int> dailyGoal() async {
    final p = await SharedPreferences.getInstance();
    final mine = p.getInt(_goalKey);
    if (mine != null) return mine;
    final legacy = p.getInt(_legacyGoalKey);
    if (legacy != null) {
      // Move the old device-wide goal to the first account that reads it, then
      // drop it so the next account starts from the default.
      await p.setInt(_goalKey, legacy);
      await p.remove(_legacyGoalKey);
      return legacy;
    }
    return 1;
  }

  /// The day's count for this account, migrating an old device-wide count once
  /// and only into an account that has lessons of its own.
  static Future<int> _dayCount(SharedPreferences p, String day, {required bool hasOwnWork}) async {
    final key = _countKey(day);
    final mine = p.getInt(key);
    if (mine != null) return mine;
    final legacy = p.getInt(_legacyCountKey(day));
    if (legacy != null && hasOwnWork) {
      await p.setInt(key, legacy);
      return legacy;
    }
    return 0;
  }

  static Future<void> setDailyGoal(int n) async =>
      (await SharedPreferences.getInstance()).setInt(_goalKey, n);

  static Future<Set<String>> solvedBugs() async =>
      ((await SharedPreferences.getInstance()).getStringList(_bugKey) ?? <String>[]).toSet();

  static Future<void> markBugSolved(String id) async {
    final p = await SharedPreferences.getInstance();
    final s = (p.getStringList(_bugKey) ?? <String>[]).toSet()..add(id);
    await p.setStringList(_bugKey, s.toList());
  }

  static int _streakFrom(Set<String> days, DateTime from) {
    var n = 0;
    var d = DateTime(from.year, from.month, from.day);
    while (days.contains(dayKey(d))) {
      n++;
      d = d.subtract(const Duration(days: 1));
      d = DateTime(d.year, d.month, d.day);
    }
    return n;
  }

  static int bestStreak(Set<String> days) {
    final sorted = days.toList()..sort();
    var best = 0;
    var run = 0;
    DateTime? prev;
    for (final s in sorted) {
      final parts = s.split('-');
      final d = DateTime(int.parse(parts[0]), int.parse(parts[1]), int.parse(parts[2]));
      if (prev != null && DateTime(prev.year, prev.month, prev.day + 1) == d) {
        run++;
      } else {
        run = 1;
      }
      if (run > best) best = run;
      prev = d;
    }
    return best;
  }

  static Future<StatsSnapshot> load() async {
    final p = await SharedPreferences.getInstance();
    final doneIds = p.getKeys()
        .where((k) => k.startsWith(_donePrefix) && (p.getBool(k) ?? false))
        .map((k) => k.substring(_donePrefix.length))
        .toSet();
    final days = (p.getStringList(_daysKey) ?? <String>[]).toSet();
    final now = DateTime.now();
    // streak stays alive if you studied yesterday and haven't yet today
    var streak = _streakFrom(days, now);
    if (streak == 0) streak = _streakFrom(days, now.subtract(const Duration(days: 1)));
    final today = dayKey(now);
    final courses = <CourseProgress>[];
    var fullCourses = 0;
    var anyModuleDone = false;
    for (final slug in CourseRepository.slugs) {
      try {
        final c = await CourseRepository.loadCourse(slug);
        var total = 0;
        var done = 0;
        for (final m in (c['modules'] as List)) {
          var mTotal = 0;
          var mDone = 0;
          for (final l in (m['lessons'] as List)) {
            total++;
            mTotal++;
            if (doneIds.contains(l['id'].toString())) {
              done++;
              mDone++;
            }
          }
          if (mTotal > 0 && mDone == mTotal) anyModuleDone = true;
        }
        if (total > 0 && done == total) fullCourses++;
        courses.add(CourseProgress(slug, done, total));
      } catch (_) {}
    }
    final bugs = (p.getStringList(_bugKey) ?? <String>[]).length;
    final best = bestStreak(days);
    final badges = <Badge>[
      Badge('first', '🌱', 'أول خطوة', 'أكمل درسك الأول', doneIds.isNotEmpty),
      Badge('ten', '📚', 'عشرة دروس', 'أكمل 10 دروس', doneIds.length >= 10),
      Badge('fifty', '🏅', 'خمسون درسًا', 'أكمل 50 درسًا', doneIds.length >= 50),
      Badge('streak3', '🔥', 'ثلاثة أيام متتالية', 'ذاكر 3 أيام ورا بعض', best >= 3),
      Badge('streak7', '⚡', 'أسبوع كامل', 'ذاكر 7 أيام ورا بعض', best >= 7),
      Badge('module', '🧩', 'وحدة كاملة', 'أنهِ كل دروس وحدة واحدة', anyModuleDone),
      Badge('course', '🎓', 'خريج مسار', 'أنهِ كل دروس مسار كامل', fullCourses > 0),
      Badge('bug1', '🐞', 'صائد أخطاء', 'حل تحدي Bug Hunt واحد', bugs >= 1),
      Badge('bug5', '🕷️', 'خبير تصحيح', 'حل 5 تحديات Bug Hunt', bugs >= 5),
    ];
    return StatsSnapshot(
      totalDone: doneIds.length,
      streak: streak,
      bestStreak: best,
      todayCount: await _dayCount(p, today, hasOwnWork: doneIds.isNotEmpty),
      dailyGoal: await dailyGoal(),
      courses: courses,
      badges: badges,
      activeDays: days.length,
    );
  }
}
