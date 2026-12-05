import 'package:flutter/material.dart';
import '../../core/settings.dart';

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
        ]),
      ),
    );
  }
}
