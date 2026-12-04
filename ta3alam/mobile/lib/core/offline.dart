import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

/// Content that is kept on the device so a course opens without internet.
///
/// Every course ships inside the APK already. This store holds the newer copy
/// that the learner downloads from the published repo, so lessons can update
/// without reinstalling the app, and the learner can delete it to go back to
/// the copy that came with the build.
class OfflineStore {
  static const MethodChannel _channel = MethodChannel('ta3alam/updater');
  static const String _repo = 'eslamahmedyosef12-cyber/Gooo';
  static const String _branch = 'main';

  static Directory? _cacheDir;

  static Future<Directory> _dir() async {
    if (_cacheDir != null) return _cacheDir!;
    String? base;
    try {
      base = await _channel.invokeMethod<String>('filesDir');
    } catch (_) {
      base = null;
    }
    final root = Directory('${base ?? Directory.systemTemp.path}/offline_courses');
    if (!root.existsSync()) root.createSync(recursive: true);
    _cacheDir = root;
    return root;
  }

  static Future<File> _file(String slug) async => File('${(await _dir()).path}/$slug.json');

  static String sourceUrl(String slug) =>
      'https://raw.githubusercontent.com/$_repo/$_branch/ta3alam/mobile/assets/courses/$slug.json';

  /// Saved copy for [slug], or null when nothing was downloaded.
  static Future<Map<String, dynamic>?> load(String slug) async {
    try {
      final file = await _file(slug);
      if (!file.existsSync()) return null;
      final data = jsonDecode(await file.readAsString()) as Map<String, dynamic>;
      if (data['modules'] is! List) return null;
      return data;
    } catch (_) {
      return null;
    }
  }

  static Future<DateTime?> savedAt(String slug) async {
    try {
      final file = await _file(slug);
      if (!file.existsSync()) return null;
      return file.lastModifiedSync();
    } catch (_) {
      return null;
    }
  }

  static Future<int> savedBytes(String slug) async {
    try {
      final file = await _file(slug);
      if (!file.existsSync()) return 0;
      return file.lengthSync();
    } catch (_) {
      return 0;
    }
  }

  static Future<void> remove(String slug) async {
    try {
      final file = await _file(slug);
      if (file.existsSync()) file.deleteSync();
    } catch (_) {}
  }

  /// Downloads the published course file, checks it really is a course, saves it.
  /// Throws with a readable Arabic reason when it fails.
  static Future<int> download(String slug, {void Function(int percent)? onProgress}) async {
    final res = await http.get(
      Uri.parse(sourceUrl(slug)),
      headers: const {'User-Agent': 'TA3ALAM-Android'},
    );
    if (res.statusCode != 200) {
      throw Exception('السيرفر رجع ${res.statusCode}');
    }
    Map<String, dynamic> data;
    try {
      data = jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
    } catch (_) {
      throw Exception('الملف اللي وصل مش ملف دورة صالح');
    }
    final modules = data['modules'];
    if (modules is! List || modules.isEmpty) {
      throw Exception('الملف اللي وصل مافيهوش دروس');
    }
    final file = await _file(slug);
    await file.writeAsString(utf8.decode(res.bodyBytes), flush: true);
    onProgress?.call(100);
    return file.lengthSync();
  }
}
