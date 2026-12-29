#!/usr/bin/env python3
"""إعادة بناء APK لتطبيق مغلّف ويب مع الاحتفاظ بالكود الجافا الأصلي.

الطريقة دي بتستبدل ملفات الويب جوه الـAPK بس، فجسر الجافا (التحميل، التثبيت،
الفحص) بيفضل زي ما هو بالظبط. النسخة الجديدة لازم تتوقّع بنفس مفتاح النسخة
القديمة، وإلا التحديث الداخلي هيطلب مسح.

المتطلبات (تتحمّل في أي بيئة جديدة):
  apktool 2.11.1:  https://github.com/iBotPeaches/Apktool/releases/download/v2.11.1/apktool_2.11.1.jar
  build-tools 34:  https://dl.google.com/android/repository/build-tools_r34-linux.zip   (aapt2, zipalign, apksigner)
  Java 11+ للـapktool.

الاستخدام:
  rebuild_web_apk.py --apk old.apk --assets new/www --version-code 32 --version-name 1.1.25 \
      --keystore ks.p12 --ks-pass-file pass.txt --alias goo --out new.apk \
      [--feed-url https://raw.githubusercontent.com/.../feeds/library/version.json] \
      [--feed-url-old https://goo-library.surge.sh/app/version.json]

بيطبع في الآخر: حجم الـAPK، sha256، وبصمة الشهادة، عشان تتقارن بالنسخة القديمة.
"""
import argparse, hashlib, os, shutil, subprocess, sys, tempfile

APKTOOL = os.environ.get('APKTOOL_JAR', '/tmp/apktool.jar')
BUILD_TOOLS = os.environ.get('BUILD_TOOLS_DIR', '/tmp/android-14')


def run(*cmd, **kw):
    print('+', ' '.join(cmd[:3]), '...' if len(cmd) > 3 else '')
    subprocess.run(cmd, check=True, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apk', required=True, help='الـAPK الأصلي (اللي هيتبني فوقه)')
    ap.add_argument('--assets', required=True, help='مجلد الويب الجديد (بيتحط مكان assets/www أو assets)')
    ap.add_argument('--assets-subdir', default='www', help='المسار جوه assets، مثال www أو فارغ')
    ap.add_argument('--version-code', required=True)
    ap.add_argument('--version-name', required=True)
    ap.add_argument('--keystore', required=True)
    ap.add_argument('--ks-pass-file', required=True)
    ap.add_argument('--alias', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--feed-url', help='فيد التحديث الجديد (بيتبدل في smali)')
    ap.add_argument('--feed-url-old', help='الرابط القديم اللي بيتشال')
    args = ap.parse_args()

    work = tempfile.mkdtemp(prefix='rebuild-')
    print('work dir:', work)
    run('java', '-jar', APKTOOL, 'd', '-f', '-q', '-o', work, args.apk)

    dest = os.path.join(work, 'assets', args.assets_subdir) if args.assets_subdir else os.path.join(work, 'assets')
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(args.assets, dest)

    yml = os.path.join(work, 'apktool.yml')
    text = open(yml, encoding='utf-8').read()
    import re
    text = re.sub(r'(versionCode:\s*)\d+', r'\g<1>' + args.version_code, text, count=1)
    text = re.sub(r'(versionName:\s*)\S+', r'\g<1>' + args.version_name, text, count=1)
    open(yml, 'w', encoding='utf-8').write(text)

    if args.feed_url and args.feed_url_old:
        smali = os.path.join(work, 'smali')
        hits = 0
        for root, _dirs, files in os.walk(smali):
            for f in files:
                if not f.endswith('.smali'):
                    continue
                p = os.path.join(root, f)
                s = open(p, encoding='utf-8').read()
                if args.feed_url_old in s:
                    open(p, 'w', encoding='utf-8').write(s.replace(args.feed_url_old, args.feed_url))
                    hits += 1
        print('feed url patched in', hits, 'smali files')
        if hits == 0:
            print('WARNING: الرابط القديم مش موجود في أي smali، الفيد ما اتغيرش', file=sys.stderr)

    unsigned = os.path.join(work, 'unsigned.apk')
    run('java', '-jar', APKTOOL, 'b', '-q', work, '-o', unsigned)

    aligned = os.path.join(work, 'aligned.apk')
    run(os.path.join(BUILD_TOOLS, 'zipalign'), '-f', '4', unsigned, aligned)

    env = dict(os.environ)
    env['KSPASS'] = open(args.ks_pass_file, encoding='utf-8').read().strip()
    run(os.path.join(BUILD_TOOLS, 'apksigner'), 'sign',
        '--ks', args.keystore, '--ks-type', 'PKCS12',
        '--ks-pass', 'env:KSPASS', '--key-pass', 'env:KSPASS',
        '--ks-key-alias', args.alias, '--out', args.out, aligned, env=env)

    data = open(args.out, 'rb').read()
    print('size:', len(data))
    print('sha256:', hashlib.sha256(data).hexdigest())
    subprocess.run([os.path.join(BUILD_TOOLS, 'apksigner'), 'verify', '--print-certs', args.out])
    print('done:', args.out)


if __name__ == '__main__':
    main()
