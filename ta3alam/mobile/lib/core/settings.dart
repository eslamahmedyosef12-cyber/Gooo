import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Display settings for the whole app: text size and accent colour.
/// These belong to the phone (one person holding it), not to an account.
class AppSettings extends ChangeNotifier {
  AppSettings._();
  static final AppSettings instance = AppSettings._();

  static const _fontKey = 'ta3_font_scale';
  static const _accentKey = 'ta3_accent';
  static const _dataSaverKey = 'ta3_data_saver';
  static const List<Color> accents = [
    Color(0xFF756BFF),
    Color(0xFF28B7D8),
    Color(0xFFF0A020),
    Color(0xFF4CD07D),
  ];
  static const List<String> accentNames = ['بنفسجي', 'سماوي', 'برتقالي', 'أخضر'];

  double fontScale = 1.0;
  int accent = 0;

  /// وضع توفير البيانات: بيقفل النداءات الاختيارية اللي بتحتاج نت
  /// (التشغيل أونلاين في المحرر ومزامنة التقدم مع السحابة).
  /// الدروس والمناهج المحلية شغالة زي ما هي.
  bool dataSaver = false;

  Color get accentColor => accents[accent.clamp(0, accents.length - 1)];

  Future<void> load() async {
    final p = await SharedPreferences.getInstance();
    fontScale = (p.getDouble(_fontKey) ?? 1.0).clamp(0.85, 1.4);
    accent = (p.getInt(_accentKey) ?? 0).clamp(0, accents.length - 1);
    dataSaver = p.getBool(_dataSaverKey) ?? false;
    notifyListeners();
  }

  Future<void> setFontScale(double v) async {
    fontScale = v.clamp(0.85, 1.4);
    notifyListeners();
    await (await SharedPreferences.getInstance()).setDouble(_fontKey, fontScale);
  }

  Future<void> setAccent(int i) async {
    accent = i.clamp(0, accents.length - 1);
    notifyListeners();
    await (await SharedPreferences.getInstance()).setInt(_accentKey, accent);
  }

  Future<void> setDataSaver(bool on) async {
    dataSaver = on;
    notifyListeners();
    await (await SharedPreferences.getInstance()).setBool(_dataSaverKey, on);
  }
}
