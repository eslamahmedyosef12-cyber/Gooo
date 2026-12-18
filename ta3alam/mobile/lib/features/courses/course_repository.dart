import 'dart:convert';
import '../../core/offline.dart';
import 'package:flutter/services.dart';
class CourseRepository {
 static const slugs=['python','html','css','javascript','typescript','c','cpp','java','csharp','dart','kotlin','php','sql','go','rust'];
 static const names={'python':'Python','html':'HTML','css':'CSS','javascript':'JavaScript','typescript':'TypeScript','c':'C','cpp':'C++','java':'Java','csharp':'C#','dart':'Dart','kotlin':'Kotlin','php':'PHP','sql':'SQL','go':'Go','rust':'Rust'};
 static const icons={'python':'🐍','html':'🌐','css':'🎨','javascript':'🟨','typescript':'🔷','c':'⚙️','cpp':'➕','java':'☕','csharp':'🟪','dart':'🎯','kotlin':'🟣','php':'🐘','sql':'🗄️','go':'🐹','rust':'🦀'};
 static Future<List<Map<String,dynamic>>> loadCatalog()async{final d=jsonDecode(await rootBundle.loadString('assets/courses/catalog.json')) as Map<String,dynamic>;return (d['courses'] as List).cast<Map<String,dynamic>>();}
 /// ملفات المسارات كبيرة، وتحليلها من جديد كل مرة بيكلّف على الموبايلات الضعيفة،
 /// فبنحلّل كل مسار مرة واحدة في الجلسة ونحتفظ بالنتيجة.
 static final Map<String,Map<String,dynamic>> _cache={};
 /// بينادى بعد تنزيل نسخة أوفلاين جديدة عشان النسخة القديمة تخرج من الكاش.
 static void clearCache([String? slug]){if(slug==null){_cache.clear();}else{_cache.remove(slug);}}
 static Future<Map<String,dynamic>> loadCourse(String slug)async{
  if(!slugs.contains(slug))throw Exception('مسار غير معروف');
  final hit=_cache[slug];
  if(hit!=null)return hit;
  final saved=await OfflineStore.load(slug);
  final data=saved??(jsonDecode(await rootBundle.loadString('assets/courses/$slug.json')) as Map<String,dynamic>);
  _cache[slug]=data;
  return data;
 }
 static const draftSlugs=<String>{};
 static bool isDraft(String s)=>draftSlugs.contains(s);
 static String name(String s)=>names[s]??s;static String icon(String s)=>icons[s]??'💻';
}
