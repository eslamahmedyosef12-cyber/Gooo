# -*- coding: utf-8 -*-
"""QR Code encoder (byte mode, versions 1-10, ECC L/M/Q/H). Pure stdlib."""

# (ec codewords per block, [(blocks, data codewords per block), ...]) for L, M, Q, H
RS = {
    1: [(7, [(1, 19)]), (10, [(1, 16)]), (13, [(1, 13)]), (17, [(1, 9)])],
    2: [(10, [(1, 34)]), (16, [(1, 28)]), (22, [(1, 22)]), (28, [(1, 16)])],
    3: [(15, [(1, 55)]), (26, [(1, 44)]), (18, [(2, 17)]), (22, [(2, 13)])],
    4: [(20, [(1, 80)]), (18, [(2, 32)]), (26, [(2, 24)]), (16, [(4, 9)])],
    5: [(26, [(1, 108)]), (24, [(2, 43)]), (18, [(2, 15), (2, 16)]), (22, [(2, 11), (2, 12)])],
    6: [(18, [(2, 68)]), (16, [(4, 27)]), (24, [(4, 19)]), (28, [(4, 15)])],
    7: [(20, [(2, 78)]), (18, [(4, 31)]), (18, [(2, 14), (4, 15)]), (26, [(4, 13), (1, 14)])],
    8: [(24, [(2, 97)]), (22, [(2, 38), (2, 39)]), (22, [(4, 18), (2, 19)]), (26, [(4, 14), (2, 15)])],
    9: [(30, [(2, 116)]), (22, [(3, 36), (2, 37)]), (20, [(4, 16), (4, 17)]), (24, [(4, 12), (4, 13)])],
    10: [(18, [(2, 68), (2, 69)]), (26, [(4, 43), (1, 44)]), (24, [(6, 19), (2, 20)]), (28, [(6, 15), (2, 16)])],
}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
LEVELS = 'LMQH'
FMT_BITS = {'L': 1, 'M': 0, 'Q': 3, 'H': 2}

EXP = [0] * 512
LOG = [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def _mul(a, b):
    return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]


def _rs_gen(n):
    g = [1]
    for i in range(n):
        ng = [0] * (len(g) + 1)
        for j, c in enumerate(g):
            ng[j] ^= c
            ng[j + 1] ^= _mul(c, EXP[i])
        g = ng
    return g


def _rs_ec(data, n):
    g = _rs_gen(n)
    res = list(data) + [0] * n
    for i in range(len(data)):
        c = res[i]
        if c:
            for j in range(1, len(g)):
                res[i + j] ^= _mul(g[j], c)
    return res[len(data):]


def capacity(ver, ecc):
    ec, blocks = RS[ver][LEVELS.index(ecc)]
    return sum(n * d for n, d in blocks)


def pick_version(nbytes, ecc):
    for v in range(1, 11):
        cci = 8 if v < 10 else 16
        bits = 4 + cci + 8 * nbytes
        if bits <= capacity(v, ecc) * 8:
            return v
    raise ValueError('النص طويل أوي للـ QR هنا (الحد حوالي 150-270 حرف حسب المستوى)')


def _bits(val, n):
    return [(val >> (n - 1 - i)) & 1 for i in range(n)]


def _data_codewords(data, ver, ecc):
    cap = capacity(ver, ecc) * 8
    cci = 8 if ver < 10 else 16
    b = _bits(4, 4) + _bits(len(data), cci)
    for x in data:
        b += _bits(x, 8)
    b += [0] * min(4, cap - len(b))
    while len(b) % 8:
        b.append(0)
    cw = [int(''.join(map(str, b[i:i + 8])), 2) for i in range(0, len(b), 8)]
    pad = [0xEC, 0x11]
    i = 0
    while len(cw) < cap // 8:
        cw.append(pad[i % 2])
        i += 1
    return cw


def _interleave(cw, ver, ecc):
    ec, blocks = RS[ver][LEVELS.index(ecc)]
    dbs, ebs = [], []
    pos = 0
    for n, d in blocks:
        for _ in range(n):
            blk = cw[pos:pos + d]
            pos += d
            dbs.append(blk)
            ebs.append(_rs_ec(blk, ec))
    out = []
    for i in range(max(len(b) for b in dbs)):
        for b in dbs:
            if i < len(b):
                out.append(b[i])
    for i in range(ec):
        for b in ebs:
            out.append(b[i])
    return out


def _bch(val, poly, shift_bits):
    d = val << shift_bits
    pl = poly.bit_length()
    while d.bit_length() >= pl:
        d ^= poly << (d.bit_length() - pl)
    return (val << shift_bits) | d


def _format_bits(ecc, mask):
    v = (FMT_BITS[ecc] << 3) | mask
    return _bch(v, 0x537, 10) ^ 0x5412


def _version_bits(ver):
    return _bch(ver, 0x1F25, 12)


def _mask_fn(m):
    return [lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0, lambda r, c: (r + c) % 3 == 0,
            lambda r, c: (r // 2 + c // 3) % 2 == 0, lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
            lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0, lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0][m]


def _build(ver, ecc, codewords, mask):
    n = 17 + 4 * ver
    M = [[None] * n for _ in range(n)]
    fn = [[False] * n for _ in range(n)]

    def setf(r, c, v):
        M[r][c] = v
        fn[r][c] = True
    # finder + separators
    for (r0, c0) in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < n and 0 <= c < n:
                    on = 0 <= dr <= 6 and 0 <= dc <= 6 and (dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4))
                    setf(r, c, on)
    # timing
    for i in range(8, n - 8):
        setf(6, i, i % 2 == 0)
        setf(i, 6, i % 2 == 0)
    # alignment
    ap = ALIGN[ver]
    for r0 in ap:
        for c0 in ap:
            if (r0, c0) in ((6, 6), (6, n - 7), (n - 7, 6)):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    setf(r0 + dr, c0 + dc, max(abs(dr), abs(dc)) != 1)
    # reserve format areas, dark module
    for i in range(9):
        if not fn[8][i]:
            setf(8, i, False)
        if not fn[i][8]:
            setf(i, 8, False)
    for i in range(8):
        setf(8, n - 1 - i, False)
        setf(n - 1 - i, 8, False)
    setf(n - 8, 8, True)
    if ver >= 7:
        vb = _version_bits(ver)
        for i in range(18):
            bit = (vb >> i) & 1 == 1
            a, b = i // 3, i % 3
            setf(a, n - 11 + b, bit)
            setf(n - 11 + b, a, bit)
    # data bits
    bits = []
    for cw in codewords:
        bits += _bits(cw, 8)
    idx = 0
    up = True
    c = n - 1
    mf = _mask_fn(mask)
    while c > 0:
        if c == 6:
            c -= 1
        rows = range(n - 1, -1, -1) if up else range(n)
        for r in rows:
            for dc in (0, 1):
                cc = c - dc
                if fn[r][cc]:
                    continue
                v = bits[idx] == 1 if idx < len(bits) else False
                idx += 1
                M[r][cc] = v ^ mf(r, cc)
        up = not up
        c -= 2
    # format info
    fb = _format_bits(ecc, mask)
    for i in range(15):
        bit = (fb >> i) & 1 == 1
        if i < 6:
            M[i][8] = bit
        elif i < 8:
            M[i + 1][8] = bit
        else:
            M[n - 15 + i][8] = bit
        if i < 8:
            M[8][n - 1 - i] = bit
        elif i < 9:
            M[8][15 - i] = bit
        else:
            M[8][14 - i] = bit
    return M


def _penalty(M):
    n = len(M)
    p = 0
    for grid in (M, [list(r) for r in zip(*M)]):
        for row in grid:
            run = 1
            for i in range(1, n):
                if row[i] == row[i - 1]:
                    run += 1
                else:
                    if run >= 5:
                        p += run - 2
                    run = 1
            if run >= 5:
                p += run - 2
            s = ''.join('1' if x else '0' for x in row)
            p += 40 * (s.count('10111010000') + s.count('00001011101'))
    for r in range(n - 1):
        for c in range(n - 1):
            if M[r][c] == M[r + 1][c] == M[r][c + 1] == M[r + 1][c + 1]:
                p += 3
    dark = sum(sum(1 for x in r if x) for r in M)
    p += 10 * (abs(dark * 100 // (n * n) - 50) // 5)
    return p


def encode(text, ecc='M', mask=None, version=None):
    """Returns matrix (list of rows of bool). Raises ValueError if too long."""
    if ecc not in LEVELS:
        raise ValueError('مستوى تصحيح غير صالح')
    data = text.encode('utf-8')
    if not data:
        raise ValueError('اكتب النص أو الرابط')
    ver = version or pick_version(len(data), ecc)
    cw = _interleave(_data_codewords(data, ver, ecc), ver, ecc)
    if mask is not None:
        return _build(ver, ecc, cw, mask)
    best = None
    for m in range(8):
        M = _build(ver, ecc, cw, m)
        p = _penalty(M)
        if best is None or p < best[0]:
            best = (p, M)
    return best[1]


def wifi_string(ssid, pwd, sec='WPA'):
    if not ssid:
        raise ValueError('اكتب اسم الشبكة')

    def esc(s):
        for ch in '\\;,:"':
            s = s.replace(ch, '\\' + ch)
        return s
    if sec == 'بدون':
        return 'WIFI:T:nopass;S:%s;;' % esc(ssid)
    if not pwd:
        raise ValueError('اكتب كلمة سر الشبكة')
    return 'WIFI:T:%s;S:%s;P:%s;;' % ('WEP' if sec == 'WEP' else 'WPA', esc(ssid), esc(pwd))


def save_png(matrix, path, scale=10, border=4):
    from PIL import Image
    n = len(matrix)
    size = (n + 2 * border) * scale
    im = Image.new('1', (size, size), 1)
    px = im.load()
    for r in range(n):
        for c in range(n):
            if matrix[r][c]:
                for y in range(scale):
                    for x in range(scale):
                        px[(c + border) * scale + x, (r + border) * scale + y] = 0
    im.save(path, 'PNG')
    return path
