import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:webview_flutter/webview_flutter.dart';

import '../../core/settings.dart';

class CodeEditorScreen extends StatefulWidget {
  const CodeEditorScreen({super.key, this.initialCode = '', this.initialLanguage = 'javascript', this.task = '', this.expectedResult = ''});
  final String initialCode;
  final String initialLanguage;
  final String task;
  final String expectedResult;

  @override
  State<CodeEditorScreen> createState() => _CodeEditorScreenState();
}

class _CodeEditorScreenState extends State<CodeEditorScreen> {
  late final WebViewController controller;
  bool ready = false;
  bool busy = false;
  bool showExpected = false;
  String? loadError;

  static const Map<String, String> languageAliases = {
    'c++': 'cpp', 'cpp': 'cpp', 'c#': 'csharp', 'csharp': 'csharp',
    'js': 'javascript', 'javascript': 'javascript', 'ts': 'typescript',
    'typescript': 'typescript', 'html': 'html', 'css': 'css',
    'python': 'python', 'java': 'java', 'dart': 'dart', 'kotlin': 'kotlin',
    'php': 'php', 'sql': 'sql', 'go': 'go', 'rust': 'rust', 'c': 'c',
  };

  @override
  void initState() {
    super.initState();
    controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..addJavaScriptChannel('TaalamBridge',
          onMessageReceived: (message) => handle(message.message))
      ..setNavigationDelegate(NavigationDelegate(
        onPageFinished: (_) async {
          if (!mounted) return;
          setState(() => ready = true);
          final lang = languageAliases[widget.initialLanguage.toLowerCase()] ?? 'javascript';
          if (widget.initialCode.isNotEmpty) {
            await controller.runJavaScript(
              'window.setEditorContent?.(${jsonEncode(lang)}, ${jsonEncode(widget.initialCode)});',
            );
          }
        },
        onWebResourceError: (error) {
          if (!mounted || error.isForMainFrame != true) return;
          setState(() => loadError = error.description);
        },
      ))
      ..loadFlutterAsset('assets/editor/index.html');
  }

  Future<void> handle(String raw) async {
    if (busy || !mounted) return;
    Map<String, dynamic> request;
    try {
      request = jsonDecode(raw) as Map<String, dynamic>;
    } catch (_) {
      return;
    }
    if (request['type'] != 'run') return;
    final language = request['language']?.toString() ?? '';
    final code = request['code']?.toString() ?? '';
    if (code.trim().isEmpty) {
      await showResult('تنبيه', 'اكتب كودًا أولًا ثم اضغط تشغيل.');
      return;
    }
    if (language == 'html' || language == 'css' || language == 'javascript') return;

    if (AppSettings.instance.dataSaver) {
      await showResult(
        'وضع توفير البيانات',
        'التشغيل أونلاين مقفول عشان توفير البيانات. الكود بتاعك محفوظ زي ما هو، '
        'والمحرر شغال — لو محتاج تجرّب الكود على السيرفر اقفل الوضع من الإعدادات.',
      );
      return;
    }

    setState(() => busy = true);
    String result;
    try {
      const ids = <String, int>{
        'python': 109, 'typescript': 101, 'c': 103, 'cpp': 105, 'java': 91,
        'csharp': 51, 'dart': 90, 'kotlin': 111, 'php': 98, 'go': 107,
        'rust': 108, 'sql': 82, 'ruby': 72, 'lua': 64, 'bash': 46, 'swift': 83,
        'r': 99, 'perl': 85, 'scala': 81, 'haskell': 61,
      };
      final langId = ids[language];
      if (langId == null) throw Exception('اللغة $language غير مدعومة في التشغيل.');
      final response = await http.post(
        Uri.parse('https://ce.judge0.com/submissions?base64_encoded=true&wait=true'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'language_id': langId,
          'source_code': base64.encode(utf8.encode(code)),
          'stdin': '',
          'cpu_time_limit': 5,
          'wall_time_limit': 10,
        }),
      ).timeout(const Duration(seconds: 40));
      if (response.statusCode == 429) {
        throw Exception('الخدمة المجانية مشغولة أو وصلت للحد المسموح، جرّب بعد دقيقة.');
      }
      if (response.statusCode != 200 && response.statusCode != 201) {
        throw Exception('رفضت خدمة التشغيل الطلب (${response.statusCode}).');
      }
      final payload = jsonDecode(response.body);
      String dec(dynamic v) {
        if (v == null) return '';
        try { return utf8.decode(base64.decode(v.toString().replaceAll(RegExp(r'\s'), '')), allowMalformed: true); } catch (_) { return ''; }
      }
      if (payload is! Map) throw Exception('نتيجة التشغيل غير مفهومة.');
      final stdout = dec(payload['stdout']).trim();
      final stderr = dec(payload['stderr']).trim();
      var compileOut = dec(payload['compile_output']).trim();
      compileOut = compileOut
          .split('\n')
          .where((l) => !l.contains('-Xverify:none'))
          .join('\n')
          .trim();
      final message = dec(payload['message']).trim();
      final status = payload['status'] is Map ? (payload['status']['description'] ?? '').toString() : '';
      final parts = <String>[];
      if (compileOut.isNotEmpty) parts.add('رسائل الترجمة:\n$compileOut');
      if (stdout.isNotEmpty) parts.add('الناتج:\n$stdout');
      if (stderr.isNotEmpty) parts.add('رسائل الخطأ:\n$stderr');
      if (message.isNotEmpty) parts.add(message);
      if (status.isNotEmpty && status != 'Accepted') parts.add('الحالة: $status');
      result = parts.isEmpty ? 'انتهى التشغيل دون طباعة ناتج.' : parts.join('\n\n');
    } catch (error) {
      result = 'تعذر تشغيل الكود:\n${error.toString().replaceFirst('Exception: ', '')}\n\nتأكد من اتصال الإنترنت، ثم حاول مرة أخرى.';
    }

    await showResult('نتيجة التشغيل', result);
    if (mounted) setState(() => busy = false);
  }

  Future<void> showResult(String title, String result) async {
    if (!ready) return;
    try {
      await controller.runJavaScript(
        'window.showRunnerResult?.(${jsonEncode(title)}, ${jsonEncode(result)});',
      );
    } catch (_) {
      if (!mounted) return;
      showModalBottomSheet(
        context: context,
        isScrollControlled: true,
        builder: (_) => Padding(
          padding: const EdgeInsets.all(20),
          child: SingleChildScrollView(child: SelectableText('$title\n\n$result')),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) => Directionality(
    textDirection: TextDirection.rtl,
    child: Scaffold(
      appBar: AppBar(
        title: const Text('مختبر الأكواد'),
        actions: [
          if (busy)
            const Padding(
              padding: EdgeInsets.all(14),
              child: SizedBox(width: 18, height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2)),
            ),
        ],
      ),
      body: Column(children: [
        if (widget.task.isNotEmpty)
          Container(
            width: double.infinity,
            padding: const EdgeInsets.fromLTRB(14, 10, 14, 10),
            color: const Color(0xFF16203A),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('المطلوب: ${widget.task}', style: const TextStyle(fontSize: 13, height: 1.5)),
              if (widget.expectedResult.isNotEmpty)
                TextButton(
                  style: TextButton.styleFrom(padding: EdgeInsets.zero),
                  onPressed: () => setState(() => showExpected = !showExpected),
                  child: Text(showExpected ? 'إخفاء الناتج المتوقع' : 'شوف الناتج المتوقع'),
                ),
              if (showExpected && widget.expectedResult.isNotEmpty)
                Text(widget.expectedResult,
                    textDirection: TextDirection.ltr,
                    style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
            ]),
          ),
        Expanded(child: Stack(children: [
        WebViewWidget(controller: controller),
        if (!ready && loadError == null) const Center(child: CircularProgressIndicator()),
        if (loadError != null)
          Center(child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              const Icon(Icons.wifi_off, size: 42),
              const SizedBox(height: 12),
              const Text('تعذر فتح المحرر'),
              Text(loadError!, textAlign: TextAlign.center),
              const SizedBox(height: 12),
              FilledButton(onPressed: () {
                setState(() { loadError = null; ready = false; });
                controller.reload();
              }, child: const Text('إعادة المحاولة')),
            ]),
          )),
        if (busy) const Align(
          alignment: Alignment.topCenter,
          child: LinearProgressIndicator(),
        ),
      ])),
      ]),
    ),
  );
}
