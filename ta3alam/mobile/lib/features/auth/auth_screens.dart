import 'package:flutter/material.dart';
import '../../core/local_accounts.dart';
import '../../core/cloud.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.onAuthenticated});
  final VoidCallback onAuthenticated;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  bool _obscure = true;
  String? _error;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_email.text.trim().isEmpty || _password.text.isEmpty) {
      setState(() => _error = 'اكتب البريد الإلكتروني وكلمة المرور');
      return;
    }
    setState(() { _busy = true; _error = null; });
    try {
      var c = await Cloud.instance.login(_email.text, _password.text);
      if (c.error == 'bad_credentials' && await LocalAccounts.instance.verify(_email.text, _password.text)) {
        // account created offline earlier: publish it online now
        c = await Cloud.instance.register(_email.text, _password.text, await LocalAccounts.instance.displayName());
      }
      if (c.ok) {
        await LocalAccounts.instance.upsert((c.data!['display_name'] as String?) ?? '', _email.text, _password.text);
        try { await Cloud.instance.sync(); } catch (_) {}
      } else if (c.networkError) {
        await LocalAccounts.instance.login(_email.text, _password.text);
      } else {
        throw Exception(Cloud.arabicError(c.error));
      }
      widget.onAuthenticated();
    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _openRegister() {
    Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => RegisterScreen(onRegistered: widget.onAuthenticated),
    ));
  }

  @override
  Widget build(BuildContext context) => Directionality(
    textDirection: TextDirection.rtl,
    child: Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                const BrandHeader(),
                const SizedBox(height: 38),
                const Text('أهلًا بعودتك', style: TextStyle(fontSize: 25, fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                const Text('سجّل دخولك لمتابعة رحلة التعلّم', style: TextStyle(color: Color(0xFFABB4CA))),
                const SizedBox(height: 24),
                TextField(controller: _email, keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(labelText: 'البريد الإلكتروني', prefixIcon: Icon(Icons.email_outlined))),
                const SizedBox(height: 14),
                TextField(controller: _password, obscureText: _obscure,
                  decoration: InputDecoration(labelText: 'كلمة المرور', prefixIcon: const Icon(Icons.lock_outline),
                    suffixIcon: IconButton(onPressed: () => setState(() => _obscure = !_obscure),
                      icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined)))),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.redAccent)),
                ],
                const SizedBox(height: 22),
                FilledButton(
                  onPressed: _busy ? null : _submit,
                  style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(54)),
                  child: _busy ? const CircularProgressIndicator() : const Text('تسجيل الدخول'),
                ),
                const SizedBox(height: 12),
                OutlinedButton(onPressed: _busy ? null : _openRegister,
                  style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                  child: const Text('إنشاء حساب جديد')),
                const SizedBox(height: 24),
                const Text('الحساب بيتزامن أونلاين وبيشتغل برضه بدون إنترنت على الجهاز.',
                  textAlign: TextAlign.center, style: TextStyle(color: Color(0xFF7F8AA3), fontSize: 12)),
              ]),
            ),
          ),
        ),
      ),
    ),
  );
}

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key, required this.onRegistered});
  final VoidCallback onRegistered;

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _name.dispose(); _email.dispose(); _password.dispose(); super.dispose();
  }

  Future<void> _register() async {
    final email = _email.text.trim();
    if (_name.text.trim().isEmpty || email.isEmpty) {
      setState(() => _error = 'اكتب الاسم والبريد الإلكتروني');
      return;
    }
    if (!email.contains('@') || !email.contains('.')) {
      setState(() => _error = 'البريد الإلكتروني مش مظبوط، مثل name@example.com');
      return;
    }
    if (_password.text.length < 8) {
      setState(() => _error = 'كلمة المرور لازم 8 أحرف على الأقل (اللي كتبته ${_password.text.length})');
      return;
    }
    setState(() { _busy = true; _error = null; });
    try {
      final c = await Cloud.instance.register(_email.text, _password.text, _name.text);
      if (c.ok) {
        await LocalAccounts.instance.upsert(_name.text, _email.text, _password.text);
        // The account exists now; a sync hiccup must not look like a failed registration.
        try { await Cloud.instance.sync(); } catch (_) {}
      } else if (c.networkError) {
        await LocalAccounts.instance.register(_name.text, _email.text, _password.text);
      } else {
        throw Exception(Cloud.arabicError(c.error));
      }
      if (!mounted) return;
      widget.onRegistered();
      Navigator.of(context).pop();
    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Directionality(
    textDirection: TextDirection.rtl,
    child: Scaffold(
      appBar: AppBar(title: const Text('إنشاء حساب')),
      body: SafeArea(child: ListView(padding: const EdgeInsets.all(24), children: [
        const BrandHeader(),
        const SizedBox(height: 28),
        TextField(controller: _name, textCapitalization: TextCapitalization.words,
          decoration: const InputDecoration(labelText: 'الاسم', prefixIcon: Icon(Icons.person_outline))),
        const SizedBox(height: 14),
        TextField(controller: _email, keyboardType: TextInputType.emailAddress,
          decoration: const InputDecoration(labelText: 'البريد الإلكتروني', prefixIcon: Icon(Icons.email_outlined))),
        const SizedBox(height: 14),
        TextField(controller: _password, obscureText: true,
          decoration: const InputDecoration(labelText: 'كلمة المرور (8 أحرف على الأقل)', prefixIcon: Icon(Icons.lock_outline))),
        if (_error != null) ...[const SizedBox(height: 12), Text(_error!, style: const TextStyle(color: Colors.redAccent))],
        const SizedBox(height: 22),
        FilledButton(onPressed: _busy ? null : _register, child: _busy ? const CircularProgressIndicator() : const Text('إنشاء الحساب')),
      ])),
    ),
  );
}

class BrandHeader extends StatelessWidget {
  const BrandHeader({super.key});
  @override
  Widget build(BuildContext context) => Column(children: [
    Center(child: Container(width: 78, height: 78,
      decoration: BoxDecoration(
        gradient: const LinearGradient(colors: [Color(0xFF756BFF), Color(0xFF28B7D8)]),
        borderRadius: BorderRadius.circular(24)),
      child: const Icon(Icons.code_rounded, size: 42, color: Colors.white))),
    const SizedBox(height: 16),
    const Text('تعلّم', style: TextStyle(fontSize: 34, fontWeight: FontWeight.bold)),
    const SizedBox(height: 6),
    const Text('من الصفر إلى الاحتراف في البرمجة', style: TextStyle(color: Color(0xFFABB4CA))),
  ]);
}
