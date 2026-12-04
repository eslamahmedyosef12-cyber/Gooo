import 'dart:convert';
import '../../core/offline.dart';
import 'package:flutter/services.dart';
class CourseRepository {
 static const slugs=['python','html','css','javascript','typescript','c','cpp','java','csharp','dart','kotlin','php','sql','go','rust'];
 static const names={'python':'Python','html':'HTML','css':'CSS','javascript':'JavaScript','typescript':'TypeScript','c':'C','cpp':'C++','java':'Java','csharp':'C#','dart':'Dart','kotlin':'Kotlin','php':'PHP','sql':'SQL','go':'Go','rust':'Rust'};
 static const icons={'python':'🐍','html':'🌐','css':'🎨','javascript':'🟨','typescript':'🔷','c':'⚙️','cpp':'➕','java':'☕','csharp':'🟪','dart':'🎯','kotlin':'🟣','php':'🐘','sql':'🗄️','go':'🐹','rust':'🦀'};
 static Future<List<Map<String,dynamic>>> loadCatalog()async{final d=jsonDecode(await rootBundle.loadString('assets/courses/catalog.json')) as Map<String,dynamic>;return (d['courses'] as List).cast<Map<String,dynamic>>();}
 static Future<Map<String,dynamic>> loadCourse(String slug)async{
  if(!slugs.contains(slug))throw Exception('مسار غير معروف');
  final saved=await OfflineStore.load(slug);
  if(saved!=null)return saved;
  return jsonDecode(await rootBundle.loadString('assets/courses/$slug.json')) as Map<String,dynamic>;
 }
 static const draftSlugs={'java','csharp','dart','kotlin','php','sql','go','rust'};
 static bool isDraft(String s)=>draftSlugs.contains(s);
 static String name(String s)=>names[s]??s;static String icon(String s)=>icons[s]??'💻';
}
