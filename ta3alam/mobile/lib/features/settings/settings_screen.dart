import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../core/settings.dart';
import '../../core/backup.dart';
import '../../core/notes.dart';
import '../courses/notes_screen.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});
  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  @override
  Widget build(BuildContext context) {
    final s = AppSettings.instance;
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        appBar: AppBar(title: const Text('الإعدادات')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const Text('حجم الخط', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          Text('كل النصوص في التطبيق بتكبر معاك: ${(s.fontScale * 100).round()}%',
              style: const TextStyle(color: Colors.white70)),
          Slider(
            value: s.fontScale,
            min: 0.85,
            max: 1.4,
            divisions: 11,
            label: '${(s.fontScale * 100).round()}%',
            onChanged: (v) async {
              await s.setFontScale(v);
              if (mounted) setState(() {});
            },
          ),
          Row(children: [
            Expanded(child: OutlinedButton(
              onPressed: () async { await s.setFontScale(0.9); if (mounted) setState(() {}); },
              child: const Text('أصغر'),
            )),
            const SizedBox(width: 10),
            Expanded(child: OutlinedButton(
              onPressed: () async { await s.setFontScale(1.0); if (mounted) setState(() {}); },
              child: const Text('الافتراضي'),
            )),
            const SizedBox(width: 10),
            Expanded(child: OutlinedButton(
              onPressed: () async { await s.setFontScale(1.25); if (mounted) setState(() {}); },
              child: const Text('أكبر'),
            )),
          ]),
          const SizedBox(height: 26),
          const Text('لون التطبيق', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          const SizedBox(height: 10),
          Wrap(spacing: 12, children: [
            for (var i = 0; i < AppSettings.accents.length; i++)
              ChoiceChip(
                label: Text(AppSettings.accentNames[i]),
                selected: s.accent == i,
                avatar: CircleAvatar(backgroundColor: AppSettings.accents[i], radius: 9),
                onSelected: (_) async { await s.setAccent(i); if (mounted) setState(() {}); },
              ),
          ]),
          const SizedBox(height: 26),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: s.dataSaver,
            onChanged: (v) async {
              await s.setDataSaver(v);
              if (mounted) setState(() {});
            },
            title: const Text('وضع توفير البيانات',
                style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
            subtitle: const Text(
              'بيقفل النداءات اللي بتستهلك نت: التشغيل أونلاين في المحرر ومزامنة التقدم مع السحابة.\n'
              'الدروس والمناهج المحلية والتقدم على جهازك شغالين زي ما هم.',
              style: TextStyle(height: 1.6),
            ),
          ),
          const SizedBox(height: 26),
          const Card(
            child: Padding(
              padding: EdgeInsets.all(14),
              child: Text(
                'الإعدادات دي للجهاز: بتتحفظ على الموبايل وبتفضل زي ما هي لما تسجل دخول بحساب تاني.\n'
                'الحساب نفسه (التقدم، الهدف اليومي والأسبوعي، الشهادات) بيتحفظ لكل حساب لوحده.',
                style: TextStyle(height: 1.7, fontSize: 13),
              ),
            ),
          ),
          const SizedBox(height: 26),
          const _NotesTile(),
          const SizedBox(height: 10),
          const _BackupCard(),
        ]),
      ),
    );
  }
}

/// نسخة احتياطية من التقدم: تنسخ نص واحد يرجع على أي جهاز تاني
/// بعد تسجيل الدخول بنفس الحساب. مفيش حاجة بتطلع من الجهاز غير لما
/// المتعلم نفسه يضغط.
class _BackupCard extends StatefulWidget {
  const _BackupCard();

  @override
  State<_BackupCard> createState() => _BackupCardState();
}

class _BackupCardState extends State<_BackupCard> {
  int? _items;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _count();
  }

  Future<void> _count() async {
    final n = await ProgressBackup.itemCount();
    if (!mounted) return;
    setState(() => _items = n);
  }

  Future<void> _export() async {
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _busy = true);
    try {
      final json = await ProgressBackup.exportJson();
      await Clipboard.setData(ClipboardData(text: json));
      if (!mounted) return;
      setState(() => _busy = false);
      messenger.showSnackBar(const SnackBar(
        content: Text('نسخة تقدمك اتنسخت للحافظة. الصقها في ملاحظة أو ابعتها لنفسك، وارجعها من «استرجع من الحافظة».'),
        duration: Duration(seconds: 6),
      ));
    } catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      messenger.showSnackBar(SnackBar(content: Text('مقدرتش أجهز النسخة: $e')));
    }
  }

  Future<void> _restore() async {
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _busy = true);
    String raw = '';
    try {
      final data = await Clipboard.getData('text/plain');
      raw = data?.text ?? '';
    } catch (_) {
      raw = '';
    }
    if (!mounted) return;
    if (raw.trim().isEmpty) {
      setState(() => _busy = false);
      messenger.showSnackBar(const SnackBar(content: Text('الحافظة فاضية — انسخ نص النسخة الأول.')));
      return;
    }
    setState(() => _busy = false);
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('استرجاع النسخة'),
        content: const Text('ده هيضيف أو يستبدل تقدم الحساب الحالي باللي في النسخة. تحب نكمل؟'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('إلغاء')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('استرجع')),
        ],
      ),
    );
    if (ok != true) return;
    setState(() => _busy = true);
    try {
      final n = await ProgressBackup.importJson(raw);
      if (!mounted) return;
      setState(() => _busy = false);
      await _count();
      messenger.showSnackBar(SnackBar(content: Text('تم استرجاع $n عنصر من تقدمك.')));
    } on FormatException catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    } catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      messenger.showSnackBar(SnackBar(content: Text('الاسترجاع فشل: $e')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('نسخة احتياطية من تقدمك',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Text(
            _items == null
                ? 'بنجهز العدد…'
                : 'عندك $_items عنصر تقدم محفوظ على الجهاز (دروس، امتحانات، أخطاء، ملاحظات).',
            style: const TextStyle(color: Colors.white70, fontSize: 13, height: 1.7),
          ),
          const SizedBox(height: 12),
          Row(children: [
            Expanded(
              child: FilledButton.icon(
                onPressed: _busy ? null : _export,
                icon: const Icon(Icons.copy_all_outlined),
                label: const Text('انسخ نسخة'),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: OutlinedButton.icon(
                onPressed: _busy ? null : _restore,
                icon: const Icon(Icons.restore),
                label: const Text('استرجع من الحافظة'),
              ),
            ),
          ]),
        ]),
      ),
    );
  }
}

/// مدخل «ملاحظاتي»: بيعرض عدد الملاحظات ويفتح الشاشة.
class _NotesTile extends StatefulWidget {
  const _NotesTile();
  @override
  State<_NotesTile> createState() => _NotesTileState();
}

class _NotesTileState extends State<_NotesTile> {
  int? _count;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final n = await LessonNotes.count();
    if (!mounted) return;
    setState(() => _count = n);
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
        leading: const CircleAvatar(child: Icon(Icons.sticky_note_2_outlined)),
        title: const Text('ملاحظاتي', style: TextStyle(fontWeight: FontWeight.bold)),
        subtitle: Text(_count == null
            ? 'بنجهز العدد…'
            : (_count == 0 ? 'لسه مفيش ملاحظات — اكتب في أي درس' : '$_count ملاحظة على دروس مختلفة')),
        trailing: const Icon(Icons.chevron_left),
        onTap: () async {
          await Navigator.push(context,
              MaterialPageRoute(builder: (_) => const NotesScreen()));
          _load();
        },
      ),
    );
  }
}
