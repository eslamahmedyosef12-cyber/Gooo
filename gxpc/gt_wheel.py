# -*- coding: utf-8 -*-
"""Lucky wheel math (pure). Slices run counter-clockwise from `rot` degrees (tk arc convention); pointer is at the top (90 deg)."""
import math
import secrets

POINTER = 90.0


def parse_options(text, limit=40):
    seen, out = set(), []
    for ln in text.split('\n'):
        t = ln.strip()
        if t and t not in seen:
            seen.add(t)
            out.append(t)
    return out[:limit]


def winner_at(n, rot):
    w = 360.0 / n
    return int(((POINTER - rot) % 360.0) // w) % n


def plan_spin(n, rot0, k=None, turns=5, jitter=None):
    """Returns (winner_index, final_rot). The winner is drawn first (secure RNG), then the final angle is chosen so the pointer lands inside that slice."""
    if n < 2:
        raise ValueError('محتاج خيارين على الأقل')
    if k is None:
        k = secrets.randbelow(n)
    if jitter is None:
        jitter = 0.12 + 0.76 * (secrets.randbelow(10000) / 10000.0)
    w = 360.0 / n
    target = (POINTER - (k + jitter) * w) % 360.0
    final = target
    while final > rot0 - 360.0 * turns:
        final -= 360.0
    return k, final


def ease(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3
