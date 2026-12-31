import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:timezone/timezone.dart' as tz;

import 'nav.dart';
import 'review.dart';

/// Real local notifications: a daily study reminder scheduled on the device.
/// The next 14 days are scheduled as absolute instants (no timezone database needed)
/// and re-scheduled every time the app opens.
class Notifier {
  Notifier._();
  static final instance = Notifier._();
  static const _enabledKey = 'ta3_notif_enabled';
  static const _hourKey = 'ta3_notif_hour';
  static const _minKey = 'ta3_notif_min';
  final _plugin = FlutterLocalNotificationsPlugin();
  bool _ready = false;

  Future<void> _init() async {
    if (_ready) return;
    await _plugin.initialize(
      const InitializationSettings(android: AndroidInitializationSettings('@mipmap/ic_launcher')),
      onDidReceiveNotificationResponse: (response) {
        if (response.payload == 'review') AppNav.openReview();
      },
    );
    _ready = true;
  }

  static const _details = NotificationDetails(
    android: AndroidNotificationDetails(
      'ta3alam_daily', 'تذكير الدراسة اليومي',
      channelDescription: 'تذكير يومي بوقت التعلم',
      importance: Importance.high, priority: Priority.high,
    ),
  );

  Future<bool> enabled() async => (await SharedPreferences.getInstance()).getBool(_enabledKey) ?? false;

  Future<TimeOfDay> time() async {
    final p = await SharedPreferences.getInstance();
    return TimeOfDay(hour: p.getInt(_hourKey) ?? 20, minute: p.getInt(_minKey) ?? 0);
  }

  Future<bool> setEnabled(bool on, {TimeOfDay? at}) async {
    await _init();
    final p = await SharedPreferences.getInstance();
    if (at != null) {
      await p.setInt(_hourKey, at.hour);
      await p.setInt(_minKey, at.minute);
    }
    if (on) {
      final android = _plugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
      final granted = await android?.requestNotificationsPermission() ?? true;
      if (!granted) {
        await p.setBool(_enabledKey, false);
        return false;
      }
      await p.setBool(_enabledKey, true);
      await reschedule();
    } else {
      await p.setBool(_enabledKey, false);
      await _plugin.cancelAll();
    }
    return true;
  }

  /// Called on app start and after changing the time.
  Future<void> reschedule() async {
    if (!await enabled()) return;
    await _init();
    await _plugin.cancelAll();
    final t = await time();
    final now = DateTime.now();
    // عدد الدروس المستحقة النهارده من بيانات المتعلم نفسها. النص بيستخدمه
    // في أقرب إشعارين بس (النهارده وبكره)؛ الباقي نص عام عشان مفيش رقم قديم
    // يفضل معروض بعد أيام. الجدولة بتتعاد كل مرة التطبيق يتفتح.
    final due = await ReviewStore.dueCount(now: now);
    final body = reviewReminderBody(due);
    for (var i = 0; i < 14; i++) {
      var when = DateTime(now.year, now.month, now.day + i, t.hour, t.minute);
      if (!when.isAfter(now)) continue;
      await _plugin.zonedSchedule(
        100 + i,
        'وقت تعلّم 🎓',
        i <= 1 ? body : 'ربع ساعة النهارده تحافظ على سلسلتك. افتح درس واحد.',
        tz.TZDateTime.from(when.toUtc(), tz.UTC),
        _details,
        androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
        uiLocalNotificationDateInterpretation: UILocalNotificationDateInterpretation.absoluteTime,
        payload: 'review',
      );
    }
  }

  /// Shows one right now so the user can verify notifications work on this phone.
  Future<bool> showNow() async {
    await _init();
    final android = _plugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
    final granted = await android?.requestNotificationsPermission() ?? true;
    if (!granted) return false;
    await _plugin.show(1, 'تعلّم', 'الإشعارات شغالة ✅', _details);
    return true;
  }
}
