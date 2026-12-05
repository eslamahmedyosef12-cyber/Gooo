import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

/// Version of this build. Must match pubspec.yaml (checked by test/data_test.dart).
const String appVersion = '0.9.12';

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

  /// version.json that every release carries. `releases/latest/download/<asset>`
  /// redirects to the newest release, so this needs no API call, no token and
  /// no rate limit (the REST API allows only 60 requests per hour per IP).
  static const String _versionAssetUrl =
      'https://github.com/$updateRepo/releases/latest/download/version.json';

  static const Map<String, String> _headers = {
    'Accept': 'application/vnd.github+json',
    'User-Agent': 'TA3ALAM-Android',
  };

  /// Newest published ta3alam release that has an APK asset.
  ///
  /// Tries the release's own version.json first, then the GitHub API.
  static Future<ReleaseInfo?> latest() async {
    Object? assetError;
    try {
      final res = await http
          .get(Uri.parse(_versionAssetUrl), headers: _headers)
          .timeout(const Duration(seconds: 25));
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body) as Map<String, dynamic>;
        final version = (data['version'] ?? '').toString().trim();
        final apk = (data['apk_url'] ?? '').toString().trim();
        if (version.isNotEmpty && apk.isNotEmpty) {
          return ReleaseInfo(
            version: version,
            apkUrl: apk,
            notes: (data['notes'] ?? '').toString(),
            publishedAt: (data['published_at'] ?? '').toString(),
          );
        }
        assetError = Exception('ملف version.json من غير نسخة أو رابط');
      } else {
        assetError = Exception('جيت هاب رجع ${res.statusCode}');
      }
    } catch (e) {
      assetError = e;
    }

    final http.Response res;
    try {
      res = await http
          .get(
            Uri.parse('https://api.github.com/repos/$updateRepo/releases?per_page=20'),
            headers: _headers,
          )
          .timeout(const Duration(seconds: 25));
    } catch (e) {
      throw Exception('مش قادر أوصل لجيت هاب ($e). $assetError');
    }
    if (res.statusCode == 403 || res.statusCode == 429) {
      throw Exception('جيت هاب وقف الطلبات مؤقتًا (${res.statusCode}). جرب بعد شوية.');
    }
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
