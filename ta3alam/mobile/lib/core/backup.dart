import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import 'local_accounts.dart';

/// نسخة احتياطية من تقدم الحساب الحالي: بتتجمع في نص JSON واحد
/// ينسخه المتعلم (أو يحفظه) ويرجعها على أي جهاز تاني بعد ما يسجل
/// دخول بنفس الحساب. مفيش أي بيانات بتطلع من الجهاز لوحده.
class ProgressBackup {
  ProgressBackup._();

  static const int version = 1;

  /// كل المفاتيح اللي بتخص الحساب الحالي. أي مفتاح جديد للتقدم لازم
  /// يتضاف هنا، وإلا مش هيبقى جوه النسخة الاحتياطية.
  static List<String> get _prefixes {
    final ns = LocalAccounts.ns;
    return <String>[
      'taalam_done_${ns}_',
      'ta3_done_at_${ns}_',
      'ta3_active_days_${ns}',
      'ta3_count_${ns}_',
      'ta3_daily_goal_${ns}',
      'ta3_weekly_goal_${ns}',
      'ta3_bug_solved_${ns}',
      'ta3_cert_${ns}_',
      'ta3_exams_${ns}_',
      'ta3_mistakes_${ns}_',
      'ta3_note_${ns}_',
      'ta3_review_at_${ns}_',
      'ta3_review_n_${ns}_',
    ];
  }

  static bool _belongs(String key) => _prefixes.any((pre) => key == pre || key.startsWith(pre));

  /// عدد عناصر التقدم المحفوظة دلوقتي لهذا الحساب.
  static Future<int> itemCount() async {
    final p = await SharedPreferences.getInstance();
    return p.getKeys().where(_belongs).length;
  }

  static Future<String> exportJson() async {
    final p = await SharedPreferences.getInstance();
    final data = <String, dynamic>{};
    for (final k in p.getKeys()) {
      if (!_belongs(k)) continue;
      final v = p.get(k);
      if (v is bool) {
        data[k] = <String, dynamic>{'t': 'b', 'v': v};
      } else if (v is int) {
        data[k] = <String, dynamic>{'t': 'i', 'v': v};
      } else if (v is String) {
        data[k] = <String, dynamic>{'t': 's', 'v': v};
      } else if (v is List) {
        data[k] = <String, dynamic>{'t': 'l', 'v': v.map((e) => '$e').toList()};
      }
    }
    return const JsonEncoder.withIndent('  ').convert(<String, dynamic>{
      'app': 'ta3alam',
      'version': version,
      'account': LocalAccounts.ns,
      'exportedAt': DateTime.now().toIso8601String(),
      'data': data,
    });
  }

  /// بترجع عدد العناصر اللي اترجعت. بترمي FormatException برسالة عربية
  /// لو النص مش نسخة احتياطية أو بتاعة حساب تاني.
  static Future<int> importJson(String raw) async {
    dynamic decoded;
    try {
      decoded = jsonDecode(raw);
    } catch (_) {
      throw const FormatException('النص ده مش نسخة احتياطية صالحة.');
    }
    if (decoded is! Map) {
      throw const FormatException('النص ده مش نسخة احتياطية صالحة.');
    }
    if (decoded['app'] != 'ta3alam') {
      throw const FormatException('النص ده مش نسخة من تعلّم.');
    }
    final data = decoded['data'];
    if (data is! Map) {
      throw const FormatException('النسخة الاحتياطية فاضية.');
    }
    final owner = decoded['account']?.toString() ?? '';
    if (owner.isNotEmpty && owner != LocalAccounts.ns) {
      throw FormatException('النسخة دي اتعملت من حساب ($owner). سجّل دخول بنفس الحساب الأول وبعدين ارجعها.');
    }
    final p = await SharedPreferences.getInstance();
    var restored = 0;
    for (final entry in data.entries) {
      final key = entry.key.toString();
      if (!_belongs(key)) continue;
      final item = entry.value;
      if (item is! Map) continue;
      final v = item['v'];
      final kind = item['t']?.toString() ?? '';
      if (kind == 'b' && v is bool) {
        await p.setBool(key, v);
        restored++;
      } else if (kind == 'i' && v is int) {
        await p.setInt(key, v);
        restored++;
      } else if (kind == 's' && v is String) {
        await p.setString(key, v);
        restored++;
      } else if (kind == 'l' && v is List) {
        await p.setStringList(key, v.map((e) => '$e').toList());
        restored++;
      }
    }
    return restored;
  }
}
