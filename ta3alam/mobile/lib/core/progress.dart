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

/// One finished exam attempt: score, how many questions, and when.
class ExamResult {
  const ExamResult(this.score, this.total, this.at);
  final int score;
  final int total;
  final DateTime at;
  bool get passed => total > 0 && score * 100 >= 80 * total;
}

/// One finished lesson with the day it was finished, for the history list.
class DoneEntry {
  const DoneEntry(this.lessonId, this.title, this.at);
  final String lessonId;
  final String title;
  final DateTime at;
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
    required this.weekCount,
    required this.weeklyGoal,
    required this.history,
    required this.courses,
    required this.badges,
    required this.activeDays,
  });
  final int totalDone;
  final int streak;
  final int bestStreak;
  final int todayCount;
  final int dailyGoal;
  final int weekCount;
  final int weeklyGoal;
  final List<DoneEntry> history;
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
  static String get _weeklyGoalKey => 'ta3_weekly_goal_${LocalAccounts.ns}';
  static String get _doneAtPrefix => 'ta3_done_at_${LocalAccounts.ns}_';

  /// The day a lesson was finished, so the history and the weekly goal can be
  /// computed from real dates instead of a counter.
  static String doneAtKey(String lessonId) => '$_doneAtPrefix$lessonId';

  /// The day a course was finished, so its certificate always shows the same date.
  static String certKey(String slug) => 'ta3_cert_${LocalAccounts.ns}_$slug';
  static String _examKey(String slug) => 'ta3_exams_${LocalAccounts.ns}_$slug';
  static String _mistakeKey(String slug) => 'ta3_mistakes_${LocalAccounts.ns}_$slug';

  /// Questions the learner answered wrong, so they can revise exactly those.
  static Future<Set<String>> mistakes(String slug) async =>
      ((await SharedPreferences.getInstance()).getStringList(_mistakeKey(slug)) ?? <String>[]).toSet();

  static Future<void> addMistakes(String slug, Iterable<String> keys) async {
    final p = await SharedPreferences.getInstance();
    final all = (p.getStringList(_mistakeKey(slug)) ?? <String>[]).toList();
    for (final k in keys) {
      if (!all.contains(k)) all.add(k);
    }
    if (all.length > 200) all.removeRange(0, all.length - 200);
    await p.setStringList(_mistakeKey(slug), all);
  }

  static Future<void> clearMistake(String slug, String key) async {
    final p = await SharedPreferences.getInstance();
    final all = (p.getStringList(_mistakeKey(slug)) ?? <String>[]).toList()..remove(key);
    await p.setStringList(_mistakeKey(slug), all);
  }

  /// Every exam attempt for one course, newest first.
  static Future<List<ExamResult>> examResults(String slug) async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getStringList(_examKey(slug)) ?? <String>[];
    final out = <ExamResult>[];
    for (final line in raw) {
      final parts = line.split('|');
      if (parts.length != 3) continue;
      final score = int.tryParse(parts[0]);
      final total = int.tryParse(parts[1]);
      final at = DateTime.tryParse(parts[2]);
      if (score == null || total == null || at == null) continue;
      out.add(ExamResult(score, total, at));
    }
    out.sort((a, b) => b.at.compareTo(a.at));
    return out;
  }

  /// Saves one exam attempt for the signed-in account, keeping the last 30.
  static Future<void> saveExamResult(String slug, int score, int total) async {
    final p = await SharedPreferences.getInstance();
    final raw = (p.getStringList(_examKey(slug)) ?? <String>[]).toList();
    raw.add('$score|$total|${DateTime.now().toIso8601String()}');
    if (raw.length > 30) raw.removeRange(0, raw.length - 30);
    await p.setStringList(_examKey(slug), raw);
  }

  /// Marks a lesson done or undone in one place: the flag, the date, the day
  /// count and the streak stay in step. Lesson screens must use this.
  static Future<void> setDone(String lessonId, bool done) async {
    final p = await SharedPreferences.getInstance();
    await p.setBool(doneKey(lessonId), done);
    if (done) {
      await p.setString(doneAtKey(lessonId), DateTime.now().toIso8601String());
      await recordActivity();
    } else {
      await p.remove(doneAtKey(lessonId));
      await recordUndo();
    }
  }

  static Future<int> weeklyGoal() async =>
      (await SharedPreferences.getInstance()).getInt(_weeklyGoalKey) ?? 5;

  static Future<void> setWeeklyGoal(int n) async =>
      (await SharedPreferences.getInstance()).setInt(_weeklyGoalKey, n);

  /// Saturday is the first day of the week here.
  static DateTime weekStart(DateTime now) {
    final d = DateTime(now.year, now.month, now.day);
    return d.subtract(Duration(days: (d.weekday + 1) % 7));
  }

  /// The day the course certificate was issued, stored once. Returns null when
  /// the course is not finished yet, so a certificate can never be shown early.
  static Future<DateTime?> certificateDateFor(String slug, {required bool complete}) async {
    final p = await SharedPreferences.getInstance();
    final existing = p.getString(certKey(slug));
    if (existing != null) {
      final d = DateTime.tryParse(existing);
      if (d != null) return d;
    }
    if (!complete) return null;
    final now = DateTime.now();
    await p.setString(certKey(slug), now.toIso8601String());
    return now;
  }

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

  /// تاريخ إتمام كل درس خلصه المتعلم فعلًا (الدرس -> التاريخ).
  /// بيتقرا من نفس المفاتيح اللي setDone بيكتبها، عشان المراجعة تتحسب من
  /// تاريخ حقيقي مش من عدّاد.
  static Future<Map<String, DateTime>> doneDates() async {
    final p = await SharedPreferences.getInstance();
    final out = <String, DateTime>{};
    for (final k in p.getKeys()) {
      if (!k.startsWith(_doneAtPrefix)) continue;
      final d = DateTime.tryParse(p.getString(k) ?? '');
      if (d != null) out[k.substring(_doneAtPrefix.length)] = d;
    }
    return out;
  }

  /// الدروس اللي فيها أسئلة اتغلطت فيها ولسه متصلّحتش، من كل المسارات.
  static Future<Set<String>> lessonsWithMistakes() async {
    final p = await SharedPreferences.getInstance();
    final prefix = 'ta3_mistakes_${LocalAccounts.ns}_';
    final out = <String>{};
    for (final k in p.getKeys()) {
      if (!k.startsWith(prefix)) continue;
      for (final item in (p.getStringList(k) ?? const <String>[])) {
        final i = item.indexOf('::');
        if (i > 0) out.add(item.substring(0, i));
      }
    }
    return out;
  }

  static Future<StatsSnapshot> load() async {
    final p = await SharedPreferences.getInstance();
    final doneIds = p.getKeys()
        .where((k) => k.startsWith(_donePrefix) && (p.getBool(k) ?? false))
        .map((k) => k.substring(_donePrefix.length))
        .toSet();
    final doneAt = <String, DateTime>{};
    for (final k in p.getKeys().where((k) => k.startsWith(_doneAtPrefix))) {
      final d = DateTime.tryParse(p.getString(k) ?? '');
      if (d != null) doneAt[k.substring(_doneAtPrefix.length)] = d;
    }
    final days = (p.getStringList(_daysKey) ?? <String>[]).toSet();
    final now = DateTime.now();
    // streak stays alive if you studied yesterday and haven't yet today
    var streak = _streakFrom(days, now);
    if (streak == 0) streak = _streakFrom(days, now.subtract(const Duration(days: 1)));
    final today = dayKey(now);
    final titles = <String, String>{};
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
            titles[l['id'].toString()] = l['title']?.toString() ?? l['id'].toString();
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
    final weekFrom = weekStart(now);
    final weekCount = doneAt.values.where((d) => !d.isBefore(weekFrom)).length;
    final history = doneAt.entries.toList()
      ..sort((a, b) => b.value.compareTo(a.value));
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
      weekCount: weekCount,
      weeklyGoal: p.getInt(_weeklyGoalKey) ?? 5,
      history: history
          .map((e) => DoneEntry(e.key, titles[e.key] ?? e.key, e.value))
          .toList(),
      courses: courses,
      badges: badges,
      activeDays: days.length,
    );
  }
}
