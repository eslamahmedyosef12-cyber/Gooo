# -*- coding: utf-8 -*-
# شرح سطر بسطر لأمثلة كورس Java — الدروس 1 إلى 3
W = {}

W['java_l1'] = {
 0: [
  ('public class Main {', 'public class معناها (كلاس متاح للجميع)، والاسم لازم يطابق اسم الملف في Java.'),
  ('    public static void main(String[] args) {', 'main هي نقطة البداية. static معناها بتتنادى من غير كائن، وString[] args وسائط سطر الأوامر.'),
  ('        System.out.println("نسخة Java: " + System.getProperty("java.version"));', 'getProperty بتقرأ معلومة من النظام، وprintln بتطبع سطر وتنزل سطر.'),
  ('        System.out.println("الشركة: " + System.getProperty("java.vendor"));', 'بنطبع الشركة اللي عاملة النسخة.'),
  ('        System.out.println("نظام التشغيل: " + System.getProperty("os.name") + " " + System.getProperty("os.arch"));', 'اسم نظام التشغيل ومعمارية المعالج.'),
  ('        System.out.println("عدد أنوية المعالج: " + Runtime.getRuntime().availableProcessors());', 'availableProcessors بترجع عدد الأنوية المتاحة.'),
  ('        long mb = Runtime.getRuntime().maxMemory() / (1024 * 1024);', 'maxMemory بترجع البايتات، والقسمة على 1024 مرتين بتحولها لميجابايت.'),
  ('        System.out.println("أقصى ذاكرة للبرنامج: " + mb + " ميجابايت");', 'بنطبع الذاكرة.'),
  ('    }', 'قفلنا main.'),
  ('}', 'قفلنا الكلاس.'),
 ],
 1: [
  ('public class Main {', 'الكلاس.'),
  ('    public static void main(String[] args) {', 'نقطة البداية.'),
  ('        System.out.println("إصدار صيغة الكلاس: " + System.getProperty("java.class.version"));', 'رقم صيغة الـ bytecode اللي الملف بيتحول لها.'),
  ('        System.out.println("مجلد العمل: " + System.getProperty("user.dir"));', 'المجلد اللي البرنامج شغال منه.'),
  ('        System.out.println("فاصل المسارات في النظام: " + System.getProperty("path.separator"));', 'الفاصل بين المسارات في النظام.'),
  ('        System.out.println("الملف بيتحول لـ bytecode والـJVM هي اللي بتنفذه");', 'شرح الفكرة: الكود بيتحول لصيغة وسيطة والآلة الافتراضية بتنفذها.'),
  ('    }', 'قفلنا main.'),
  ('}', 'قفلنا الكلاس.'),
 ],
}

W['java_l2'] = {
 0: [
  ('public class Main {', 'الكلاس الأساسي.'),
  ('    public static void main(String[] args) {', 'نقطة البداية.'),
  ('        System.out.println("أهلًا بيك في Java");', 'println بتطبع سطر وتنزل سطر جديد.'),
  ('        System.out.println("ده أول برنامج ليك");', 'سطر تاني.'),
  ('        System.out.print("السطر ده ");', 'print من غير ln: بتطبع من غير ما تنزل سطر.'),
  ('        System.out.println("بيكمل على نفس السطر");', 'فالكلام ده بيكمل على نفس السطر.'),
  ('    }', 'قفلنا main.'),
  ('}', 'قفلنا الكلاس.'),
 ],
 1: [
  ('public class Main {', 'نفس الكلاس.'),
  ('    static int square(int x) {', 'دالة مساعدة بترجع مربع الرقم. static عشان نستدعيها من غير كائن.'),
  ('        return x * x;', 'الضرب في نفسه.'),
  ('    }', 'قفلنا الدالة.'),
  ('    public static void main(String[] args) {', 'نقطة البداية.'),
  ('        System.out.println("مربع 7 = " + square(7));', 'بنستدعي الدالة: 49.'),
  ('        System.out.println("عدد الوسائط: " + args.length);', 'args مصفوفة الوسائط اللي بتيجي مع التشغيل، وlength عددها.'),
  ('        if (args.length > 0) {', 'لو فيه وسائط.'),
  ('            System.out.println("أول وسيط: " + args[0]);', 'بنطبع أول واحد، والفهرسة بتبدأ من صفر.'),
  ('        }', 'قفلنا الشرط.'),
  ('    }', 'قفلنا main.'),
  ('}', 'قفلنا الكلاس.'),
 ],
}

W['java_l3'] = {
 0: [
  ('public class Main {', 'الكلاس.'),
  ('    public static void main(String[] args) {', 'نقطة البداية.'),
  ('        int age = 19;', 'int رقم صحيح.'),
  ('        long population = 105000000L;', 'long رقم أكبر، واللاحقة L بتحدد النوع.'),
  ('        double price = 149.75;', 'double رقم عشري.'),
  ("        char grade = 'A';", 'char حرف واحد بين علامتين فردية.'),
  ('        boolean passed = true;', 'boolean قيمة صح أو غلط.'),
  ('        String name = "يوسف";', 'String نص، وبيبدأ بحرف كبير لأنه كلاس.'),
  ('        System.out.println("الاسم: " + name + " العمر: " + age);', 'علامة + بتلزق النصوص والأرقام.'),
  ('        System.out.println("السعر: " + price + " الدرجة: " + grade);', 'الطباعة.'),
  ('        System.out.println("نجح؟ " + passed);', 'الطباعة.'),
  ('        System.out.println("عدد السكان: " + population);', 'الطباعة.'),
  ('        System.out.println("حجم int: " + Integer.BYTES + " بايت، وحجم double: " + Double.BYTES + " بايت");', 'Integer.BYTES وDouble.BYTES ثوابت بعدد بايتات النوع.'),
  ('    }', 'قفلنا main.'),
  ('}', 'قفلنا الكلاس.'),
 ],
 1: [
  ('public class Main {', 'الكلاس.'),
  ('    public static void main(String[] args) {', 'نقطة البداية.'),
  ('        int a = 7, b = 2;', 'متغيرين صحيحين.'),
  ('        System.out.println("قسمة صحيحة: " + (a / b));', 'قسمة صحيح على صحيح بتقطع الكسر: 3.'),
  ('        System.out.println("قسمة عشرية: " + ((double) a / b));', 'التحويل لـ double قبل القسمة بيدي 3.5.'),
  ('        System.out.println("الباقي: " + (a % b));', 'علامة % بترجع باقي القسمة: 1.'),
  ('        var total = 3 * 4.5;', 'var معناها (خلي المترجم يستنتج النوع): هنا double.'),
  ('        System.out.println("total نوعه double وقيمته " + total);', 'الطباعة.'),
  ('        int big = 2_000_000_000;', 'الشرطة السفلية في الأرقام للقراءة بس ومش بتأثر على القيمة.'),
  ('        System.out.println("قبل الزيادة: " + big);', 'بنطبع القيمة.'),
  ('        big = big + 147_483_648;', 'الجمع ده بيعدي أكبر قيمة لـ int فبيحصل تجاوز ويلف للسلبي.'),
  ('        System.out.println("بعد الزيادة (تجاوز): " + big);', 'بنشوف النتيجة السلبية وده مثال حقيقي على التجاوز.'),
  ('    }', 'قفلنا main.'),
  ('}', 'قفلنا الكلاس.'),
 ],
}
