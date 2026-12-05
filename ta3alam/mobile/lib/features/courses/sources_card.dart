import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

/// المصادر الرسمية اللي المسار مبني عليها. كل رابط هنا اتقرأ فعلًا وقت البناء.
class SourcesCard extends StatelessWidget {
  const SourcesCard({super.key, required this.sources, this.checked});

  final List sources;
  final String? checked;

  Future<void> _open(BuildContext context, String url) async {
    final uri = Uri.tryParse(url);
    var ok = false;
    if (uri != null) {
      try {
        ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
      } catch (_) {
        ok = false;
      }
    }
    if (!ok) {
      await Clipboard.setData(ClipboardData(text: url));
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('مش قادر أفتح المتصفح، فالرابط اتنسخ. الصقه في المتصفح.')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final items = sources.whereType<Map>().toList();
    if (items.isEmpty) return const SizedBox.shrink();
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Row(children: [
              Icon(Icons.menu_book_outlined, size: 20),
              SizedBox(width: 8),
              Text('المصادر', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            ]),
            const SizedBox(height: 6),
            const Text('المسار ده مبني على المراجع الرسمية دي. اضغط على أي رابط يفتح في المتصفح.',
                style: TextStyle(fontSize: 12.5, color: Colors.white70, height: 1.5)),
            const SizedBox(height: 10),
            ...items.map((raw) {
              final item = Map<String, dynamic>.from(raw);
              final url = (item['url'] ?? '').toString();
              return Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: InkWell(
                  onTap: url.isEmpty ? null : () => _open(context, url),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text((item['title'] ?? url).toString(),
                          style: const TextStyle(fontWeight: FontWeight.bold, height: 1.4)),
                      if ((item['covers'] ?? '').toString().isNotEmpty)
                        Text((item['covers'] ?? '').toString(),
                            style: const TextStyle(fontSize: 12.5, height: 1.5)),
                      const SizedBox(height: 2),
                      Row(children: [
                        const Icon(Icons.link, size: 14, color: Colors.lightBlueAccent),
                        const SizedBox(width: 4),
                        Expanded(
                          child: Text(url,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 11.5, color: Colors.lightBlueAccent)),
                        ),
                      ]),
                    ],
                  ),
                ),
              );
            }),
            if ((checked ?? '').isNotEmpty)
              Text('آخر مراجعة للروابط: $checked',
                  style: const TextStyle(fontSize: 11, color: Colors.white54)),
          ],
        ),
      ),
    );
  }
}
