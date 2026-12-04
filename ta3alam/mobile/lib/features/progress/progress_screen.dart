import 'package:flutter/material.dart';
import '../../core/progress.dart';
import '../courses/course_repository.dart';
import '../about/about_screen.dart';
import '../../core/notifications.dart';

class ProgressScreen extends StatefulWidget {
  const ProgressScreen({super.key});
  @override
  State<ProgressScreen> createState() => _ProgressScreenState();
}

class _ProgressScreenState extends State<ProgressScreen> {
  late Future<StatsSnapshot> _future;

  @override
  void initState() {
    super.initState();
    _future = Progress.load();
  }

  void _reload() => setState(() => _future = Progress.load());

  Future<void> _pickGoal(int current) async {
    final v = await showDialog<int>(
      context: context,
      builder: (ctx) => Directionality(
        textDirection: TextDirection.rtl,
        child: SimpleDialog(
          title: const Text('هدفك اليومي (دروس في اليوم)'),
          children: [
            for (final n in [1, 2, 3, 5])
              SimpleDialogOption(
                onPressed: () => Navigator.pop(ctx, n),
                child: Text(n == current ? '$n  ✓' : '$n'),
              ),
          ],
        ),
      ),
    );
    if (v != null) {
      await Progress.setDailyGoal(v);
      _reload();
    }
  }

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          appBar: AppBar(
            title: const Text('تقدمي'),
            actions: [
              IconButton(
                tooltip: 'تحديث',
                onPressed: _reload,
                icon: const Icon(Icons.refresh),
              ),
              IconButton(
                tooltip: 'عن التطبيق',
                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const AboutScreen())),
                icon: const Icon(Icons.info_outline),
              ),
            ],
          ),
          body: FutureBuilder<StatsSnapshot>(
            future: _future,
            builder: (context, snap) {
              if (!snap.hasData) return const Center(child: CircularProgressIndicator());
              final s = snap.data!;
              final goalDone = s.todayCount >= s.dailyGoal;
              return RefreshIndicator(
                onRefresh: () async => _reload(),
                child: ListView(padding: const EdgeInsets.all(16), children: [
                  Row(children: [
                    Expanded(child: _StatCard(emoji: '🔥', value: '${s.streak}', label: 'أيام متتالية')),
                    const SizedBox(width: 10),
                    Expanded(child: _StatCard(emoji: '✅', value: '${s.totalDone}', label: 'درس مكتمل')),
                    const SizedBox(width: 10),
                    Expanded(child: _StatCard(emoji: '🏆', value: '${s.bestStreak}', label: 'أفضل سلسلة')),
                  ]),
                  const SizedBox(height: 14),
                  Card(
                    child: ListTile(
                      leading: Icon(goalDone ? Icons.check_circle : Icons.flag, color: goalDone ? Colors.green : null),
                      title: Text('هدف اليوم: ${s.todayCount} / ${s.dailyGoal} درس'),
                      subtitle: LinearProgressIndicator(value: (s.todayCount / s.dailyGoal).clamp(0.0, 1.0)),
                      trailing: TextButton(onPressed: () => _pickGoal(s.dailyGoal), child: const Text('غيّر')),
                    ),
                  ),
                  const SizedBox(height: 8),
                  const _ReminderCard(),
                  const SizedBox(height: 18),
                  const Text('تقدمك في المسارات', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  for (final c in s.courses.where((c) => c.done > 0 || c.slug == 'python' || c.slug == 'html' || c.slug == 'javascript' || c.slug == 'css'))
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 6),
                      child: Row(children: [
                        Text(CourseRepository.icon(c.slug), style: const TextStyle(fontSize: 22)),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            Text('${CourseRepository.name(c.slug)}  ·  ${c.done}/${c.total}'),
                            const SizedBox(height: 4),
                            LinearProgressIndicator(value: c.fraction),
                          ]),
                        ),
                      ]),
                    ),
                  const SizedBox(height: 18),
                  const Text('الأوسمة', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  GridView.count(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    crossAxisCount: 3,
                    mainAxisSpacing: 10,
                    crossAxisSpacing: 10,
                    childAspectRatio: 0.9,
                    children: [
                      for (final b in s.badges)
                        InkWell(
                          onTap: () => ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text(b.earned ? '${b.title}: حصلت عليه ✓' : '${b.title}: ${b.how}')),
                          ),
                          child: Opacity(
                            opacity: b.earned ? 1 : 0.35,
                            child: Card(
                              child: Padding(
                                padding: const EdgeInsets.all(8),
                                child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
                                  Text(b.emoji, style: const TextStyle(fontSize: 30)),
                                  const SizedBox(height: 6),
                                  Text(b.title, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12)),
                                ]),
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Text('أيام النشاط الكلية: ${s.activeDays}', style: const TextStyle(color: Colors.white60)),
                ]),
              );
            },
          ),
        ),
      );
}

class _StatCard extends StatelessWidget {
  const _StatCard({required this.emoji, required this.value, required this.label});
  final String emoji;
  final String value;
  final String label;
  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 14),
          child: Column(children: [
            Text(emoji, style: const TextStyle(fontSize: 26)),
            Text(value, style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
            Text(label, style: const TextStyle(fontSize: 12)),
          ]),
        ),
      );
}

class _ReminderCard extends StatefulWidget {
  const _ReminderCard();
  @override
  State<_ReminderCard> createState() => _ReminderCardState();
}

class _ReminderCardState extends State<_ReminderCard> {
  bool on = false;
  TimeOfDay at = const TimeOfDay(hour: 20, minute: 0);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final e = await Notifier.instance.enabled();
    final t = await Notifier.instance.time();
    if (!mounted) return;
    setState(() {
      on = e;
      at = t;
    });
  }

  void _msg(String m) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  @override
  Widget build(BuildContext context) => Card(
        child: Column(children: [
          SwitchListTile(
            title: const Text('تذكير يومي بالمذاكرة'),
            subtitle: Text('كل يوم الساعة ${at.format(context)}'),
            value: on,
            onChanged: (v) async {
              final ok = await Notifier.instance.setEnabled(v);
              if (!ok) _msg('لازم تسمح بالإشعارات من إعدادات الموبايل');
              await _load();
            },
          ),
          Row(mainAxisAlignment: MainAxisAlignment.spaceEvenly, children: [
            TextButton(
              onPressed: () async {
                final t = await showTimePicker(context: context, initialTime: at);
                if (t == null) return;
                await Notifier.instance.setEnabled(on, at: t);
                await _load();
              },
              child: const Text('غيّر الوقت'),
            ),
            TextButton(
              onPressed: () async {
                final ok = await Notifier.instance.showNow();
                if (!ok) _msg('الإشعارات مش مسموحة');
              },
              child: const Text('جرّب إشعار الآن'),
            ),
          ]),
        ]),
      );
}
