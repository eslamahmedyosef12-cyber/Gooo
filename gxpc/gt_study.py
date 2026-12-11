# -*- coding: utf-8 -*-
"""Study logic (pure, testable): Leitner flashcards, study log, weekly plan."""
import datetime

INTERVALS = [0, 1, 2, 4, 7, 15]  # days per box 0..5


def parse_cards(text):
    """Lines 'question | answer' (or tab) -> [(q, a)]. Skips bad lines."""
    out = []
    for ln in text.split('\n'):
        for sep in ('|', '\t', '='):
            if sep in ln:
                q, a = ln.split(sep, 1)
                if q.strip() and a.strip():
                    out.append((q.strip(), a.strip()))
                break
    return out


def new_card(q, a, today=None):
    return {'q': q, 'a': a, 'box': 0, 'due': (today or datetime.date.today()).isoformat(), 'seen': 0}


def grade(card, ok, today=None):
    """Leitner: right -> next box, wrong -> back to box 0 (due today)."""
    t = today or datetime.date.today()
    card['seen'] = card.get('seen', 0) + 1
    card['box'] = min(5, card.get('box', 0) + 1) if ok else 0
    card['due'] = (t + datetime.timedelta(days=INTERVALS[card['box']])).isoformat()
    return card


def due_cards(cards, today=None):
    t = (today or datetime.date.today()).isoformat()
    return [i for i, c in enumerate(cards) if c.get('due', t) <= t]


def week_start(d):
    """Egyptian week starts on Saturday."""
    return d - datetime.timedelta(days=(d.weekday() + 2) % 7)


def study_totals(log, since=None, until=None):
    """{subject: minutes} for entries dated in [since, until]."""
    r = {}
    for e in log:
        try:
            d = datetime.date.fromisoformat(e['d'])
        except Exception:
            continue
        if since and d < since:
            continue
        if until and d > until:
            continue
        r[e['s']] = r.get(e['s'], 0) + int(e['m'])
    return r


def plan_progress(plan, log, today=None):
    """[(subject, target_hours, done_minutes, percent)] for the current week."""
    t = today or datetime.date.today()
    ws = week_start(t)
    done = study_totals(log, ws, ws + datetime.timedelta(days=6))
    out = []
    for s, h in plan.items():
        m = done.get(s, 0)
        pct = min(100, int(m * 100 / (h * 60))) if h > 0 else 0
        out.append((s, h, m, pct))
    return out
