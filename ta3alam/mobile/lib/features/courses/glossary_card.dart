import 'package:flutter/material.dart';

/// قاموس الكلمات الإنجليزية اللي بتظهر في الدرس أو المسار: النطق بالعربي
/// والمعنى بالعامية، علشان الطالب اللي مش عارف إنجليزي يفهم كل كلمة.
class GlossaryCard extends StatelessWidget {
  const GlossaryCard({super.key, required this.entries, this.title, this.note});

  final List entries;
  final String? title;
  final String? note;

  @override
  Widget build(BuildContext context) {
    final items = entries.whereType<Map>().toList();
    if (items.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            const Icon(Icons.translate, size: 20),
            const SizedBox(width: 8),
            Text(title ?? 'قاموس الكلمات في الدرس',
                style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          ]),
          if ((note ?? '').isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(note!, style: const TextStyle(fontSize: 12.5, height: 1.5, color: Colors.white70)),
            ),
          const SizedBox(height: 10),
          ...items.map((raw) {
            final item = Map<String, dynamic>.from(raw);
            return Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(children: [
                      Text((item['term'] ?? '').toString(),
                          style: const TextStyle(fontWeight: FontWeight.bold, fontFamily: 'monospace')),
                      const SizedBox(width: 8),
                      Text('تُقرأ: ${item['read'] ?? ''}',
                          style: const TextStyle(fontSize: 12.5, color: Colors.lightBlueAccent)),
                    ]),
                    const SizedBox(height: 4),
                    Text((item['meaning'] ?? '').toString(),
                        style: const TextStyle(fontSize: 13, height: 1.5)),
                  ],
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}
