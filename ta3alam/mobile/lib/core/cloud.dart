import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'local_accounts.dart';
import 'settings.dart';

/// Global (online) account + progress sync on Supabase (free tier).
/// Uses only the public anon key; all data access goes through ta3_* functions
/// (row-level security blocks direct table access). Offline accounts remain the fallback.
class CloudResult {
  final bool networkError;
  final String? error;
  final Map<String, dynamic>? data;
  CloudResult({this.networkError = false, this.error, this.data});
  bool get ok => !networkError && error == null && data != null;
}

class Cloud {
  Cloud._();
  static final instance = Cloud._();
  static const _url = 'https://dinlporwlqeoyvllhapo.supabase.co';
  static const _anon = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImRpbmxwb3J3bHFlb3l2bGxoYXBvIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU1NTM5MjksImV4cCI6MjExMTEyOTkyOX0.V31jIYTikcYC5-Z36pxRVWWjbX_6W_akavzqH-a0e6k';
  static const _tokenKey = 'ta3alam_cloud_token';
  static String get _donePrefix => 'taalam_done_${LocalAccounts.ns}_';

  static String arabicError(String? code) {
    switch (code) {
      case 'username_taken': return 'هذا البريد مسجّل أونلاين بالفعل، سجّل دخولك';
      case 'bad_credentials': return 'البريد أو كلمة المرور غير صحيحة';
      case 'too_many_attempts': return 'محاولات كتير غلط. استنى 10 دقايق وجرّب تاني';
      case 'weak_password': return 'كلمة المرور قصيرة';
      case 'bad_username': return 'البريد الإلكتروني غير صالح';
      case 'bad_session': return 'انتهت الجلسة، سجّل دخولك تاني';
      default: return 'حصلت مشكلة غير متوقعة';
    }
  }

  Future<CloudResult> _rpc(String fn, Map<String, dynamic> body) async {
    try {
      final r = await http.post(Uri.parse('$_url/rest/v1/rpc/$fn'),
          headers: {'apikey': _anon, 'Authorization': 'Bearer $_anon', 'Content-Type': 'application/json'},
          body: jsonEncode(body)).timeout(const Duration(seconds: 12));
      final j = jsonDecode(utf8.decode(r.bodyBytes));
      if (r.statusCode != 200 || j is! Map) return CloudResult(error: 'server');
      if (j['error'] != null) return CloudResult(error: j['error'] as String);
      return CloudResult(data: Map<String, dynamic>.from(j));
    } catch (_) {
      return CloudResult(networkError: true);
    }
  }

  Future<CloudResult> register(String email, String password, String name) async {
    final r = await _rpc('ta3_register', {'p_username': email.trim().toLowerCase(), 'p_password': password, 'p_display': name});
    if (r.ok) await _saveToken(r.data!['token'] as String);
    return r;
  }

  Future<CloudResult> login(String email, String password) async {
    final r = await _rpc('ta3_login', {'p_username': email.trim().toLowerCase(), 'p_password': password});
    if (r.ok) await _saveToken(r.data!['token'] as String);
    return r;
  }

  Future<void> _saveToken(String t) async => (await SharedPreferences.getInstance()).setString(_tokenKey, t);
  Future<String?> _token() async => (await SharedPreferences.getInstance()).getString(_tokenKey);

  Future<void> logout() async {
    final t = await _token();
    final p = await SharedPreferences.getInstance();
    await p.remove(_tokenKey);
    if (t != null) await _rpc('ta3_logout', {'p_token': t});
  }

  /// Merge cloud progress with local progress (union of completed lessons), then push the union.
  /// Returns true when synced. Silent no-op when offline, not logged in online,
  /// or when the learner turned on data saver (sync is an optional network call).
  Future<bool> sync() async {
    if (AppSettings.instance.dataSaver) return false;
    final t = await _token();
    if (t == null) return false;
    final p = await SharedPreferences.getInstance();
    final local = p.getKeys().where((k) => k.startsWith(_donePrefix) && (p.getBool(k) ?? false))
        .map((k) => k.substring(_donePrefix.length)).toSet();
    final pulled = await _rpc('ta3_pull', {'p_token': t});
    if (!pulled.ok) return false;
    final remote = ((pulled.data!['data'] as Map?)?['completed'] as List?)?.map((e) => e.toString()).toSet() ?? <String>{};
    final all = {...local, ...remote};
    for (final id in remote.difference(local)) { await p.setBool('$_donePrefix$id', true); }
    final pushed = await _rpc('ta3_push', {'p_token': t, 'p_data': {'completed': all.toList()..sort()}});
    return pushed.ok;
  }

  /// Push exactly the local set (used right after the user ticks/unticks a lesson).
  Future<void> pushLocal() async {
    if (AppSettings.instance.dataSaver) return;
    final t = await _token();
    if (t == null) return;
    final p = await SharedPreferences.getInstance();
    final local = p.getKeys().where((k) => k.startsWith(_donePrefix) && (p.getBool(k) ?? false))
        .map((k) => k.substring(_donePrefix.length)).toList()..sort();
    await _rpc('ta3_push', {'p_token': t, 'p_data': {'completed': local}});
  }
}
