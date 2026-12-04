# إعداد وتشغيل Android

## المتطلبات
- Flutter SDK حديث يدعم Dart 3.3 أو أحدث.
- Android SDK وAndroid Studio أو أدوات سطر الأوامر.
- اتصال إنترنت أول مرة لتنزيل الحزم.

## إنشاء ملفات Android إن لم تكن موجودة
```bash
cd mobile
flutter create --platforms=android .
```

في `android/app/src/main/AndroidManifest.xml` أضف داخل `<manifest>`:
```xml
<uses-permission android:name="android.permission.INTERNET" />
```

للتطوير المحلي فقط، اسمح باتصالات HTTP داخل `<application>`:
```xml
android:usesCleartextTraffic="true"
```
لا تستخدم السماح العام بـHTTP في نسخة النشر. استخدم HTTPS واحذف هذا الخيار.

## تشغيل على المحاكي
```bash
flutter pub get
flutter run --dart-define=TAALAM_API_URL=http://10.0.2.2:8000
```

## تشغيل على هاتف حقيقي
الهاتف والكمبيوتر لازم يكونوا على نفس شبكة Wi-Fi، ثم استبدل العنوان بعنوان IP المحلي للكمبيوتر:
```bash
flutter run --dart-define=TAALAM_API_URL=http://192.168.1.10:8000
```
العنوان أعلاه مثال فقط، غيّره إلى عنوان جهازك.

## ملاحظات مهمة
- المناهج محلية وتفتح دون إنترنت.
- HTML وCSS وJavaScript تعمل داخل WebView محليًا.
- تلوين الأكواد الاحترافي يعتمد على تنزيل CodeMirror من CDN؛ عند تعذر ذلك يوجد محرر نصي احتياطي.
- تشغيل Python وC وC++ وJava وبقية اللغات المدعومة يتم عبر خدمة Piston ويتطلب إنترنت.
- SQL محرر كتابة حاليًا، ولا يوجد منفّذ استعلامات مدمج بعد.
