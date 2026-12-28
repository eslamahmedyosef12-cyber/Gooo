import 'package:flutter/material.dart';
import '../../core/local_accounts.dart';
import '../../core/cloud.dart';
import '../courses/courses_screen.dart';
import '../schedule/schedule_screen.dart';
import '../editor/code_editor_screen.dart';
import '../progress/progress_screen.dart';
import '../bughunt/bughunt_screen.dart';
import '../settings/settings_screen.dart';
import '../courses/course_repository.dart';
import '../courses/lesson_screen.dart';
import '../../core/last_lesson.dart';
import '../../core/review.dart';
import '../review/review_screen.dart';
class HomeScreen extends StatefulWidget{const HomeScreen({super.key,required this.onLogout});final VoidCallback onLogout;@override State<HomeScreen> createState()=>_HomeScreenState();}
class _HomeScreenState extends State<HomeScreen>{int index=0;@override Widget build(BuildContext context){final page = index==0 ? _Dashboard(onOpen:(i)=>setState(()=>index=i),onLogout:widget.onLogout) : index==1 ? const CoursesScreen() : index==2 ? const ScheduleScreen() : index==3 ? const CodeEditorScreen() : const ProgressScreen();return Directionality(textDirection:TextDirection.rtl,child:Scaffold(body:page,bottomNavigationBar:NavigationBar(selectedIndex:index,onDestinationSelected:(i)=>setState(()=>index=i),destinations:const [NavigationDestination(icon:Icon(Icons.home_outlined),selectedIcon:Icon(Icons.home),label:'الرئيسية'),NavigationDestination(icon:Icon(Icons.menu_book_outlined),selectedIcon:Icon(Icons.menu_book),label:'المناهج'),NavigationDestination(icon:Icon(Icons.calendar_month_outlined),selectedIcon:Icon(Icons.calendar_month),label:'جدولي'),NavigationDestination(icon:Icon(Icons.code),selectedIcon:Icon(Icons.terminal),label:'المحرر'),NavigationDestination(icon:Icon(Icons.insights_outlined),selectedIcon:Icon(Icons.insights),label:'تقدمي')])));}}
class _Dashboard extends StatelessWidget{const _Dashboard({required this.onOpen,required this.onLogout});final ValueChanged<int> onOpen;final VoidCallback onLogout;@override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('تعلّم'),actions:[IconButton(tooltip:'الإعدادات',onPressed:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>const SettingsScreen())),icon:const Icon(Icons.tune)),IconButton(tooltip:'تسجيل الخروج',onPressed:()async{await Cloud.instance.logout();await LocalAccounts.instance.logout();onLogout();},icon:const Icon(Icons.logout))]),body:ListView(padding:const EdgeInsets.all(18),children:[Container(padding:const EdgeInsets.all(22),decoration:BoxDecoration(borderRadius:BorderRadius.circular(22),gradient:const LinearGradient(colors:[Color(0xFF5148C8),Color(0xFF176B91)])),child:const Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text('اتعلّم البرمجة بطريقتك',style:TextStyle(fontSize:24,fontWeight:FontWeight.bold)),SizedBox(height:8),Text('منهج واضح، جدول يناسب وقتك، ومحرر تجرّب فيه أفكارك فورًا.') ])),const SizedBox(height:22),const _ResumeCard(),const SizedBox(height:16),const _ReviewCard(),const SizedBox(height:16),
const Text('مساحة التعلّم',style:TextStyle(fontSize:20,fontWeight:FontWeight.bold)),const SizedBox(height:10),_Tile(icon:Icons.menu_book,title:'المناهج المنظمة',subtitle:'15 مسارًا تعليميًا ودروس مرتبة من الصفر',onTap:()=>onOpen(1)),_Tile(icon:Icons.calendar_month,title:'جدولك الشخصي',subtitle:'اختار وقتك وأيامك والتطبيق يرتب الدروس',onTap:()=>onOpen(2)),_Tile(icon:Icons.bug_report,title:'صيد الأخطاء',subtitle:'كود فيه غلطة حقيقية: اكتشفها بتلميحات متدرجة',onTap:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>const BugHuntScreen()))),_Tile(icon:Icons.terminal,title:'مختبر الأكواد',subtitle:'شغّل HTML وCSS وJavaScript ولغات أخرى عبر الإنترنت',onTap:()=>onOpen(3)),const SizedBox(height:14),const Text('تشغيل HTML وCSS وJavaScript يتم داخل التطبيق. لغات مثل Python وC++ تحتاج اتصالًا بالإنترنت ومشغلًا خارجيًا.',style:TextStyle(color:Colors.white60,fontSize:12))]));}
class _Tile extends StatelessWidget{const _Tile({required this.icon,required this.title,required this.subtitle,required this.onTap});final IconData icon;final String title,subtitle;final VoidCallback onTap;@override Widget build(BuildContext context)=>Card(child:ListTile(contentPadding:const EdgeInsets.symmetric(horizontal:16,vertical:10),leading:CircleAvatar(child:Icon(icon)),title:Text(title,style:const TextStyle(fontWeight:FontWeight.bold)),subtitle:Text(subtitle),trailing:const Icon(Icons.chevron_left),onTap:onTap));}

/// «كمّل من حيث ما وقفت»: بيقرا آخر درس فتحه المتعلم (مفتاح واحد في
/// SharedPreferences) ويفتحه تاني بضغطة، من غير تحميل أي ملف مناهج إلا
/// الملف الواحد بتاع الدرس ده.
class _ResumeCard extends StatefulWidget {
  const _ResumeCard();
  @override
  State<_ResumeCard> createState() => _ResumeCardState();
}

class _ResumeCardState extends State<_ResumeCard> {
  List<String>? _last;
  bool _loaded = false;
  bool _opening = false;

  @override
  void initState() {
    super.initState();
    _read();
  }

  Future<void> _read() async {
    final v = await LastLesson.read();
    if (!mounted) return;
    setState(() {
      _last = v;
      _loaded = true;
    });
  }

  Future<void> _open() async {
    final last = _last;
    if (last == null) return;
    setState(() => _opening = true);
    try {
      final course = await CourseRepository.loadCourse(last[0]);
      final all = <Map<String, dynamic>>[
        for (final m in (course['modules'] as List? ?? const []))
          if (m is Map && m['lessons'] is List)
            for (final l in (m['lessons'] as List))
              if (l is Map) Map<String, dynamic>.from(l),
      ];
      Map<String, dynamic>? found;
      for (final m in (course['modules'] as List? ?? const [])) {
        if (m is! Map) continue;
        for (final l in (m['lessons'] as List? ?? const [])) {
          if (l is Map && l['id']?.toString() == last[1]) {
            found = Map<String, dynamic>.from(l);
            break;
          }
        }
        if (found != null) break;
      }
      if (!mounted) return;
      setState(() => _opening = false);
      if (found == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('الدرس ده مش موجود في نسخة المناهج الحالية — افتحه من المناهج.')),
        );
        return;
      }
      Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => LessonScreen(
          courseName: CourseRepository.name(last[0]),
          courseSlug: last[0],
          lesson: found!,
          lessonList: all,
          lessonIndex: all.indexWhere((l) => l['id']?.toString() == last[1]),
        ),
      ));
    } catch (_) {
      if (!mounted) return;
      setState(() => _opening = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('مقدرتش أفتح الدرس — جرّب من المناهج.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_loaded || _last == null) return const SizedBox.shrink();
    final title = _last![2].isEmpty ? 'آخر درس' : _last![2];
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(children: [
          const CircleAvatar(child: Icon(Icons.play_arrow)),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('كمّل من حيث ما وقفت',
                  style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 3),
              Text('$title · ${CourseRepository.name(_last![0])}',
                  style: const TextStyle(color: Colors.white60, fontSize: 12.5)),
            ]),
          ),
          const SizedBox(width: 8),
          FilledButton(
            onPressed: _opening ? null : _open,
            child: Text(_opening ? '…' : 'افتح'),
          ),
        ]),
      ),
    );
  }
}

/// «مراجعة النهارده»: عدد الدروس المستحقة للمراجعة، محسوب من بيانات المتعلم
/// الحقيقية (تاريخ الإتمام + المراجعات السابقة + الأخطاء المتبقية)، من غير
/// تحميل أي ملف مناهج.
class _ReviewCard extends StatefulWidget {
  const _ReviewCard();
  @override
  State<_ReviewCard> createState() => _ReviewCardState();
}

class _ReviewCardState extends State<_ReviewCard> {
  int? _due;

  @override
  void initState() {
    super.initState();
    _read();
  }

  Future<void> _read() async {
    try {
      final n = await ReviewStore.dueCount();
      if (!mounted) return;
      setState(() => _due = n);
    } catch (_) {
      if (!mounted) return;
      setState(() => _due = 0);
    }
  }

  Future<void> _open() async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ReviewScreen()));
    if (!mounted) return;
    await _read();
  }

  @override
  Widget build(BuildContext context) {
    final due = _due;
    if (due == null) return const SizedBox.shrink();
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(children: [
          const CircleAvatar(child: Icon(Icons.replay)),
          const SizedBox(width: 12),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('مراجعة النهارده',
                  style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 3),
              Text(
                due == 0
                    ? 'مفيش دروس مستحقة للمراجعة دلوقتي'
                    : due == 1
                        ? 'درس واحد مستحق للمراجعة'
                        : '$due دروس مستحقة للمراجعة',
                style: const TextStyle(color: Colors.white60, fontSize: 12.5),
              ),
            ]),
          ),
          const SizedBox(width: 8),
          FilledButton(onPressed: _open, child: const Text('راجع')),
        ]),
      ),
    );
  }
}
