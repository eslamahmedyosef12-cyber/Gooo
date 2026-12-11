import 'dart:convert';
import 'dart:math';
import 'package:crypto/crypto.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Offline accounts stored on the device only (no server needed).
/// Passwords are never stored: only a salted SHA-256 hash (iterated).
class LocalAccounts {
  LocalAccounts._();
  static final instance = LocalAccounts._();

  static const _usersKey = 'taalam_local_users';
  static String activeKey = '';
  static String get ns => activeKey.isEmpty ? 'guest' : activeKey;

  static Future<void> migrateLegacy() async {
    final p = await SharedPreferences.getInstance();
    const legacy = 'taalam_done_';
    final old = p.getKeys().where((k) => k.startsWith(legacy) && !k.substring(legacy.length).contains('@')).toList();
    for (final k in old) {
      final id = k.substring(legacy.length);
      if (p.getBool(k) ?? false) await p.setBool('taalam_done_${ns}_$id', true);
      await p.remove(k);
    }
  }
  static const _sessionKey = 'taalam_local_session';

  String _hash(String password, String salt) {
    List<int> bytes = utf8.encode('$salt:$password');
    for (var i = 0; i < 5000; i++) {
      bytes = sha256.convert(bytes).bytes;
    }
    return base64.encode(bytes);
  }

  Future<Map<String, dynamic>> _users() async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getString(_usersKey);
    if (raw == null) return {};
    try {
      return Map<String, dynamic>.from(jsonDecode(raw) as Map);
    } catch (_) {
      return {};
    }
  }

  static bool validEmail(String e) => RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(e);

  Future<void> register(String name, String email, String password) async {
    final key = email.trim().toLowerCase();
    if (!validEmail(key)) throw Exception('البريد الإلكتروني غير صحيح');
    final users = await _users();
    if (users.containsKey(key)) throw Exception('هذا البريد مسجّل بالفعل على هذا الجهاز، سجّل دخولك');
    final rnd = Random.secure();
    final salt = base64.encode(List<int>.generate(16, (_) => rnd.nextInt(256)));
    users[key] = {'name': name.trim(), 'salt': salt, 'hash': _hash(password, salt)};
    final p = await SharedPreferences.getInstance();
    await p.setString(_usersKey, jsonEncode(users));
    await p.setString(_sessionKey, key);
    activeKey = key;
  }

  /// Create or refresh the on-device copy after a successful online login/register.
  Future<void> upsert(String name, String email, String password) async {
    final key = email.trim().toLowerCase();
    final users = await _users();
    final rnd = Random.secure();
    final salt = base64.encode(List<int>.generate(16, (_) => rnd.nextInt(256)));
    final old = users[key];
    users[key] = {'name': name.trim().isEmpty ? (old?['name'] ?? '') : name.trim(), 'salt': salt, 'hash': _hash(password, salt)};
    final p = await SharedPreferences.getInstance();
    await p.setString(_usersKey, jsonEncode(users));
    await p.setString(_sessionKey, key);
    activeKey = key;
  }

  Future<bool> verify(String email, String password) async {
    final u = (await _users())[email.trim().toLowerCase()];
    return u != null && _hash(password, u['salt'] as String) == u['hash'];
  }

  Future<void> login(String email, String password) async {
    final key = email.trim().toLowerCase();
    final users = await _users();
    final u = users[key];
    if (u == null) throw Exception('لا يوجد حساب بهذا البريد على هذا الجهاز. أنشئ حسابًا جديدًا.');
    if (_hash(password, u['salt'] as String) != u['hash']) throw Exception('كلمة المرور غير صحيحة');
    final p = await SharedPreferences.getInstance();
    await p.setString(_sessionKey, key);
    activeKey = key;
  }

  Future<bool> hasSession() async {
    final p = await SharedPreferences.getInstance();
    final s = p.getString(_sessionKey);
    activeKey = s ?? '';
    if (s == null) return false;
    return (await _users()).containsKey(s);
  }

  Future<String> displayName() async {
    final p = await SharedPreferences.getInstance();
    final s = p.getString(_sessionKey);
    final u = (await _users())[s];
    return u == null ? '' : (u['name'] as String? ?? '');
  }

  Future<void> logout() async {
    final p = await SharedPreferences.getInstance();
    await p.remove(_sessionKey);
    activeKey = '';
  }
}
