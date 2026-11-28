import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
import os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gt_qr as Q
import qrcode
from qrcode.constants import ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q, ERROR_CORRECT_H
E = {'L': ERROR_CORRECT_L, 'M': ERROR_CORRECT_M, 'Q': ERROR_CORRECT_Q, 'H': ERROR_CORRECT_H}
tot = [26, 44, 70, 100, 134, 172, 196, 242, 292, 346]
for v in range(1, 11):
    for li, l in enumerate('LMQH'):
        ec, bl = Q.RS[v][li]
        assert sum(n * (d + ec) for n, d in bl) == tot[v - 1], (v, l)
random.seed(7)
n = bad = 0
for v in range(1, 11):
    for l in 'LMQH':
        cap = Q.capacity(v, l) - (2 if v < 10 else 3)
        for ln in (cap, max(1, cap - 9), 5):
            s = ''.join(random.choice('abcXYZ019 /:.?=&-_مرحبا') for _ in range(ln))
            while len(s.encode()) > cap:
                s = s[:-1]
            vv = Q.pick_version(len(s.encode()), l)
            for m in range(8):
                q = qrcode.QRCode(version=vv, error_correction=E[l], mask_pattern=m, box_size=1, border=0)
                q.add_data(qrcode.util.QRData(s.encode('utf-8'), mode=qrcode.util.MODE_8BIT_BYTE), optimize=0)
                q.make(fit=False)
                ref = [[bool(x) for x in r] for r in q.get_matrix()]
                n += 1
                if ref != Q.encode(s, l, mask=m):
                    bad += 1
                    print('MISMATCH', vv, l, m, len(s.encode()))
print('compared', n, 'mismatches', bad)
# auto mask: result must be identical to the reference at one of the 8 masks
auto = 0
for s_ in ('https://example.com', 'GOO', 'مرحبا بالعالم 123', 'x' * 100):
    for l in 'LMQH':
        vv = Q.pick_version(len(s_.encode()), l)
        got = Q.encode(s_, l)
        okm = False
        for m in range(8):
            q = qrcode.QRCode(version=vv, error_correction=E[l], mask_pattern=m, box_size=1, border=0)
            q.add_data(qrcode.util.QRData(s_.encode('utf-8'), mode=qrcode.util.MODE_8BIT_BYTE), optimize=0)
            q.make(fit=False)
            if [[bool(x) for x in r] for r in q.get_matrix()] == got:
                okm = True
        auto += 1
        if not okm:
            bad += 1
            print('AUTO invalid', l, s_[:10])
try:
    Q.encode('x' * 400, 'M'); bad += 1; print('no overflow error')
except ValueError:
    pass
try:
    Q.encode('', 'M'); bad += 1
except ValueError:
    pass
print('auto compared', auto, 'total bad', bad)
sys.exit(1 if bad else 0)
