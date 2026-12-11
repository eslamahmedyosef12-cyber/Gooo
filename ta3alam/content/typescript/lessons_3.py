# -*- coding: utf-8 -*-
import importlib.util as _u, os as _o
_p=_o.path.join(_o.path.dirname(__file__),'lessons_1.py')
_s=_u.spec_from_file_location('t1',_p);_m=_u.module_from_spec(_s);_s.loader.exec_module(_m)
_mk=_m._mk;mk=lambda *a,**k:_mk(*a[:6],{},*a[6:],**k);q=_m.q
PROJ = r'''// مشروع: محرك إدارة مهام (Task Engine) بأنواع صارمة
type Priority = 'low' | 'medium' | 'high';
type Status = 'todo' | 'doing' | 'done';

interface Task {
  readonly id: number;
  title: string;
  priority: Priority;
  status: Status;
  tags: string[];
  estimate: number; // ساعات
}

type Result<T> = { ok: true; value: T } | { ok: false; error: string };

type AppEvent =
  | { type: 'added'; task: Task }
  | { type: 'moved'; id: number; from: Status; to: Status }
  | { type: 'removed'; id: number };

class Emitter<E> {
  private handlers: ((e: E) => void)[] = [];
  on(h: (e: E) => void): void { this.handlers.push(h); }
  emit(e: E): void { this.handlers.forEach(h => h(e)); }
}

class TaskStore {
  private tasks: { [id: number]: Task } = {};
  private all(): Task[] {
    return Object.keys(this.tasks).map(k => this.tasks[Number(k)]);
  }
  private nextId = 1;
  readonly events = new Emitter<AppEvent>();

  add(input: Omit<Task, 'id' | 'status'>): Result<Task> {
    if (input.title.trim().length < 3) return { ok: false, error: 'العنوان قصير' };
    if (input.estimate <= 0) return { ok: false, error: 'التقدير لازم يكون موجب' };
    const task: Task = { id: this.nextId++, title: input.title, priority: input.priority, status: 'todo', tags: input.tags, estimate: input.estimate };
    this.tasks[task.id] = task;
    this.events.emit({ type: 'added', task });
    return { ok: true, value: task };
  }

  move(id: number, to: Status): Result<Task> {
    const t = this.tasks[id];
    if (!t) return { ok: false, error: `المهمة ${id} مش موجودة` };
    const order: Status[] = ['todo', 'doing', 'done'];
    if (order.indexOf(to) < order.indexOf(t.status)) return { ok: false, error: 'مينفعش ترجع لمرحلة أقدم' };
    const from = t.status;
    t.status = to;
    this.events.emit({ type: 'moved', id, from, to });
    return { ok: true, value: t };
  }

  remove(id: number): boolean {
    const ok = id in this.tasks;
    if (ok) {
      delete this.tasks[id];
      this.events.emit({ type: 'removed', id });
    }
    return ok;
  }

  query(filter: Partial<Pick<Task, 'status' | 'priority'>> = {}, sortBy: 'estimate' | 'title' = 'title'): Task[] {
    return this.all()
      .filter(t => (filter.status ? t.status === filter.status : true) && (filter.priority ? t.priority === filter.priority : true))
      .sort((a, b) => (sortBy === 'estimate' ? a.estimate - b.estimate : a.title.localeCompare(b.title)));
  }

  stats(): Record<Status, number> & { hoursLeft: number } {
    const base = { todo: 0, doing: 0, done: 0 };
    let hoursLeft = 0;
    this.all().forEach(t => {
      base[t.status]++;
      if (t.status !== 'done') hoursLeft += t.estimate;
    });
    return { todo: base.todo, doing: base.doing, done: base.done, hoursLeft: hoursLeft };
  }
}

function groupByTag(tasks: Task[]): Record<string, string[]> {
  const out: Record<string, string[]> = {};
  tasks.forEach(t => t.tags.forEach(tag => {
    if (!out[tag]) out[tag] = [];
    out[tag].push(t.title);
  }));
  return out;
}

const store = new TaskStore();
const log: string[] = [];
store.events.on(e => {
  switch (e.type) {
    case 'added': log.push(`+ ${e.task.title}`); break;
    case 'moved': log.push(`~ #${e.id} ${e.from} -> ${e.to}`); break;
    case 'removed': log.push(`- #${e.id}`); break;
  }
});

const a = store.add({ title: 'تصميم الشاشة', priority: 'high', tags: ['ui'], estimate: 4 });
const b = store.add({ title: 'كتابة الاختبارات', priority: 'medium', tags: ['qa', 'backend'], estimate: 3 });
store.add({ title: 'نشر النسخة', priority: 'low', tags: ['ops'], estimate: 1 });
const bad = store.add({ title: 'x', priority: 'low', tags: [], estimate: 1 });
if (a.ok) store.move(a.value.id, 'doing');
if (a.ok) store.move(a.value.id, 'done');
const back = a.ok ? store.move(a.value.id, 'todo') : null;
if (b.ok) store.move(b.value.id, 'doing');
store.remove(3);

console.log(log.join('\n'));
console.log('رفض:', bad.ok === false ? bad.error : '');
console.log('رجوع:', back !== null && back.ok === false ? back.error : '');
console.log('جاري:', store.query({ status: 'doing' }).map(t => t.title));
console.log('الإحصائيات:', JSON.stringify(store.stats()));
console.log('الوسوم:', JSON.stringify(groupByTag(store.query())));'''
L={}
L['typescript_l8']=mk('المشروع النهائي: محرك إدارة مهام بأنواع صارمة',
 "المشروع النهائي في TypeScript: محرك إدارة مهام (زي Trello) بمستوى محترف: أنواع صارمة، Result type للأخطاء بدون exceptions، نظام أحداث generic، تحقق من البيانات، استعلام وترتيب، إحصائيات، وتجميع بالوسوم.",
 "المشروع بيستخدم: union وliterals لتعريف الحالة والأولوية، Discriminated union للأحداث، Result<T> لإرجاع نجاح أو خطأ بدون throw، Generic Emitter، Utility types (Omit, Partial, Pick, Record)، وقاعدة عمل (مينفعش المهمة ترجع لمرحلة أقدم). ده نفس أسلوب التطبيقات الكبيرة.",
 [("Result type","نوع بيرجع نجاح أو خطأ بشكل صريح."),("Event system","نظام أحداث بيفصل المنطق عن الواجهة."),("Invariant","قاعدة لازم تفضل صح دايمًا.")],
 ["اقرأ الأنواع الأول قبل المنطق.","شغل المثال وراقب log الأحداث.","ضيف دالة update للعنوان.","ضيف حدث جديد 'renamed'."],
 [("Task Engine",PROJ)],
 [("افتراض إن الدوال مش بترمي أخطاء","هنا بنستخدم Result وبنفحص ok."),("تعديل الكائنات الأصلية من برا","اخفِ المخزن وراء دوال.")],
 "ضيف دالة rename(id, title) تتحقق من الطول (3 أحرف على الأقل) وتبعت حدث 'renamed'، وجرّبها.",
 PROJ,
 PROJ.replace("type AppEvent =\n  | { type: 'added'; task: Task }","type AppEvent =\n  | { type: 'renamed'; id: number; title: string }\n  | { type: 'added'; task: Task }").replace("  remove(id: number): boolean {","  rename(id: number, title: string): Result<Task> {\n    const t = this.tasks[id];\n    if (!t) return { ok: false, error: `المهمة ${id} مش موجودة` };\n    if (title.trim().length < 3) return { ok: false, error: 'العنوان قصير' };\n    t.title = title;\n    this.events.emit({ type: 'renamed', id, title });\n    return { ok: true, value: t };\n  }\n\n  remove(id: number): boolean {").replace("    case 'removed': log.push(`- #${e.id}`); break;","    case 'removed': log.push(`- #${e.id}`); break;\n    case 'renamed': log.push(`* #${e.id} => ${e.title}`); break;")+"\nstore.rename(2, 'كتابة اختبارات الوحدة');\nconsole.log(log[log.length - 1]);",
 [q("Result<T> بتفيد في؟",["إرجاع نجاح أو خطأ صريح","تسريع","تلوين","حذف"],0,"بدون throw."),q("Discriminated union للأحداث بتتفحص بـ؟",["خاصية type","اسم الدالة","الطول","اللون"],0,"switch على type."),q("ليه Emitter<E> generic؟",["يشتغل مع أي نوع أحداث بأمان","للسرعة","للزينة","لا سبب"],0,"مرونة وأمان."),q("Omit<Task,'id'|'status'> لـ؟",["مدخلات إضافة مهمة بدون الحقول المولدة","حذف المهمة","تغيير الحالة","ترتيب"],0,"نوع الإدخال.")],
 ["مشروع كامل = أنواع صارمة + حالات + أحداث + تحقق.","Result بدل الاستثناءات للأخطاء المتوقعة.","Generics وUtility types بتقلل التكرار."],
 "حوّل مشروعك لواجهة HTML بتعرض المهام باستخدام نفس المحرك.",
 ["تبني محرك كامل بأنواع.","تستخدم Result وأحداث.","تطبق قواعد عمل."], minutes=60)
