import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../core/progress.dart';

class BugHuntScreen extends StatefulWidget {
  const BugHuntScreen({super.key});
  @override
  State<BugHuntScreen> createState() => _BugHuntScreenState();
}

class _BugHuntScreenState extends State<BugHuntScreen> {
  List<Map<String, dynamic>> items = [];
  Set<String> solved = {};
  bool loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final raw = jsonDecode(await rootBundle.loadString('assets/bughunt.json')) as Map<String, dynamic>;
    final s = await Progress.solvedBugs();
    if (!mounted) return;
    setState(() {
      items = (raw['challenges'] as List).cast<Map<String, dynamic>>();
      solved = s;
      loading = false;
    });
  }

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          appBar: AppBar(title: Text('صيد الأخطاء  ·  ${solved.length}/${items.length}')),
          body: loading
              ? const Center(child: CircularProgressIndicator())
              : ListView(padding: const EdgeInsets.all(14), children: [
                  const Padding(
                    padding: EdgeInsets.only(bottom: 10),
                    child: Text('كل تحدي فيه كود فيه غلطة حقيقية. اقرأ، خمّن، واستعمل التلميحات لو احتجت.'),
                  ),
                  for (final c in items)
                    Card(
                      child: ListTile(
                        leading: Icon(solved.contains(c['id']) ? Icons.check_circle : Icons.bug_report,
                            color: solved.contains(c['id']) ? Colors.green : null),
                        title: Text(c['title'].toString()),
                        subtitle: Text(c['language'].toString()),
                        trailing: const Icon(Icons.chevron_left),
                        onTap: () async {
                          await Navigator.of(context).push(MaterialPageRoute(builder: (_) => _BugScreen(c: c)));
                          _load();
                        },
                      ),
                    ),
                ]),
        ),
      );
}

class _BugScreen extends StatefulWidget {
  const _BugScreen({required this.c});
  final Map<String, dynamic> c;
  @override
  State<_BugScreen> createState() => _BugScreenState();
}

class _BugScreenState extends State<_BugScreen> {
  int hintsShown = 0;
  int? picked;
  bool revealed = false;

  Widget _code(String code, {int? highlight}) {
    final lines = code.split('\n');
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: const Color(0xFF0B1020), borderRadius: BorderRadius.circular(12)),
      child: Directionality(
        textDirection: TextDirection.ltr,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          for (var i = 0; i < lines.length; i++)
            Container(
              color: highlight == i + 1 ? const Color(0x55FF5252) : null,
              child: Text('${(i + 1).toString().padLeft(2)}  ${lines[i]}',
                  style: const TextStyle(fontFamily: 'monospace', fontSize: 13, height: 1.5)),
            ),
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.c;
    final hints = (c['hints'] as List).cast<String>();
    final choices = (c['choices'] as List).cast<String>();
    final answer = c['answer'] as int;
    // deterministic shuffle so the right answer is not always first
    final order = List<int>.generate(choices.length, (i) => i);
    final seed = c['id'].toString().codeUnits.fold<int>(7, (a, b) => a * 31 + b);
    order.sort((a, b) => ((a * 7 + seed) % 11).compareTo((b * 7 + seed) % 11));
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        appBar: AppBar(title: Text(c['title'].toString())),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const Text('الكود المكسور', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          _code(c['broken'].toString(), highlight: revealed ? (c['bug_line'] as int) : null),
          const SizedBox(height: 6),
          Text('اللي بيحصل فعلًا لما تشغله: ${c['broken_result'] ?? ''}',
              style: const TextStyle(color: Colors.white70, fontSize: 12)),
          const SizedBox(height: 14),
          Text(c['question'].toString(), style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          for (final i in order)
            Card(
              color: !revealed
                  ? null
                  : (i == answer ? Colors.green.withValues(alpha: 0.25) : (i == picked ? Colors.red.withValues(alpha: 0.25) : null)),
              child: ListTile(
                title: Text(choices[i]),
                onTap: revealed
                    ? null
                    : () async {
                        setState(() {
                          picked = i;
                          if (i == answer) revealed = true;
                        });
                        if (i == answer) {
                          await Progress.markBugSolved(c['id'].toString());
                          await Progress.recordActivity();
                        }
                      },
              ),
            ),
          if (picked != null && picked != answer && !revealed)
            const Padding(
              padding: EdgeInsets.all(8),
              child: Text('مش دي. جرّب تاني أو افتح تلميح.', style: TextStyle(color: Colors.orange)),
            ),
          const SizedBox(height: 8),
          for (var i = 0; i < hintsShown && i < hints.length; i++)
            Card(color: Colors.amber.withValues(alpha: 0.15), child: ListTile(title: Text('تلميح ${i + 1}: ${hints[i]}'))),
          if (!revealed && hintsShown < hints.length)
            OutlinedButton.icon(
              onPressed: () => setState(() => hintsShown++),
              icon: const Icon(Icons.lightbulb_outline),
              label: Text('تلميح ${hintsShown + 1} من ${hints.length}'),
            ),
          if (!revealed)
            TextButton(
              onPressed: () => setState(() => revealed = true),
              child: const Text('اعرض الحل'),
            ),
          if (revealed) ...[
            const SizedBox(height: 10),
            const Text('الكود بعد الإصلاح', style: TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 6),
            _code(c['fixed'].toString()),
            const SizedBox(height: 6),
            Text('الناتج: ${c['expected']}', style: const TextStyle(color: Colors.greenAccent)),
            const SizedBox(height: 8),
            Text(c['why'].toString()),
          ],
        ]),
      ),
    );
  }
}
