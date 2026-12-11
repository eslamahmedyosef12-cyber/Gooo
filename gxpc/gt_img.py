# -*- coding: utf-8 -*-
"""Image + PDF tools. Pillow is imported lazily so idle RAM is unaffected until one of these is used."""
import os
import re


def _pil():
    try:
        from PIL import Image
        return Image
    except Exception:
        raise ValueError('مكتبة الصور مش موجودة في النسخة دي')


EXT = {'PNG': '.png', 'JPEG': '.jpg', 'BMP': '.bmp', 'GIF': '.gif', 'WEBP': '.webp'}


def out_path(src, outdir, suffix, ext=None):
    os.makedirs(outdir, exist_ok=True)
    b, e = os.path.splitext(os.path.basename(src))
    p = os.path.join(outdir, b + suffix + (ext or e))
    n = 1
    while os.path.exists(p):
        n += 1
        p = os.path.join(outdir, '%s%s_%d%s' % (b, suffix, n, ext or e))
    return p


def _open(src):
    Image = _pil()
    try:
        im = Image.open(src)
        im.load()
    except Exception:
        raise ValueError('الملف ده مش صورة صالحة: %s' % os.path.basename(src))
    return im


def _save(im, p):
    fmt = {'.jpg': 'JPEG', '.jpeg': 'JPEG', '.png': 'PNG', '.bmp': 'BMP', '.gif': 'GIF', '.webp': 'WEBP'}.get(os.path.splitext(p)[1].lower(), 'PNG')
    if fmt == 'JPEG' and im.mode not in ('RGB', 'L'):
        im = im.convert('RGB')
    im.save(p, fmt)
    return p


def info(src, outdir, p):
    im = _open(src)
    return None, '%s  ·  %dx%d  ·  %s  ·  %d KB' % (os.path.basename(src), im.size[0], im.size[1], im.mode, os.path.getsize(src) // 1024)


def resize(src, outdir, p):
    im = _open(src)
    w, h = im.size
    if p['mode'] == 'نسبة %':
        k = float(p['val']) / 100.0
        if not 0.01 <= k <= 10:
            raise ValueError('النسبة من 1 إلى 1000')
        nw, nh = max(1, int(w * k)), max(1, int(h * k))
    else:
        nw = int(float(p['val']))
        if not 1 <= nw <= 20000:
            raise ValueError('العرض من 1 إلى 20000')
        nh = max(1, int(h * nw / float(w)))
    Image = _pil()
    r = im.resize((nw, nh), Image.LANCZOS)
    return _save(r, out_path(src, outdir, '_resized')), '%dx%d -> %dx%d' % (w, h, nw, nh)


def convert(src, outdir, p):
    im = _open(src)
    ext = EXT[p['fmt']]
    o = out_path(src, outdir, '', ext)
    return _save(im, o), 'اتحولت إلى %s' % p['fmt']


def compress(src, outdir, p):
    im = _open(src)
    q = int(float(p['val']))
    if not 5 <= q <= 95:
        raise ValueError('الجودة من 5 إلى 95')
    if im.mode not in ('RGB', 'L'):
        im = im.convert('RGB')
    o = out_path(src, outdir, '_small', '.jpg')
    im.save(o, 'JPEG', quality=q, optimize=True)
    a, b = os.path.getsize(src), os.path.getsize(o)
    return o, '%d KB -> %d KB' % (a // 1024, b // 1024)


def rotate(src, outdir, p):
    im = _open(src)
    Image = _pil()
    m = p['mode']
    if m == 'يمين 90':
        r = im.transpose(Image.ROTATE_270)
    elif m == 'شمال 90':
        r = im.transpose(Image.ROTATE_90)
    elif m == '180':
        r = im.transpose(Image.ROTATE_180)
    elif m == 'قلب أفقي':
        r = im.transpose(Image.FLIP_LEFT_RIGHT)
    else:
        r = im.transpose(Image.FLIP_TOP_BOTTOM)
    return _save(r, out_path(src, outdir, '_rot')), m


def gray(src, outdir, p):
    im = _open(src)
    return _save(im.convert('L'), out_path(src, outdir, '_gray')), 'رمادي'


def crop(src, outdir, p):
    im = _open(src)
    w, h = im.size
    v = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', p['val'])]
    if len(v) != 4 or any(x < 0 or x > 100 for x in v) or v[0] + v[2] >= 100 or v[1] + v[3] >= 100:
        raise ValueError('اكتب 4 نسب % للقص: يسار أعلى يمين أسفل. مثال: 10 10 10 10')
    box = (int(w * v[0] / 100), int(h * v[1] / 100), w - int(w * v[2] / 100), h - int(h * v[3] / 100))
    return _save(im.crop(box), out_path(src, outdir, '_crop')), '%dx%d' % (box[2] - box[0], box[3] - box[1])


def thumb(src, outdir, p):
    im = _open(src)
    n = int(float(p['val']))
    if not 16 <= n <= 4096:
        raise ValueError('الحجم من 16 إلى 4096')
    im.thumbnail((n, n))
    return _save(im, out_path(src, outdir, '_thumb')), '%dx%d' % im.size


def images_to_pdf(paths, outfile):
    if not paths:
        raise ValueError('اختار صور الأول')
    ims = []
    for s in paths:
        im = _open(s)
        ims.append(im.convert('RGB'))
    os.makedirs(os.path.dirname(os.path.abspath(outfile)), exist_ok=True)
    ims[0].save(outfile, 'PDF', save_all=True, append_images=ims[1:], resolution=100.0)
    return outfile


def pdf_info(path):
    with open(path, 'rb') as f:
        b = f.read()
    if not b.startswith(b'%PDF-'):
        raise ValueError('الملف ده مش PDF')
    ver = b[5:8].decode('ascii', 'ignore')
    pages = len(re.findall(rb'/Type\s*/Page(?![s\w])', b))
    cnt = [int(x) for x in re.findall(rb'/Type\s*/Pages[^>]*?/Count\s+(\d+)', b)] + [int(x) for x in re.findall(rb'/Count\s+(\d+)[^>]*?/Type\s*/Pages', b)]
    if cnt:
        pages = max(pages, max(cnt))
    enc = b'/Encrypt' in b
    t = re.search(rb'/Title\s*\(([^)]{1,100})\)', b)
    r = {'size': len(b), 'version': ver, 'pages': pages, 'encrypted': enc, 'title': (t.group(1).decode('latin-1') if t and not t.group(1).startswith(b'\xfe\xff') else '')}
    if enc:
        r['note'] = 'الملف مشفّر، عدد الصفحات ممكن يكون غير دقيق'
    elif pages == 0:
        r['note'] = 'مقدرتش أحسب الصفحات (الملف مضغوط بطريقة مش مدعومة)'
    return r


# id, title, desc, fn, params
OPS = [
    ('info', 'معلومات الصورة', 'الأبعاد والحجم والنوع', info, []),
    ('resize', 'تغيير حجم الصور', 'بالنسبة أو بالعرض بالبكسل', resize, [('mode', 'الوضع', ['نسبة %', 'عرض بالبكسل']), ('val', 'القيمة', ['50'])]),
    ('convert', 'تحويل صيغة الصور', 'PNG و JPEG و BMP و GIF و WEBP', convert, [('fmt', 'الصيغة', ['PNG', 'JPEG', 'BMP', 'GIF', 'WEBP'])]),
    ('compress', 'ضغط الصور', 'JPEG بجودة تختارها', compress, [('val', 'الجودة', ['70'])]),
    ('rotate', 'تدوير وقلب', 'تدوير أو قلب الصورة', rotate, [('mode', 'العملية', ['يمين 90', 'شمال 90', '180', 'قلب أفقي', 'قلب رأسي'])]),
    ('gray', 'أبيض وأسود', 'تحويل لرمادي', gray, []),
    ('crop', 'قص الصور', 'قص نسب من الحواف', crop, [('val', 'يسار أعلى يمين أسفل %', ['10 10 10 10'])]),
    ('thumb', 'صور مصغرة', 'أكبر بعد بالبكسل', thumb, [('val', 'الحجم', ['256'])]),
]
