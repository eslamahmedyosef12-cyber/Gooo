import 'dart:convert';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

class ApiClient {
  ApiClient._();
  static final instance = ApiClient._();

  // Override with: --dart-define=TAALAM_API_URL=http://192.168.x.x:8000
  static const baseUrl = String.fromEnvironment(
    'TAALAM_API_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );
  static const _storage = FlutterSecureStorage();
  static const _tokenKey = 'taalam_access_token';

  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) async {
    final response = await http.post(
      Uri.parse('$baseUrl$path'),
      headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
      body: jsonEncode(body),
    ).timeout(const Duration(seconds: 20));
    dynamic decoded;
    try {
      decoded = response.body.isEmpty ? <String, dynamic>{} : jsonDecode(response.body);
    } catch (_) {
      decoded = <String, dynamic>{};
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = decoded is Map ? decoded['detail']?.toString() : null;
      throw Exception(detail ?? 'تعذر إتمام الطلب (${response.statusCode})');
    }
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('استجابة الخادم غير صالحة.');
    }
    return decoded;
  }

  Future<void> saveToken(String token) => _storage.write(key: _tokenKey, value: token);
  Future<String?> readToken() => _storage.read(key: _tokenKey);
  Future<void> clearToken() => _storage.delete(key: _tokenKey);

  Future<bool> hasValidSession() async {
    final token = await readToken();
    if (token == null || token.isEmpty) return false;
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/auth/me'),
        headers: {'Authorization': 'Bearer $token', 'Accept': 'application/json'},
      ).timeout(const Duration(seconds: 8));
      if (response.statusCode == 200) return true;
      if (response.statusCode == 401 || response.statusCode == 403) {
        await clearToken();
      }
      return false;
    } catch (_) {
      // Keep the saved session available for offline access to local lessons.
      return true;
    }
  }

  Future<void> logout() => clearToken();
}
