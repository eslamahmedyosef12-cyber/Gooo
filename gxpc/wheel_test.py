import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gt_wheel as W
bad = 0
random.seed(3)
for n in range(2, 41):
    for k in range(n):
        for _ in range(5):
            rot0 = random.uniform(-2000, 2000)
            kk, fin = W.plan_spin(n, rot0, k=k, jitter=random.uniform(0.05, 0.95))
            if kk != k or W.winner_at(n, fin) != k or fin > rot0 - 360 * 5 + 1e-9:
                bad += 1
cnt = [0] * 6
for _ in range(6000):
    k, fin = W.plan_spin(6, 0.0)
    assert W.winner_at(6, fin) == k
    cnt[k] += 1
print('distribution', cnt)
if min(cnt) < 800 or max(cnt) > 1200: bad += 1
assert W.parse_options(' a\n\nb \na\n') == ['a', 'b']
try:
    W.plan_spin(1, 0.0); bad += 1
except ValueError:
    pass
assert abs(W.ease(0)) < 1e-9 and abs(W.ease(1) - 1) < 1e-9
print('wheel bad', bad)
sys.exit(1 if bad else 0)
