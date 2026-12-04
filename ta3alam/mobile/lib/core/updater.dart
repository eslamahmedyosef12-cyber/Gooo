import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

/// Version of this build. Must match pubspec.yaml (checked by test/data_test.dart).
const String appVersion = '0.7.1';

/// Repository that publishes the TA3ALAM releases.
const String updateRepo = 'eslamahmedyosef12-cyber/Gooo';

class ReleaseInfo {
  const ReleaseInfo({
    required this.version,
    required this.apkUrl,
    required this.notes,
    required this.publishedAt,
  });

  final String version;
  final String apkUrl;
  final String notes;
  final String publishedAt;
}

/// Checks the latest GitHub release and hands the APK to the Android installer.
class Updater {
  static const MethodChannel _channel = MethodChannel('ta3alam/updater');

  static void onProgress(void Function(int percent) handler) {
    _channel.setMethodCallHandler((call) async {
      if (call.method == 'progress' && call.arguments is int) {
        handler(call.arguments as int);
      }
      return null;
    });
  }

  /// Newest published ta3alam release that has an APK asset.
  static Future<ReleaseInfo?> latest() async {
    final res = await http.get(
      Uri.parse('https://api.github.com/repos/$updateRepo/releases?per_page=20'),
      headers: const {
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'TA3ALAM-Android',
      },
    );
    if (res.statusCode != 200) {
      throw Exception('جيت هاب رجع ${res.statusCode}');
    }
    final list = jsonDecode(res.body) as List;
    for (final raw in list) {
      final release = raw as Map<String, dynamic>;
      final tag = (release['tag_name'] ?? '').toString();
      if (!tag.startsWith('ta3alam-v')) continue;
      for (final asset in (release['assets'] as List? ?? const [])) {
        final item = asset as Map<String, dynamic>;
        final name = (item['name'] ?? '').toString().toLowerCase();
        final url = (item['browser_download_url'] ?? '').toString();
        if (name.endsWith('.apk') && url.isNotEmpty) {
          return ReleaseInfo(
            version: tag.substring('ta3alam-v'.length),
            apkUrl: url,
            notes: (release['body'] ?? '').toString(),
            publishedAt: (release['published_at'] ?? '').toString(),
          );
        }
      }
    }
    return null;
  }

  /// True when [remote] is a higher version than [current].
  static bool isNewer(String remote, String current) {
    List<int> parts(String v) => v
        .split('.')
        .map((x) => int.tryParse(x.replaceAll(RegExp(r'[^0-9]'), '')) ?? 0)
        .toList();
    final a = parts(remote);
    final b = parts(current);
    for (var i = 0; i < 3; i++) {
      final x = i < a.length ? a[i] : 0;
      final y = i < b.length ? b[i] : 0;
      if (x != y) return x > y;
    }
    return false;
  }

  /// Downloads the APK and opens the Android installer.
  static Future<void> install(ReleaseInfo release) async {
    await _channel.invokeMethod('installApk', {
      'url': release.apkUrl,
      'fileName': 'TA3ALAM-${release.version}.apk',
    });
  }
}
